"""
Advanced Apache Airflow Orchestrator with Dynamic DAG Generation and Kubernetes Integration
File: airflow_orchestrator.py
Status: REPLACES existing airflow_orchestrator.py
Impact: Adds dynamic DAG generation, Kubernetes operators, Kafka integration, and advanced scheduling
"""

import os
import json
import logging
import hashlib
from typing import Dict, Any, List, Optional, Callable, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import yaml

import airflow
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.providers.kubernetes.operators.pod import KubernetesPodOperator
from airflow.providers.kafka.operators.produce import ProduceToTopicOperator
from airflow.providers.kafka.sensors.kafka import KafkaPartitionSensor
from airflow.providers.celery.operators.celery import CeleryOperator
from airflow.models import Variable, DagBag, DagRun, TaskInstance
from airflow.utils.dates import days_ago
from airflow.utils.task_group import TaskGroup
from airflow.utils.trigger_rule import TriggerRule
from airflow.providers.postgres.operators.postgres import PostgresOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.providers.http.sensors.http import HttpSensor
from airflow.sensors.external_task import ExternalTaskSensor
from airflow.api.client.local_client import Client

import networkx as nx
from kubernetes import client, config as k8s_config
from kafka import KafkaProducer

from .process_inventory import ProcessInventoryManager
from .service_discovery import ServiceDiscoveryManager
from .circuit_breaker import CircuitBreaker
from .models import WorkflowDefinition, ProcessDefinition, AirflowStep
from .monitoring_stack import MonitoringStack
from .optimization_engine import GeneticOptimizer

logger = logging.getLogger(__name__)


class AdvancedDAGGenerator:
    """
    Advanced DAG generator with dynamic generation, optimization, and versioning
    """
    
    def __init__(self, 
                 process_inventory: ProcessInventoryManager,
                 service_discovery: ServiceDiscoveryManager,
                 monitoring_stack: MonitoringStack,
                 dag_storage_path: str = "/opt/airflow/dags",
                 enable_optimization: bool = True):
        
        self.process_inventory = process_inventory
        self.service_discovery = service_discovery
        self.monitoring_stack = monitoring_stack
        self.dag_storage_path = Path(dag_storage_path)
        self.enable_optimization = enable_optimization
        
        # Circuit breakers for each operator type
        self.circuit_breakers = {
            'kubernetes': CircuitBreaker(failure_threshold=5, recovery_timeout=60),
            'python': CircuitBreaker(failure_threshold=10, recovery_timeout=30),
            'kafka': CircuitBreaker(failure_threshold=3, recovery_timeout=120),
            'celery': CircuitBreaker(failure_threshold=7, recovery_timeout=45)
        }
        
        # DAG optimization engine
        self.optimizer = GeneticOptimizer() if enable_optimization else None
        
        # DAG version tracking
        self.dag_versions: Dict[str, str] = {}
        
        # Operator factory with enhanced templates
        self.operator_factory = OperatorFactory(
            service_discovery=service_discovery,
            circuit_breakers=self.circuit_breakers
        )
        
        # Initialize Kubernetes client
        self._init_kubernetes_client()
        
        # Kafka producer for event streaming
        self.kafka_producer = self._init_kafka_producer()
    
    def _init_kubernetes_client(self):
        """Initialize Kubernetes client"""
        try:
            # Try in-cluster config first
            try:
                k8s_config.load_incluster_config()
            except:
                k8s_config.load_kube_config()
            
            self.k8s_client = client.CoreV1Api()
            self.k8s_batch_client = client.BatchV1Api()
            logger.info("Kubernetes client initialized")
        except Exception as e:
            logger.warning(f"Could not initialize Kubernetes client: {e}")
            self.k8s_client = None
            self.k8s_batch_client = None
    
    def _init_kafka_producer(self) -> Optional[KafkaProducer]:
        """Initialize Kafka producer for event streaming"""
        try:
            return KafkaProducer(
                bootstrap_servers=['localhost:9092'],
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                acks='all',
                retries=3,
                max_in_flight_requests_per_connection=5
            )
        except Exception as e:
            logger.warning(f"Could not initialize Kafka producer: {e}")
            return None
    
    def generate_dag_from_process(self, 
                                 process_def: ProcessDefinition,
                                 optimize: bool = True) -> DAG:
        """
        Generate an optimized DAG from process definition
        
        Args:
            process_def: Process definition
            optimize: Whether to apply optimization
            
        Returns:
            Generated and optimized DAG
        """
        # Apply optimization if enabled
        if optimize and self.optimizer:
            process_def = self.optimizer.optimize_process(process_def)
        
        # Generate DAG ID with version
        dag_id = self._generate_dag_id(process_def)
        
        # Check if DAG needs update
        if not self._dag_needs_update(dag_id, process_def):
            logger.info(f"DAG {dag_id} is up to date")
            return self._get_existing_dag(dag_id)
        
        # Create DAG with advanced configuration
        dag = DAG(
            dag_id=dag_id,
            description=f"{process_def.description} (v{process_def.version})",
            schedule_interval=process_def.schedule,
            start_date=days_ago(1),
            catchup=False,
            tags=process_def.tags + ['auto-generated', f'v{process_def.version}'],
            default_args={
                'owner': 'hyper-orchestrator',
                'depends_on_past': False,
                'retries': 2,
                'retry_delay': timedelta(minutes=5),
                'retry_exponential_backoff': True,
                'max_retry_delay': timedelta(hours=1),
                'email_on_failure': True,
                'email_on_retry': False,
                'email': process_def.metadata.get('owner_email', []),
                'sla': timedelta(hours=process_def.metadata.get('sla_hours', 24))
            },
            max_active_runs=process_def.metadata.get('max_active_runs', 3),
            max_active_tasks=process_def.metadata.get('max_active_tasks', 10),
            dagrun_timeout=timedelta(hours=process_def.metadata.get('timeout_hours', 6)),
            params={
                'process_id': process_def.id,
                'version': process_def.version,
                'optimization_enabled': optimize
            }
        )
        
        # Build dependency graph
        dependency_graph = self._build_dependency_graph(process_def)
        
        # Create tasks with optimization
        task_map = self._create_optimized_tasks(dag, process_def, dependency_graph)
        
        # Setup task dependencies
        self._setup_advanced_dependencies(task_map, dependency_graph)
        
        # Add monitoring and alerting
        self._add_monitoring_tasks(dag, process_def)
        
        # Add data quality checks
        self._add_data_quality_checks(dag, process_def)
        
        # Store DAG version
        self.dag_versions[dag_id] = self._calculate_dag_hash(process_def)
        
        # Save DAG to file system
        self._save_dag_with_versioning(dag, process_def)
        
        # Register with monitoring
        self.monitoring_stack.register_dag(dag_id, process_def)
        
        return dag
    
    def _generate_dag_id(self, process_def: ProcessDefinition) -> str:
        """Generate unique DAG ID with version"""
        return f"hyper_{process_def.id}_v{process_def.version.replace('.', '_')}"
    
    def _dag_needs_update(self, dag_id: str, process_def: ProcessDefinition) -> bool:
        """Check if DAG needs to be regenerated"""
        current_hash = self._calculate_dag_hash(process_def)
        stored_hash = self.dag_versions.get(dag_id)
        return current_hash != stored_hash
    
    def _calculate_dag_hash(self, process_def: ProcessDefinition) -> str:
        """Calculate hash of process definition for versioning"""
        content = json.dumps(process_def.dict(), sort_keys=True, default=str)
        return hashlib.sha256(content.encode()).hexdigest()
    
    def _build_dependency_graph(self, process_def: ProcessDefinition) -> nx.DiGraph:
        """Build advanced dependency graph with critical path analysis"""
        graph = nx.DiGraph()
        
        # Add all steps as nodes
        for group in process_def.execution_plan:
            for step in group.steps:
                graph.add_node(
                    step.id,
                    step=step,
                    group_id=group.id,
                    parallel=group.parallel,
                    weight=step.timeout  # Use timeout as weight for critical path
                )
        
        # Add dependencies as edges
        for group in process_def.execution_plan:
            for step in group.steps:
                for dep in step.depends_on:
                    graph.add_edge(dep, step.id)
        
        # Calculate critical path
        if graph.nodes:
            try:
                critical_path = nx.dag_longest_path(graph, weight='weight')
                for node in critical_path:
                    graph.nodes[node]['critical'] = True
            except nx.NetworkXError:
                logger.warning("Could not calculate critical path - graph may have cycles")
        
        return graph
    
    def _create_optimized_tasks(self, 
                               dag: DAG, 
                               process_def: ProcessDefinition,
                               dependency_graph: nx.DiGraph) -> Dict[str, Any]:
        """Create optimized tasks based on dependency analysis"""
        task_map = {}
        
        # Group tasks by parallelization level
        parallel_groups = self._identify_parallel_groups(dependency_graph)
        
        for group_id, step_ids in parallel_groups.items():
            # Create task group for parallel execution
            with TaskGroup(group_id=f"group_{group_id}", dag=dag) as task_group:
                for step_id in step_ids:
                    node_data = dependency_graph.nodes[step_id]
                    step = node_data['step']
                    
                    # Create task with appropriate operator
                    task = self.operator_factory.create_operator(
                        step=step,
                        dag=dag,
                        is_critical=node_data.get('critical', False)
                    )
                    
                    # Add circuit breaker wrapper if critical
                    if node_data.get('critical', False):
                        task = self._wrap_with_circuit_breaker(task, step)
                    
                    task_map[step_id] = task
        
        return task_map
    
    def _identify_parallel_groups(self, graph: nx.DiGraph) -> Dict[int, List[str]]:
        """Identify groups of tasks that can run in parallel"""
        groups = {}
        visited = set()
        group_id = 0
        
        # Use topological generations for parallel grouping
        for generation in nx.topological_generations(graph):
            groups[group_id] = list(generation)
            group_id += 1
        
        return groups
    
    def _setup_advanced_dependencies(self, 
                                    task_map: Dict[str, Any],
                                    dependency_graph: nx.DiGraph):
        """Setup advanced task dependencies with triggers"""
        for edge in dependency_graph.edges():
            source, target = edge
            
            if source in task_map and target in task_map:
                source_task = task_map[source]
                target_task = task_map[target]
                
                # Check if target is critical path
                if dependency_graph.nodes[target].get('critical', False):
                    # Critical tasks should wait for all upstreams
                    target_task.trigger_rule = TriggerRule.ALL_SUCCESS
                else:
                    # Non-critical can proceed with one success
                    target_task.trigger_rule = TriggerRule.ONE_SUCCESS
                
                # Set dependency
                source_task >> target_task
    
    def _add_monitoring_tasks(self, dag: DAG, process_def: ProcessDefinition):
        """Add monitoring and alerting tasks"""
        # Start monitoring task
        start_monitor = PythonOperator(
            task_id='start_monitoring',
            python_callable=self._start_monitoring,
            op_kwargs={'process_id': process_def.id, 'dag': dag.dag_id},
            dag=dag,
            trigger_rule=TriggerRule.ALL_SUCCESS
        )
        
        # End monitoring task
        end_monitor = PythonOperator(
            task_id='end_monitoring',
            python_callable=self._end_monitoring,
            op_kwargs={'process_id': process_def.id, 'dag': dag.dag_id},
            dag=dag,
            trigger_rule=TriggerRule.ALL_DONE
        )
        
        # Health check sensor
        if process_def.metadata.get('health_check_url'):
            health_check = HttpSensor(
                task_id='health_check',
                http_conn_id='health_check_conn',
                endpoint=process_def.metadata['health_check_url'],
                poke_interval=30,
                timeout=300,
                dag=dag
            )
            
            start_monitor >> health_check
    
    def _add_data_quality_checks(self, dag: DAG, process_def: ProcessDefinition):
        """Add data quality validation tasks"""
        if not process_def.metadata.get('data_quality_checks'):
            return
        
        with TaskGroup(group_id='data_quality', dag=dag) as dq_group:
            for check in process_def.metadata['data_quality_checks']:
                dq_task = PythonOperator(
                    task_id=f"dq_{check['name']}",
                    python_callable=self._run_data_quality_check,
                    op_kwargs={'check': check},
                    dag=dag
                )
    
    def _wrap_with_circuit_breaker(self, task, step: AirflowStep):
        """Wrap task with circuit breaker for fault tolerance"""
        original_execute = task.execute
        
        def execute_with_circuit_breaker(context):
            circuit_breaker = self.circuit_breakers.get(
                step.operator_type,
                self.circuit_breakers['python']
            )
            
            try:
                return circuit_breaker.call(original_execute, context)
            except Exception as e:
                # Send to Kafka for event streaming
                if self.kafka_producer:
                    self.kafka_producer.send(
                        'workflow-failures',
                        key=step.id,
                        value={
                            'step_id': step.id,
                            'error': str(e),
                            'timestamp': datetime.utcnow().isoformat(),
                            'dag_id': context['dag'].dag_id,
                            'run_id': context['run_id']
                        }
                    )
                raise
        
        task.execute = execute_with_circuit_breaker
        return task
    
    def _save_dag_with_versioning(self, dag: DAG, process_def: ProcessDefinition):
        """Save DAG with version control and backup"""
        dag_file_path = self.dag_storage_path / f"{dag.dag_id}.py"
        
        # Create backup if file exists
        if dag_file_path.exists():
            backup_path = self.dag_storage_path / "backups" / f"{dag.dag_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.py"
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            dag_file_path.rename(backup_path)
        
        # Generate DAG code
        dag_code = self._generate_advanced_dag_code(dag, process_def)
        
        # Save new version
        with open(dag_file_path, 'w') as f:
            f.write(dag_code)
        
        logger.info(f"Saved DAG {dag.dag_id} to {dag_file_path}")
    
    def _generate_advanced_dag_code(self, dag: DAG, process_def: ProcessDefinition) -> str:
        """Generate advanced DAG Python code"""
        return f'''"""
Hyper-Advanced Auto-Generated DAG
Process: {process_def.id}
Version: {process_def.version}
Generated: {datetime.now()}
Hash: {self._calculate_dag_hash(process_def)}
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.kubernetes.operators.pod import KubernetesPodOperator
from airflow.providers.kafka.operators.produce import ProduceToTopicOperator
from airflow.utils.dates import days_ago
from airflow.utils.task_group import TaskGroup
from airflow.utils.trigger_rule import TriggerRule

# Import orchestration components
from hyper_orchestrator.airflow_orchestrator import AdvancedDAGGenerator
from hyper_orchestrator.process_inventory import ProcessInventoryManager
from hyper_orchestrator.service_discovery import ServiceDiscoveryManager
from hyper_orchestrator.monitoring_stack import MonitoringStack

# Initialize components with singleton pattern
process_inventory = ProcessInventoryManager.get_instance()
service_discovery = ServiceDiscoveryManager.get_instance()
monitoring_stack = MonitoringStack.get_instance()

# Create DAG generator
dag_generator = AdvancedDAGGenerator(
    process_inventory=process_inventory,
    service_discovery=service_discovery,
    monitoring_stack=monitoring_stack
)

# Get process definition with version check
process_def = process_inventory.get_process("{process_def.id}", "{process_def.version}")

if not process_def:
    raise ValueError("Process definition not found in inventory")

# Generate DAG with optimization
dag = dag_generator.generate_dag_from_process(process_def, optimize=True)

# Export for Airflow
globals()[dag.dag_id] = dag
'''
    
    def _start_monitoring(self, process_id: str, dag: str, **context):
        """Start monitoring for DAG execution"""
        self.monitoring_stack.start_dag_monitoring(
            dag_id=dag,
            run_id=context['run_id'],
            process_id=process_id
        )
    
    def _end_monitoring(self, process_id: str, dag: str, **context):
        """End monitoring and collect metrics"""
        metrics = self.monitoring_stack.end_dag_monitoring(
            dag_id=dag,
            run_id=context['run_id']
        )
        
        # Push metrics to XCom for other tasks
        context['task_instance'].xcom_push(key='execution_metrics', value=metrics)
    
    def _run_data_quality_check(self, check: Dict[str, Any], **context):
        """Run data quality validation check"""
        # Implementation would depend on your specific data quality framework
        logger.info(f"Running data quality check: {check['name']}")
        return True
    
    def _get_existing_dag(self, dag_id: str) -> Optional[DAG]:
        """Get existing DAG from Airflow"""
        try:
            dag_bag = DagBag()
            return dag_bag.get_dag(dag_id)
        except Exception as e:
            logger.error(f"Could not get existing DAG {dag_id}: {e}")
            return None


class OperatorFactory:
    """Factory for creating advanced Airflow operators"""
    
    def __init__(self, 
                 service_discovery: ServiceDiscoveryManager,
                 circuit_breakers: Dict[str, CircuitBreaker]):
        self.service_discovery = service_discovery
        self.circuit_breakers = circuit_breakers
        
        # Operator templates with enhanced configurations
        self.templates = {
            'kubernetes': self._create_kubernetes_operator,
            'python': self._create_python_operator,
            'bash': self._create_bash_operator,
            'kafka': self._create_kafka_operator,
            'celery': self._create_celery_operator,
            'spark': self._create_spark_operator,
            'dbt': self._create_dbt_operator
        }
    
    def create_operator(self, 
                       step: AirflowStep, 
                       dag: DAG,
                       is_critical: bool = False):
        """Create operator based on step configuration"""
        operator_type = step.operator_type
        
        if operator_type not in self.templates:
            logger.warning(f"Unknown operator type {operator_type}, using python")
            operator_type = 'python'
        
        # Create base operator
        operator = self.templates[operator_type](step, dag)
        
        # Add enhanced features for critical tasks
        if is_critical:
            operator = self._enhance_critical_operator(operator, step)
        
        return operator
    
    def _create_kubernetes_operator(self, step: AirflowStep, dag: DAG) -> KubernetesPodOperator:
        """Create enhanced Kubernetes pod operator"""
        # Get service endpoints from discovery
        services = self.service_discovery.get_available_services()
        
        # Build environment variables with service discovery
        env_vars = step.config.get('env_vars', {})
        for service_name, instances in services.items():
            if instances:
                env_vars[f"{service_name.upper()}_ENDPOINT"] = f"{instances[0].address}:{instances[0].port}"
        
        return KubernetesPodOperator(
            task_id=step.id,
            name=f"{step.name}-{uuid.uuid4().hex[:8]}",
            namespace=step.config.get('namespace', 'default'),
            image=step.config['image'],
            cmds=step.config.get('commands', []),
            arguments=step.config.get('args', []),
            labels={
                **step.config.get('labels', {}),
                'orchestrator': 'hyper-advanced',
                'step-id': step.id,
                'critical': str(step.config.get('is_critical', False))
            },
            env_vars=env_vars,
            resources=client.V1ResourceRequirements(
                requests={
                    'memory': step.config.get('memory_request', '512Mi'),
                    'cpu': step.config.get('cpu_request', '250m')
                },
                limits={
                    'memory': step.config.get('memory_limit', '2Gi'),
                    'cpu': step.config.get('cpu_limit', '1000m')
                }
            ),
            volume_mounts=step.config.get('volume_mounts', []),
            volumes=step.config.get('volumes', []),
            affinity=step.config.get('affinity'),
            tolerations=step.config.get('tolerations'),
            security_context=step.config.get('security_context'),
            get_logs=True,
            log_events_on_failure=True,
            delete_option='delete_on_success',
            dag=dag,
            retries=step.retries,
            retry_delay=timedelta(seconds=30),
            is_delete_operator_pod=True,
            startup_timeout_seconds=step.config.get('startup_timeout', 120),
            image_pull_policy='IfNotPresent',
            service_account_name=step.config.get('service_account'),
            hostnetwork=False,
            priority_class_name=step.config.get('priority_class')
        )
    
    def _create_kafka_operator(self, step: AirflowStep, dag: DAG) -> ProduceToTopicOperator:
        """Create Kafka producer operator for event streaming"""
        return ProduceToTopicOperator(
            task_id=step.id,
            topic=step.config['topic'],
            producer_function=lambda: json.dumps(step.config.get('message', {})),
            kafka_config_id=step.config.get('kafka_conn_id', 'kafka_default'),
            dag=dag,
            synchronous=step.config.get('synchronous', True),
            poll_timeout=step.config.get('poll_timeout', 10)
        )
    
    def _create_spark_operator(self, step: AirflowStep, dag: DAG):
        """Create Spark operator for big data processing"""
        from airflow.providers.apache.spark.operators.spark_submit import SparkSubmitOperator
        
        return SparkSubmitOperator(
            task_id=step.id,
            application=step.config['application'],
            conf=step.config.get('conf', {}),
            conn_id=step.config.get('spark_conn_id', 'spark_default'),
            dag=dag,
            java_class=step.config.get('java_class'),
            packages=step.config.get('packages'),
            executor_cores=step.config.get('executor_cores', 2),
            executor_memory=step.config.get('executor_memory', '2g'),
            driver_memory=step.config.get('driver_memory', '1g'),
            name=f"{step.name}_spark_job",
            verbose=True
        )
    
    def _create_dbt_operator(self, step: AirflowStep, dag: DAG):
        """Create dbt operator for data transformation"""
        from airflow.providers.dbt.cloud.operators.dbt import DbtCloudRunJobOperator
        
        return DbtCloudRunJobOperator(
            task_id=step.id,
            job_id=step.config['job_id'],
            account_id=step.config.get('account_id'),
            token=step.config.get('token'),
            dag=dag,
            wait_for_completion=True,
            timeout=step.timeout
        )
    
    def _create_python_operator(self, step: AirflowStep, dag: DAG) -> PythonOperator:
        """Create enhanced Python operator"""
        def execute_with_monitoring(**context):
            """Execute Python step with monitoring"""
            # Import and execute the specified function
            module_path = step.config['module']
            function_name = step.config['function']
            
            # Dynamic import with error handling
            try:
                import importlib
                module = importlib.import_module(module_path)
                func = getattr(module, function_name)
                
                # Get service endpoints
                services = self.service_discovery.get_available_services()
                
                # Execute with enhanced context
                result = func(
                    context=context,
                    services=services,
                    step_config=step.config,
                    **step.config.get('kwargs', {})
                )
                
                # Push result to XCom
                if result:
                    context['task_instance'].xcom_push(
                        key=f"{step.id}_result",
                        value=result
                    )
                
                return result
                
            except Exception as e:
                logger.error(f"Failed to execute Python step {step.id}: {e}")
                raise
        
        return PythonOperator(
            task_id=step.id,
            python_callable=execute_with_monitoring,
            dag=dag,
            provide_context=True,
            retries=step.retries,
            retry_delay=timedelta(seconds=step.config.get('retry_delay', 60))
        )
    
    def _create_bash_operator(self, step: AirflowStep, dag: DAG) -> BashOperator:
        """Create enhanced Bash operator"""
        return BashOperator(
            task_id=step.id,
            bash_command=step.config['command'],
            dag=dag,
            env=step.config.get('env', {}),
            output_encoding='utf-8',
            skip_exit_code=step.config.get('skip_exit_code', 99)
        )
    
    def _create_celery_operator(self, step: AirflowStep, dag: DAG) -> CeleryOperator:
        """Create Celery operator for distributed task execution"""
        return CeleryOperator(
            task_id=step.id,
            task_name=step.config['task_name'],
            args=step.config.get('args', []),
            kwargs=step.config.get('kwargs', {}),
            queue=step.config.get('queue', 'default'),
            priority_weight=step.config.get('priority', 5),
            dag=dag
        )
    
    def _enhance_critical_operator(self, operator, step: AirflowStep):
        """Enhance operator for critical path execution"""
        # Add additional monitoring
        operator.on_failure_callback = self._critical_task_failure_callback
        operator.on_retry_callback = self._critical_task_retry_callback
        operator.on_success_callback = self._critical_task_success_callback
        
        # Increase retries for critical tasks
        operator.retries = max(operator.retries, 5)
        
        # Add SLA monitoring
        operator.sla = timedelta(seconds=step.timeout * 1.5)
        
        return operator
    
    def _critical_task_failure_callback(self, context):
        """Callback for critical task failure"""
        logger.error(f"Critical task failed: {context['task_instance'].task_id}")
        # Send alert via monitoring stack
        # Trigger compensation if needed
    
    def _critical_task_retry_callback(self, context):
        """Callback for critical task retry"""
        logger.warning(f"Critical task retrying: {context['task_instance'].task_id}")
    
    def _critical_task_success_callback(self, context):
        """Callback for critical task success"""
        logger.info(f"Critical task succeeded: {context['task_instance'].task_id}")


class HyperAirflowOrchestrator:
    """
    Main Airflow orchestration controller with advanced features
    """
    
    def __init__(self,
                 process_inventory: ProcessInventoryManager,
                 service_discovery: ServiceDiscoveryManager,
                 monitoring_stack: MonitoringStack,
                 config: Dict[str, Any] = None):
        
        self.process_inventory = process_inventory
        self.service_discovery = service_discovery
        self.monitoring_stack = monitoring_stack
        self.config = config or {}
        
        # Initialize advanced DAG generator
        self.dag_generator = AdvancedDAGGenerator(
            process_inventory=process_inventory,
            service_discovery=service_discovery,
            monitoring_stack=monitoring