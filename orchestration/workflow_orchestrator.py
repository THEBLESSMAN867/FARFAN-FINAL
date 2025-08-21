"""
Orquestador central que coordina todos los flujos del sistema PDT
usando patrones de saga y state machines para garantizar consistencia
"""

import asyncio
import json
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, field
from contextlib import asynccontextmanager
import logging
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
import uuid

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


class WorkflowState(str, Enum):
    """Estados posibles de un flujo de trabajo"""
    PENDING = "pending"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"
    COMPENSATING = "compensating"
    CANCELLED = "cancelled"


class StepResult(BaseModel):
    """Resultado de ejecución de un paso"""
    step_id: str
    success: bool
    result_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    execution_time: float
    metadata: Dict[str, Any] = Field(default_factory=dict)


class WorkflowStep(BaseModel):
    """Definición de un paso del workflow"""
    step_id: str
    name: str
    handler: str  # Nombre del handler a ejecutar
    timeout: int = 300
    retry_policy: Dict[str, Any] = Field(default_factory=lambda: {
        "max_attempts": 3,
        "backoff_multiplier": 2.0,
        "initial_delay": 1.0
    })
    compensation_handler: Optional[str] = None
    depends_on: List[str] = Field(default_factory=list)
    condition: Optional[str] = None  # Expresión para ejecución condicional
    parallelizable: bool = False
    circuit_breaker_config: Optional[Dict[str, Any]] = None


class WorkflowDefinition(BaseModel):
    """Definición completa de un workflow"""
    workflow_id: str
    name: str
    version: str
    steps: List[WorkflowStep]
    timeout: int = 3600
    max_parallel_steps: int = 5
    enable_compensation: bool = True
    saga_mode: bool = True
    metadata: Dict[str, Any] = Field(default_factory=dict)


class WorkflowExecution(BaseModel):
    """Estado de ejecución de un workflow"""
    execution_id: str
    workflow_id: str
    state: WorkflowState = WorkflowState.PENDING
    current_step: Optional[str] = None
    completed_steps: List[str] = Field(default_factory=list)
    failed_steps: List[str] = Field(default_factory=list)
    step_results: Dict[str, StepResult] = Field(default_factory=dict)
    context: Dict[str, Any] = Field(default_factory=dict)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    compensation_history: List[str] = Field(default_factory=list)


class WorkflowOrchestrator:
    """
    Orquestador principal que implementa patrones de saga distribuida
    con capacidades de compensación automática y manejo de dependencias
    """
    
    def __init__(self, telemetry_collector=None, circuit_breaker_manager=None):
        self.workflows: Dict[str, WorkflowDefinition] = {}
        self.executions: Dict[str, WorkflowExecution] = {}
        self.handlers: Dict[str, Callable] = {}
        self.compensation_handlers: Dict[str, Callable] = {}
        self.telemetry = telemetry_collector
        self.circuit_breakers = circuit_breaker_manager
        self._running_executions: Dict[str, asyncio.Task] = {}
        
    def register_workflow(self, workflow: WorkflowDefinition):
        """Registra una definición de workflow"""
        self.workflows[workflow.workflow_id] = workflow
        logger.info(f"Registered workflow: {workflow.name} (v{workflow.version})")
        
    def register_handler(self, name: str, handler: Callable, compensation: Optional[Callable] = None):
        """Registra un handler de paso con su compensación opcional"""
        self.handlers[name] = handler
        if compensation:
            self.compensation_handlers[name] = compensation
        logger.info(f"Registered handler: {name}")
    
    async def start_workflow(
        self, 
        workflow_id: str, 
        context: Dict[str, Any] = None,
        execution_id: Optional[str] = None
    ) -> str:
        """Inicia la ejecución de un workflow"""
        
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        if execution_id is None:
            execution_id = f"{workflow_id}_{uuid.uuid4().hex[:8]}"
            
        execution = WorkflowExecution(
            execution_id=execution_id,
            workflow_id=workflow_id,
            state=WorkflowState.PENDING,
            context=context or {},
            started_at=datetime.now()
        )
        
        self.executions[execution_id] = execution
        
        # Iniciar ejecución asíncrona
        task = asyncio.create_task(self._execute_workflow(execution_id))
        self._running_executions[execution_id] = task
        
        logger.info(f"Started workflow execution: {execution_id}")
        return execution_id
    
    @asynccontextmanager
    async def workflow_span(self, execution_id: str, step_name: str = None):
        """Context manager para trazas de OpenTelemetry"""
        span_name = f"workflow.{execution_id}"
        if step_name:
            span_name += f".step.{step_name}"
            
        with tracer.start_as_current_span(span_name) as span:
            span.set_attribute("workflow.execution_id", execution_id)
            if step_name:
                span.set_attribute("workflow.step_name", step_name)
            try:
                yield span
            except ValueError as e:
                span.set_status(Status(StatusCode.ERROR, f"ValueError: {str(e)}"))
                raise
            except KeyError as e:
                span.set_status(Status(StatusCode.ERROR, f"KeyError: {str(e)}"))
                raise
            except Exception as e:
                span.set_status(Status(StatusCode.ERROR, f"Unexpected error: {str(e)}"))
                raise
    
    async def _execute_workflow(self, execution_id: str):
        """Ejecuta un workflow completo con manejo de saga"""
        execution = self.executions[execution_id]
        workflow = self.workflows[execution.workflow_id]
        
        try:
            async with self.workflow_span(execution_id):
                execution.state = WorkflowState.RUNNING
                
                # Construir grafo de dependencias
                dependency_graph = self._build_dependency_graph(workflow.steps)
                
                # Ejecutar pasos respetando dependencias
                await self._execute_steps_with_dependencies(execution, workflow, dependency_graph)
                
                execution.state = WorkflowState.COMPLETED
                execution.completed_at = datetime.now()
                
                if self.telemetry:
                    await self.telemetry.record_workflow_completed(execution_id, execution.completed_at - execution.started_at)
                    
        except asyncio.TimeoutError as e:
            logger.error(f"Workflow {execution_id} timed out: {str(e)}")
            execution.state = WorkflowState.FAILED
            execution.error_message = f"Workflow timeout: {str(e)}"
            execution.completed_at = datetime.now()
        except ValueError as e:
            logger.error(f"Workflow {execution_id} validation error: {str(e)}")
            execution.state = WorkflowState.FAILED
            execution.error_message = f"Validation error: {str(e)}"
            execution.completed_at = datetime.now()
        except Exception as e:
            logger.error(f"Workflow {execution_id} unexpected failure: {str(e)}")
            execution.state = WorkflowState.FAILED
            execution.error_message = f"Unexpected error: {str(e)}"
            execution.completed_at = datetime.now()
            
            # Intentar compensación si está habilitada
            if workflow.enable_compensation and workflow.saga_mode:
                await self._compensate_workflow(execution_id)
            
            if self.telemetry:
                await self.telemetry.record_workflow_failed(execution_id, str(e))
                
        finally:
            # Limpiar tarea activa
            self._running_executions.pop(execution_id, None)
    
    def _build_dependency_graph(self, steps: List[WorkflowStep]) -> Dict[str, List[str]]:
        """Construye un grafo de dependencias entre pasos"""
        graph = {step.step_id: step.depends_on.copy() for step in steps}
        return graph
    
    async def _execute_steps_with_dependencies(
        self, 
        execution: WorkflowExecution,
        workflow: WorkflowDefinition, 
        dependency_graph: Dict[str, List[str]]
    ):
        """Ejecuta pasos respetando dependencias y paralelismo"""
        
        steps_by_id = {step.step_id: step for step in workflow.steps}
        remaining_steps = set(steps_by_id.keys())
        running_tasks = {}
        semaphore = asyncio.Semaphore(workflow.max_parallel_steps)
        
        while remaining_steps or running_tasks:
            # Identificar pasos listos para ejecutar
            ready_steps = []
            for step_id in remaining_steps:
                dependencies = dependency_graph[step_id]
                if all(dep in execution.completed_steps for dep in dependencies):
                    step = steps_by_id[step_id]
                    
                    # Verificar condición si existe
                    if step.condition and not await self._evaluate_condition(step.condition, execution.context):
                        execution.completed_steps.append(step_id)
                        remaining_steps.remove(step_id)
                        continue
                        
                    ready_steps.append(step_id)
            
            # Lanzar pasos paralelos si es posible
            for step_id in ready_steps:
                step = steps_by_id[step_id]
                if step.parallelizable and len(running_tasks) < workflow.max_parallel_steps:
                    task = asyncio.create_task(
                        self._execute_single_step_with_semaphore(semaphore, execution, step)
                    )
                    running_tasks[step_id] = task
                    remaining_steps.remove(step_id)
                elif not step.parallelizable and not running_tasks:
                    # Ejecutar paso secuencial solo si no hay nada corriendo
                    await self._execute_single_step(execution, step)
                    remaining_steps.remove(step_id)
                    break
            
            # Esperar a que termine al menos una tarea
            if running_tasks:
                done, pending = await asyncio.wait(
                    running_tasks.values(), 
                    return_when=asyncio.FIRST_COMPLETED
                )
                
                # Procesar tareas completadas
                for task in done:
                    step_id = next(k for k, v in running_tasks.items() if v == task)
                    running_tasks.pop(step_id)
                    
                    try:
                        await task  # Esto puede lanzar la excepción del step
                    except asyncio.CancelledError:
                        logger.info(f"Step {step_id} was cancelled")
                    except ValueError as e:
                        logger.error(f"Step {step_id} validation error: {e}")
                    except Exception as e:
                        logger.error(f"Step {step_id} unexpected error: {e}")
                        # El manejo de error ya se hizo en _execute_single_step
            
            # Evitar bucle infinito
            if not ready_steps and not running_tasks:
                remaining_steps_info = [
                    f"{step_id} (deps: {dependency_graph[step_id]})" 
                    for step_id in remaining_steps
                ]
                raise RuntimeError(f"Deadlock detected. Remaining steps: {remaining_steps_info}")
    
    async def _execute_single_step_with_semaphore(
        self, 
        semaphore: asyncio.Semaphore,
        execution: WorkflowExecution, 
        step: WorkflowStep
    ):
        """Ejecuta un paso con limitación de semáforo"""
        async with semaphore:
            await self._execute_single_step(execution, step)
    
    async def _execute_single_step(self, execution: WorkflowExecution, step: WorkflowStep):
        """Ejecuta un paso individual con retry y circuit breaker"""
        
        async with self.workflow_span(execution.execution_id, step.step_id):
            execution.current_step = step.step_id
            start_time = datetime.now()
            
            # Verificar circuit breaker
            if self.circuit_breakers and step.circuit_breaker_config:
                cb = self.circuit_breakers.get_circuit_breaker(
                    f"{execution.workflow_id}_{step.step_id}",
                    **step.circuit_breaker_config
                )
                if not cb.can_execute():
                    raise RuntimeError(f"Circuit breaker open for step {step.step_id}")
            
            retry_policy = step.retry_policy
            last_exception = None
            
            for attempt in range(retry_policy["max_attempts"]):
                try:
                    # Obtener handler
                    if step.handler not in self.handlers:
                        raise RuntimeError(f"Handler {step.handler} not found")
                    
                    handler = self.handlers[step.handler]
                    
                    # Ejecutar con timeout
                    result_data = await asyncio.wait_for(
                        handler(execution.context, step),
                        timeout=step.timeout
                    )
                    
                    # Paso exitoso
                    execution_time = (datetime.now() - start_time).total_seconds()
                    step_result = StepResult(
                        step_id=step.step_id,
                        success=True,
                        result_data=result_data,
                        execution_time=execution_time
                    )
                    
                    execution.step_results[step.step_id] = step_result
                    execution.completed_steps.append(step.step_id)
                    
                    # Actualizar contexto con resultado
                    if result_data:
                        execution.context.update(result_data)
                    
                    if self.circuit_breakers and step.circuit_breaker_config:
                        cb.record_success()
                    
                    logger.info(f"Step {step.step_id} completed successfully in {execution_time:.2f}s")
                    return
                    
                except asyncio.TimeoutError as e:
                    last_exception = e
                    logger.warning(f"Step {step.step_id} timed out (attempt {attempt + 1}): {str(e)}")
                    
                    if self.circuit_breakers and step.circuit_breaker_config:
                        cb.record_failure()
                        
                except ValueError as e:
                    last_exception = e
                    logger.warning(f"Step {step.step_id} validation error (attempt {attempt + 1}): {str(e)}")
                    
                    if self.circuit_breakers and step.circuit_breaker_config:
                        cb.record_failure()
                        
                except Exception as e:
                    last_exception = e
                    logger.warning(f"Step {step.step_id} unexpected error (attempt {attempt + 1}): {str(e)}")
                    
                    if self.circuit_breakers and step.circuit_breaker_config:
                        cb.record_failure()
                    
                    # Backoff exponencial
                    if attempt < retry_policy["max_attempts"] - 1:
                        delay = retry_policy["initial_delay"] * (retry_policy["backoff_multiplier"] ** attempt)
                        await asyncio.sleep(delay)
            
            # Todas las tentativas fallaron
            execution_time = (datetime.now() - start_time).total_seconds()
            step_result = StepResult(
                step_id=step.step_id,
                success=False,
                error_message=str(last_exception),
                execution_time=execution_time
            )
            
            execution.step_results[step.step_id] = step_result
            execution.failed_steps.append(step.step_id)
            
            raise last_exception
    
    async def _compensate_workflow(self, execution_id: str):
        """Ejecuta compensación tipo saga para pasos completados"""
        execution = self.executions[execution_id]
        workflow = self.workflows[execution.workflow_id]
        
        execution.state = WorkflowState.COMPENSATING
        
        # Compensar en orden inverso
        steps_by_id = {step.step_id: step for step in workflow.steps}
        
        for step_id in reversed(execution.completed_steps):
            step = steps_by_id[step_id]
            
            if step.compensation_handler and step.compensation_handler in self.compensation_handlers:
                try:
                    compensation_handler = self.compensation_handlers[step.compensation_handler]
                    await compensation_handler(execution.context, step)
                    execution.compensation_history.append(step_id)
                    logger.info(f"Compensated step {step_id}")
                except asyncio.TimeoutError as e:
                    logger.error(f"Compensation timeout for step {step_id}: {str(e)}")
                except ValueError as e:
                    logger.error(f"Compensation validation error for step {step_id}: {str(e)}")
                except Exception as e:
                    logger.error(f"Unexpected compensation error for step {step_id}: {str(e)}")
        
        logger.info(f"Workflow {execution_id} compensation completed")
    
    async def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evalúa condición de paso usando evaluador AST seguro"""
        try:
            from .compensation_engine import SafeExpressionEvaluator, ConditionEvaluationError
            
            # Filtrar contexto a tipos seguros
            safe_context = {
                k: v for k, v in context.items() 
                if isinstance(v, (str, int, float, bool, list, dict, tuple))
            }
            
            result = SafeExpressionEvaluator.evaluate(condition, safe_context)
            return bool(result)
            
        except ConditionEvaluationError as e:
            logger.warning(f"Condition evaluation failed: {e}")
            return True  # Default to true for safety
        except ImportError as e:
            logger.error(f"Failed to import SafeExpressionEvaluator: {e}")
            return True
        except Exception as e:
            logger.error(f"Unexpected error evaluating condition '{condition}': {e}")
            return True
    
    async def get_execution_status(self, execution_id: str) -> Optional[WorkflowExecution]:
        """Obtiene el estado actual de una ejecución"""
        return self.executions.get(execution_id)
    
    async def cancel_execution(self, execution_id: str):
        """Cancela una ejecución activa"""
        if execution_id in self._running_executions:
            task = self._running_executions[execution_id]
            task.cancel()
            
            execution = self.executions.get(execution_id)
            if execution:
                execution.state = WorkflowState.CANCELLED
                execution.completed_at = datetime.now()
        
        logger.info(f"Cancelled workflow execution: {execution_id}")
    
    async def pause_execution(self, execution_id: str):
        """Pausa una ejecución (para implementación futura)"""
        execution = self.executions.get(execution_id)
        if execution and execution.state == WorkflowState.RUNNING:
            execution.state = WorkflowState.WAITING
        
    async def resume_execution(self, execution_id: str):
        """Reanuda una ejecución pausada"""
        execution = self.executions.get(execution_id)
        if execution and execution.state == WorkflowState.WAITING:
            execution.state = WorkflowState.RUNNING