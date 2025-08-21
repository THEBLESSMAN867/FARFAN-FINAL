"""
Ray cluster integration for distributed tracing across Ray tasks and actors.
"""

import ray
import logging
from typing import Dict, List, Optional, Any, Callable, TypeVar, Union
from functools import wraps
from contextlib import contextmanager
from concurrent.futures import Future

from opentelemetry import trace, baggage, propagate
from opentelemetry.trace import Status, StatusCode, SpanKind
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from opentelemetry.baggage.propagation import W3CBaggagePropagator

from .instrumentation import ServiceTracer, trace_span, add_span_attributes

# Type variables
T = TypeVar('T')
F = TypeVar('F', bound=Callable[..., Any])

logger = logging.getLogger(__name__)

class RayTracingContext:
    """Ray-specific tracing context management"""
    
    def __init__(self):
        self.propagator = TraceContextTextMapPropagator()
        self.baggage_propagator = W3CBaggagePropagator()
    
    def extract_context(self) -> Dict[str, str]:
        """Extract current tracing context for Ray task propagation"""
        carrier = {}
        
        # Extract trace context
        self.propagator.inject(carrier)
        
        # Extract baggage context
        self.baggage_propagator.inject(carrier)
        
        return carrier
    
    def inject_context(self, carrier: Dict[str, str]) -> None:
        """Inject tracing context in Ray task"""
        # Inject trace context
        trace_context = self.propagator.extract(carrier)
        trace.set_span_in_context(trace.get_current_span(), trace_context)
        
        # Inject baggage context  
        baggage_context = self.baggage_propagator.extract(carrier)
        baggage.set_baggage_in_context(baggage.get_all(), baggage_context)


# Global Ray tracing context
_ray_tracing_context = RayTracingContext()

def trace_ray_task(
    task_name: Optional[str] = None,
    attributes: Optional[Dict[str, Any]] = None,
    record_exception: bool = True
):
    """Decorator to trace Ray tasks with context propagation"""
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Extract context from kwargs if present
            tracing_context = kwargs.pop('_tracing_context', {})
            
            # Inject tracing context
            if tracing_context:
                _ray_tracing_context.inject_context(tracing_context)
            
            span_name = task_name or f"ray.task.{func.__name__}"
            tracer = trace.get_tracer(__name__)
            
            with tracer.start_as_current_span(span_name, kind=SpanKind.CONSUMER) as span:
                # Add Ray-specific attributes
                span.set_attribute("ray.task.name", func.__name__)
                span.set_attribute("ray.task.type", "task")
                span.set_attribute("ray.worker.pid", ray.worker.global_worker.worker_id)
                
                # Add custom attributes
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)
                
                try:
                    result = func(*args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result
                except Exception as e:
                    if record_exception:
                        span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise
        
        return wrapper
    return decorator


def trace_ray_actor_method(
    method_name: Optional[str] = None,
    attributes: Optional[Dict[str, Any]] = None,
    record_exception: bool = True
):
    """Decorator to trace Ray actor methods"""
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            # Extract context from kwargs if present
            tracing_context = kwargs.pop('_tracing_context', {})
            
            # Inject tracing context
            if tracing_context:
                _ray_tracing_context.inject_context(tracing_context)
            
            span_name = method_name or f"ray.actor.{self.__class__.__name__}.{func.__name__}"
            tracer = trace.get_tracer(__name__)
            
            with tracer.start_as_current_span(span_name, kind=SpanKind.CONSUMER) as span:
                # Add Ray actor attributes
                span.set_attribute("ray.actor.class", self.__class__.__name__)
                span.set_attribute("ray.actor.method", func.__name__)
                span.set_attribute("ray.worker.pid", ray.worker.global_worker.worker_id)
                
                # Add custom attributes
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)
                
                try:
                    result = func(self, *args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result
                except Exception as e:
                    if record_exception:
                        span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise
        
        return wrapper
    return decorator


class TracedRayActor:
    """Base class for Ray actors with automatic tracing"""
    
    def __init__(self, actor_name: Optional[str] = None):
        self.actor_name = actor_name or self.__class__.__name__
        self.tracer = trace.get_tracer(__name__)
    
    @contextmanager
    def trace_method(self, method_name: str, **attributes):
        """Context manager for tracing actor methods"""
        span_name = f"ray.actor.{self.actor_name}.{method_name}"
        
        with self.tracer.start_as_current_span(span_name, kind=SpanKind.CONSUMER) as span:
            # Add Ray actor attributes
            span.set_attribute("ray.actor.name", self.actor_name)
            span.set_attribute("ray.actor.method", method_name)
            
            # Add custom attributes
            for key, value in attributes.items():
                span.set_attribute(key, value)
            
            try:
                yield span
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise


class RayClusterTracer:
    """High-level Ray cluster tracing utilities"""
    
    def __init__(self, cluster_name: str = "ray-cluster"):
        self.cluster_name = cluster_name
        self.tracer = trace.get_tracer(__name__)
        self.context = RayTracingContext()
    
    def submit_traced_task(
        self,
        remote_function: ray.remote,
        *args,
        task_name: Optional[str] = None,
        **kwargs
    ):
        """Submit Ray task with tracing context"""
        # Extract current tracing context
        tracing_context = self.context.extract_context()
        
        # Add tracing context to kwargs
        kwargs['_tracing_context'] = tracing_context
        
        # Create span for task submission
        span_name = task_name or f"ray.submit.{remote_function._function.__name__}"
        
        with self.tracer.start_as_current_span(span_name, kind=SpanKind.PRODUCER) as span:
            # Add task submission attributes
            span.set_attribute("ray.task.name", remote_function._function.__name__)
            span.set_attribute("ray.task.type", "remote")
            span.set_attribute("ray.cluster.name", self.cluster_name)
            
            try:
                # Submit task
                object_ref = remote_function.remote(*args, **kwargs)
                
                # Add object reference info
                span.set_attribute("ray.task.object_id", str(object_ref))
                span.set_status(Status(StatusCode.OK))
                
                return object_ref
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise
    
    def submit_traced_actor_task(
        self,
        actor_handle,
        method_name: str,
        *args,
        **kwargs
    ):
        """Submit Ray actor method call with tracing context"""
        # Extract current tracing context
        tracing_context = self.context.extract_context()
        
        # Add tracing context to kwargs
        kwargs['_tracing_context'] = tracing_context
        
        # Create span for actor method submission
        span_name = f"ray.submit.actor.{method_name}"
        
        with self.tracer.start_as_current_span(span_name, kind=SpanKind.PRODUCER) as span:
            # Add actor method attributes
            span.set_attribute("ray.actor.method", method_name)
            span.set_attribute("ray.cluster.name", self.cluster_name)
            
            try:
                # Get method handle
                method = getattr(actor_handle, method_name)
                
                # Submit actor method
                object_ref = method.remote(*args, **kwargs)
                
                # Add object reference info
                span.set_attribute("ray.task.object_id", str(object_ref))
                span.set_status(Status(StatusCode.OK))
                
                return object_ref
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise
    
    @contextmanager
    def trace_ray_workflow(self, workflow_name: str):
        """Trace entire Ray workflow"""
        span_name = f"ray.workflow.{workflow_name}"
        
        with self.tracer.start_as_current_span(span_name, kind=SpanKind.INTERNAL) as span:
            span.set_attribute("ray.workflow.name", workflow_name)
            span.set_attribute("ray.cluster.name", self.cluster_name)
            
            try:
                yield RayWorkflowTracer(span, self)
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise


class RayWorkflowTracer:
    """Tracer for Ray workflows and pipelines"""
    
    def __init__(self, parent_span, cluster_tracer: RayClusterTracer):
        self.parent_span = parent_span
        self.cluster_tracer = cluster_tracer
        self.task_count = 0
        self.completed_tasks = 0
        self.failed_tasks = 0
    
    def submit_task(self, remote_function: ray.remote, *args, **kwargs):
        """Submit task within workflow"""
        self.task_count += 1
        
        task_name = f"workflow.task.{remote_function._function.__name__}"
        object_ref = self.cluster_tracer.submit_traced_task(
            remote_function, *args, task_name=task_name, **kwargs
        )
        
        # Update workflow span
        self.parent_span.set_attribute("ray.workflow.total_tasks", self.task_count)
        
        return object_ref
    
    def submit_actor_task(self, actor_handle, method_name: str, *args, **kwargs):
        """Submit actor task within workflow"""
        self.task_count += 1
        
        object_ref = self.cluster_tracer.submit_traced_actor_task(
            actor_handle, method_name, *args, **kwargs
        )
        
        # Update workflow span
        self.parent_span.set_attribute("ray.workflow.total_tasks", self.task_count)
        
        return object_ref
    
    def wait_for_tasks(self, object_refs: List[ray.ObjectRef], timeout: Optional[float] = None):
        """Wait for tasks with tracing"""
        with trace_span("ray.workflow.wait", {"ray.wait.num_tasks": len(object_refs)}) as span:
            try:
                ready, not_ready = ray.wait(object_refs, timeout=timeout)
                
                self.completed_tasks += len(ready)
                span.set_attribute("ray.wait.completed", len(ready))
                span.set_attribute("ray.wait.pending", len(not_ready))
                
                # Update workflow span
                self.parent_span.set_attribute("ray.workflow.completed_tasks", self.completed_tasks)
                
                return ready, not_ready
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise
    
    def get_results(self, object_refs: List[ray.ObjectRef]):
        """Get task results with error tracking"""
        results = []
        
        for obj_ref in object_refs:
            try:
                result = ray.get(obj_ref)
                results.append(result)
                self.completed_tasks += 1
            except Exception as e:
                self.failed_tasks += 1
                logger.error(f"Task failed: {e}")
                results.append(None)
        
        # Update workflow span
        self.parent_span.set_attribute("ray.workflow.completed_tasks", self.completed_tasks)
        self.parent_span.set_attribute("ray.workflow.failed_tasks", self.failed_tasks)
        
        return results


# Ray Dashboard Integration

class RayDashboardTracing:
    """Integration with Ray Dashboard for trace visualization"""
    
    def __init__(self, dashboard_url: str = "http://localhost:8265"):
        self.dashboard_url = dashboard_url
    
    def get_task_traces(self, task_id: str) -> Dict[str, Any]:
        """Get trace information for a specific task"""
        # This would integrate with Ray Dashboard API
        # Implementation depends on Ray Dashboard trace export capabilities
        pass
    
    def export_traces_to_dashboard(self, traces: List[Dict[str, Any]]) -> None:
        """Export traces to Ray Dashboard"""
        # This would send trace data to Ray Dashboard
        # Implementation depends on Ray Dashboard import capabilities
        pass


# Utility Functions

def inject_ray_tracing_context(kwargs: Dict[str, Any]) -> Dict[str, Any]:
    """Helper function to inject tracing context into Ray task kwargs"""
    context = _ray_tracing_context.extract_context()
    if context:
        kwargs['_tracing_context'] = context
    return kwargs

def create_ray_tracer(cluster_name: str = "default") -> RayClusterTracer:
    """Create a Ray cluster tracer instance"""
    return RayClusterTracer(cluster_name)

# Example Ray Tasks and Actors with Tracing

@ray.remote
@trace_ray_task("pdf_processing_task")
def process_pdf_document(document_path: str, **options) -> Dict[str, Any]:
    """Example Ray task for PDF processing with tracing"""
    add_span_attributes(
        document_path=document_path,
        processing_options=str(options)
    )
    
    # Simulate processing
    import time
    time.sleep(1)
    
    return {
        "document_path": document_path,
        "pages_processed": 10,
        "processing_time_ms": 1000
    }

@ray.remote
class PDTProcessingActor(TracedRayActor):
    """Example Ray actor for PDT processing with tracing"""
    
    def __init__(self):
        super().__init__("PDTProcessingActor")
        self.documents_processed = 0
    
    @trace_ray_actor_method("process_document")
    def process_document(self, document_id: str) -> Dict[str, Any]:
        """Process a single document"""
        with self.trace_method("document_processing", document_id=document_id):
            self.documents_processed += 1
            
            # Simulate processing
            import time
            time.sleep(0.5)
            
            return {
                "document_id": document_id,
                "status": "completed",
                "processed_count": self.documents_processed
            }
    
    @trace_ray_actor_method("get_stats")
    def get_stats(self) -> Dict[str, Any]:
        """Get processing statistics"""
        return {
            "documents_processed": self.documents_processed,
            "actor_status": "active"
        }