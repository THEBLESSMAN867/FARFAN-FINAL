"""
Event schemas for microservices communication with versioning and validation.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator
from pydantic.types import PositiveInt, NonNegativeFloat

from .version_metadata import ContractVersion, SchemaMetadata
from .contract_models import EventPayload


class EventType(str, Enum):
    """Standard event types"""
    DOMAIN_EVENT = "domain_event"
    INTEGRATION_EVENT = "integration_event"
    SYSTEM_EVENT = "system_event"
    ERROR_EVENT = "error_event"
    METRICS_EVENT = "metrics_event"
    AUDIT_EVENT = "audit_event"


class EventSeverity(str, Enum):
    """Event severity levels"""
    CRITICAL = "critical"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    DEBUG = "debug"


# PDT Processing Events

class PDTProcessingStartedEvent(EventPayload):
    """Event published when PDT processing starts"""
    event_name: str = Field(default="pdt.processing.started", description="Event name")
    pdt_id: str = Field(..., description="PDT identifier")
    gcs_uri: str = Field(..., description="GCS URI of the source document")
    processing_config: Dict[str, Any] = Field(..., description="Processing configuration")
    estimated_completion_time: Optional[datetime] = Field(None, description="Estimated completion time")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


class PDTProcessingCompletedEvent(EventPayload):
    """Event published when PDT processing completes successfully"""
    event_name: str = Field(default="pdt.processing.completed", description="Event name")
    pdt_id: str = Field(..., description="PDT identifier")
    package_uri: str = Field(..., description="GCS URI of the processed package")
    processing_metrics: Dict[str, Any] = Field(..., description="Processing performance metrics")
    quality_metrics: Dict[str, Any] = Field(..., description="Document quality metrics")
    adaptive_scores: Optional[Dict[str, Any]] = Field(None, description="Adaptive scoring results")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


class PDTProcessingFailedEvent(EventPayload):
    """Event published when PDT processing fails"""
    event_name: str = Field(default="pdt.processing.failed", description="Event name")
    pdt_id: str = Field(..., description="PDT identifier")
    gcs_uri: str = Field(..., description="GCS URI of the source document")
    error_code: str = Field(..., description="Error code")
    error_message: str = Field(..., description="Error message")
    error_details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    failure_stage: str = Field(..., description="Processing stage where failure occurred")
    retry_count: int = Field(default=0, description="Number of retry attempts")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


# Model Training Events

class ModelTrainingStartedEvent(EventPayload):
    """Event published when model training starts"""
    event_name: str = Field(default="model.training.started", description="Event name")
    training_job_id: str = Field(..., description="Training job identifier")
    model_type: str = Field(..., description="Type of model being trained")
    training_config: Dict[str, Any] = Field(..., description="Training configuration")
    dataset_info: Dict[str, Any] = Field(..., description="Training dataset information")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


class ModelTrainingCompletedEvent(EventPayload):
    """Event published when model training completes"""
    event_name: str = Field(default="model.training.completed", description="Event name")
    training_job_id: str = Field(..., description="Training job identifier")
    model_type: str = Field(..., description="Type of model trained")
    model_uri: str = Field(..., description="URI of the trained model")
    performance_metrics: Dict[str, float] = Field(..., description="Model performance metrics")
    training_duration_seconds: NonNegativeFloat = Field(..., description="Training duration")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


class ModelTrainingFailedEvent(EventPayload):
    """Event published when model training fails"""
    event_name: str = Field(default="model.training.failed", description="Event name")
    training_job_id: str = Field(..., description="Training job identifier")
    model_type: str = Field(..., description="Type of model being trained")
    error_code: str = Field(..., description="Error code")
    error_message: str = Field(..., description="Error message")
    failure_reason: str = Field(..., description="Detailed failure reason")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


# System Events

class ServiceHealthEvent(EventPayload):
    """Event for service health status changes"""
    event_name: str = Field(default="service.health.changed", description="Event name")
    service_name: str = Field(..., description="Name of the service")
    previous_status: str = Field(..., description="Previous health status")
    current_status: str = Field(..., description="Current health status")
    health_check_details: Dict[str, Any] = Field(..., description="Health check details")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


class SLOViolationEvent(EventPayload):
    """Event published when SLO thresholds are violated"""
    event_name: str = Field(default="slo.violation", description="Event name")
    service_name: str = Field(..., description="Service with SLO violation")
    slo_name: str = Field(..., description="Name of violated SLO")
    metric_name: str = Field(..., description="Metric that violated threshold")
    current_value: float = Field(..., description="Current metric value")
    threshold_value: float = Field(..., description="SLO threshold value")
    violation_duration_seconds: PositiveInt = Field(..., description="How long violation has persisted")
    severity: EventSeverity = Field(..., description="Violation severity")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


class DeploymentEvent(EventPayload):
    """Event for service deployment lifecycle"""
    event_name: str = Field(default="service.deployment", description="Event name")
    service_name: str = Field(..., description="Service being deployed")
    deployment_id: str = Field(..., description="Deployment identifier")
    version: str = Field(..., description="Service version being deployed")
    environment: str = Field(..., description="Target environment")
    deployment_stage: str = Field(..., description="Current deployment stage")
    success: bool = Field(..., description="Whether deployment was successful")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


# Audit Events

class UserActionEvent(EventPayload):
    """Event for user actions requiring audit trail"""
    event_name: str = Field(default="user.action", description="Event name")
    user_id: str = Field(..., description="User identifier")
    action: str = Field(..., description="Action performed")
    resource_type: str = Field(..., description="Type of resource acted upon")
    resource_id: str = Field(..., description="Resource identifier")
    action_result: str = Field(..., description="Result of the action")
    client_ip: Optional[str] = Field(None, description="Client IP address")
    user_agent: Optional[str] = Field(None, description="User agent string")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


class DataAccessEvent(EventPayload):
    """Event for data access audit trail"""
    event_name: str = Field(default="data.access", description="Event name")
    user_id: str = Field(..., description="User identifier")
    data_type: str = Field(..., description="Type of data accessed")
    data_id: str = Field(..., description="Data identifier")
    access_type: str = Field(..., description="Type of access (read, write, delete)")
    data_classification: str = Field(..., description="Data classification level")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


# Error Events

class SystemErrorEvent(EventPayload):
    """Event for system-level errors"""
    event_name: str = Field(default="system.error", description="Event name")
    error_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique error identifier")
    error_type: str = Field(..., description="Type/category of error")
    error_message: str = Field(..., description="Error message")
    severity: EventSeverity = Field(..., description="Error severity")
    
    # Context
    service_name: str = Field(..., description="Service where error occurred")
    component: str = Field(..., description="Component/module where error occurred")
    operation: Optional[str] = Field(None, description="Operation being performed")
    
    # Technical details
    stack_trace: Optional[str] = Field(None, description="Stack trace (if applicable)")
    error_context: Dict[str, Any] = Field(default_factory=dict, description="Additional error context")
    
    # Resolution
    auto_recovery_attempted: bool = Field(default=False, description="Whether auto-recovery was attempted")
    recovery_action_taken: Optional[str] = Field(None, description="Recovery action taken")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


# Metrics Events

class MetricsEvent(EventPayload):
    """Event for custom metrics collection"""
    event_name: str = Field(default="custom.metrics", description="Event name")
    service_name: str = Field(..., description="Service reporting metrics")
    metrics: Dict[str, Union[int, float]] = Field(..., description="Metric values")
    labels: Dict[str, str] = Field(default_factory=dict, description="Metric labels")
    measurement_timestamp: datetime = Field(default_factory=datetime.utcnow, description="Measurement timestamp")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


class PerformanceEvent(EventPayload):
    """Event for performance metrics"""
    event_name: str = Field(default="performance.metrics", description="Event name")
    service_name: str = Field(..., description="Service name")
    endpoint: str = Field(..., description="Endpoint path")
    method: str = Field(..., description="HTTP method")
    
    # Performance metrics
    response_time_ms: NonNegativeFloat = Field(..., description="Response time in milliseconds")
    cpu_usage_percent: NonNegativeFloat = Field(..., ge=0, le=100, description="CPU usage percentage")
    memory_usage_mb: NonNegativeFloat = Field(..., description="Memory usage in MB")
    
    # Request context
    status_code: int = Field(..., ge=100, le=599, description="HTTP status code")
    request_size_bytes: Optional[PositiveInt] = Field(None, description="Request size in bytes")
    response_size_bytes: Optional[PositiveInt] = Field(None, description="Response size in bytes")
    
    class Config:
        schema_extra = {
            "contract_version": "1.0.0",
            "backward_compatibility": "additive"
        }


# Event registry for contract management

class EventRegistry(BaseModel):
    """Registry of all event schemas and their contracts"""
    registry_version: ContractVersion = Field(..., description="Registry version")
    last_updated: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    
    # Event definitions
    events: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict, description="Event name to schema mapping"
    )
    
    # Cross-cutting concerns
    global_headers: List[str] = Field(
        default_factory=list, description="Headers that should be present on all events"
    )
    retention_policies: Dict[str, int] = Field(
        default_factory=dict, description="Retention policies by event type"
    )
    
    def register_event_schema(self, event_name: str, schema_class: type, 
                            metadata: SchemaMetadata) -> None:
        """Register an event schema in the registry"""
        self.events[event_name] = {
            "schema_class": schema_class.__name__,
            "metadata": metadata.model_dump(),
            "schema": schema_class.model_json_schema()
        }
    
    def get_event_schema(self, event_name: str) -> Optional[Dict[str, Any]]:
        """Get event schema by name"""
        return self.events.get(event_name)
    
    def list_events_by_service(self, service_name: str) -> List[str]:
        """List all events published by a service"""
        events = []
        for event_name, event_info in self.events.items():
            if event_info.get("metadata", {}).get("publisher_service") == service_name:
                events.append(event_name)
        return events