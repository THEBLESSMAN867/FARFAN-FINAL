"""
Data models for the orchestration engine
"""

from typing import Any, Dict, List, Optional, Union
from datetime import datetime, timezone
from enum import Enum
from dataclasses import dataclass, field
from uuid import uuid4


class EventType(Enum):
    """Event types for the orchestration system"""
    DOCUMENT_UPLOADED = "document_uploaded"
    DOCUMENT_PROCESSED = "document_processed"
    SCORING_COMPLETED = "scoring_completed"
    RECOMMENDATIONS_GENERATED = "recommendations_generated"
    WORKFLOW_STARTED = "workflow_started"
    WORKFLOW_COMPLETED = "workflow_completed"
    WORKFLOW_FAILED = "workflow_failed"
    SYSTEM_ERROR = "system_error"
    COMPENSATION_TRIGGERED = "compensation_triggered"
    RECOVERY_COMPLETED = "recovery_completed"
    # Query Optimization flows/contracts
    QUERY_OPTIMIZATION_REQUESTED = "query_optimization_requested"
    QUERY_OPTIMIZATION_COMPLETED = "query_optimization_completed"
    QUERY_OPTIMIZATION_METRICS = "query_optimization_metrics"


class WorkflowStatus(Enum):
    """Workflow execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    COMPENSATING = "compensating"
    COMPENSATED = "compensated"
    PAUSED = "paused"


class StepStatus(Enum):
    """Individual step status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    COMPENSATING = "compensating"
    COMPENSATED = "compensated"


@dataclass
class Event:
    """Event data structure"""
    id: str = field(default_factory=lambda: str(uuid4()))
    type: EventType = EventType.SYSTEM_ERROR
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source: str = "orchestrator"
    data: Dict[str, Any] = field(default_factory=dict)
    correlation_id: Optional[str] = None
    retry_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowStep:
    """Individual workflow step definition"""
    id: str
    name: str
    handler: str
    dependencies: List[str] = field(default_factory=list)
    compensation_handler: Optional[str] = None
    timeout_seconds: int = 300
    retry_attempts: int = 3
    retry_delay_seconds: int = 5
    parameters: Dict[str, Any] = field(default_factory=dict)
    status: StepStatus = StepStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    result: Optional[Dict[str, Any]] = None


@dataclass
class WorkflowDefinition:
    """Workflow definition structure"""
    id: str
    name: str
    version: str
    description: str
    steps: List[WorkflowStep]
    triggers: List[EventType] = field(default_factory=list)
    global_timeout_seconds: int = 1800
    max_parallel_steps: int = 5
    auto_retry: bool = True
    compensation_strategy: str = "reverse_order"  # reverse_order, parallel, custom


@dataclass
class WorkflowExecution:
    """Runtime workflow execution state"""
    id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""
    correlation_id: str = ""
    status: WorkflowStatus = WorkflowStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    context: Dict[str, Any] = field(default_factory=dict)
    step_executions: Dict[str, WorkflowStep] = field(default_factory=dict)
    current_steps: List[str] = field(default_factory=list)
    completed_steps: List[str] = field(default_factory=list)
    failed_steps: List[str] = field(default_factory=list)
    error: Optional[str] = None
    compensation_context: Dict[str, Any] = field(default_factory=dict)
    retry_count: int = 0
    last_heartbeat: Optional[datetime] = None


@dataclass
class CompensationAction:
    """Compensation action definition"""
    step_id: str
    handler: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    status: StepStatus = StepStatus.PENDING
    executed_at: Optional[datetime] = None
    error: Optional[str] = None


@dataclass
class SystemHealthMetrics:
    """System health monitoring metrics"""
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    active_workflows: int = 0
    pending_events: int = 0
    failed_workflows_last_hour: int = 0
    average_workflow_duration_seconds: float = 0.0
    system_load_percentage: float = 0.0
    memory_usage_percentage: float = 0.0
    disk_usage_percentage: float = 0.0
    queue_depths: Dict[str, int] = field(default_factory=dict)
    error_rates: Dict[str, float] = field(default_factory=dict)


@dataclass
class ProcessingContext:
    """Context for document processing workflows"""
    document_id: str
    document_uri: str
    document_type: str
    municipal_context: Optional[Dict[str, Any]] = None
    processing_options: Dict[str, Any] = field(default_factory=dict)
    quality_requirements: Dict[str, Any] = field(default_factory=dict)
    priority: str = "normal"
    user_id: Optional[str] = None
    session_id: Optional[str] = None


@dataclass
class ProcessDefinition:
    """Process definition for Airflow DAG generation"""
    id: str
    name: str
    description: str = ""
    version: str = "1.0.0"
    schedule: Optional[str] = None  # Cron expression
    execution_plan: List['StepGroup'] = field(default_factory=list)
    dependencies: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    source_files: List[str] = field(default_factory=list)  # For Git tracking


@dataclass
class StepGroup:
    """Group of steps that can execute in parallel"""
    id: str
    steps: List['AirflowStep']
    parallel: bool = True


@dataclass
class AirflowStep:
    """Airflow-specific step definition"""
    id: str
    name: str
    operator_type: str = "python"  # python, kubernetes, bash, kafka, celery
    config: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)
    retries: int = 2
    timeout: int = 300  # seconds


@dataclass
class DependencyNode:
    """Dependency graph node"""
    id: str
    type: str  # service, workflow, process
    dependencies: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

# --- Query Optimization Contracts ---
@dataclass
class QueryOptimizationRequest:
    """Contract: request to optimize a search/query pipeline"""
    id: str = field(default_factory=lambda: str(uuid4()))
    query: str = ""
    parameters: Dict[str, Any] = field(default_factory=dict)
    requested_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    correlation_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QueryOptimizationResult:
    """Contract: result of query optimization including plan and metrics"""
    id: str = field(default_factory=lambda: str(uuid4()))
    request_id: Optional[str] = None
    query: str = ""
    optimized_route: List[str] = field(default_factory=list)
    dot_plan: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)
    results_preview: List[Dict[str, Any]] = field(default_factory=list)
    completed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)
