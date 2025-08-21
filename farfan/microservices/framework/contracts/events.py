"""
Event schemas and messaging contracts for microservices communication.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Union, Literal
from uuid import UUID, uuid4
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict, validator

class EventType(str, Enum):
    """Standard event types"""
    CREATED = "created"
    UPDATED = "updated"
    DELETED = "deleted"
    PROCESSED = "processed"
    FAILED = "failed"
    STARTED = "started"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class EventPriority(str, Enum):
    """Event priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


class EventStatus(str, Enum):
    """Event processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    DEAD_LETTER = "dead_letter"


# Base Event Models

class EventMetadata(BaseModel):
    """Event metadata information"""
    event_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique event identifier")
    correlation_id: Optional[str] = Field(None, description="Correlation ID for event tracking")
    causation_id: Optional[str] = Field(None, description="ID of the event that caused this event")
    
    # Event classification
    event_type: EventType = Field(..., description="Type of event")
    event_version: str = Field(..., description="Event schema version")
    priority: EventPriority = Field(default=EventPriority.NORMAL, description="Event priority")
    
    # Timing information
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Event creation timestamp")
    scheduled_at: Optional[datetime] = Field(None, description="Scheduled processing time")
    expires_at: Optional[datetime] = Field(None, description="Event expiration time")
    
    # Source information
    source_service: str = Field(..., description="Service that generated the event")
    source_version: str = Field(..., description="Version of the source service")
    source_instance_id: str = Field(..., description="Instance ID of the source service")
    
    # Processing information
    retry_count: int = Field(default=0, ge=0, description="Number of processing retries")
    max_retries: int = Field(default=3, ge=0, description="Maximum number of retries")
    
    model_config = ConfigDict(
        extra="allow",
        validate_assignment=True
    )


class BaseEvent(BaseModel):
    """Base event schema"""
    metadata: EventMetadata = Field(..., description="Event metadata")
    data: Dict[str, Any] = Field(default_factory=dict, description="Event payload data")
    
    model_config = ConfigDict(
        extra="allow",
        validate_assignment=True
    )


# Domain-Specific Events

class DocumentEvent(BaseEvent):
    """Document-related events"""
    
    class DocumentEventData(BaseModel):
        document_id: str = Field(..., description="Document identifier")
        document_type: str = Field(..., description="Type of document")
        file_path: Optional[str] = Field(None, description="Document file path")
        file_size_bytes: Optional[int] = Field(None, ge=0, description="File size in bytes")
        metadata: Dict[str, Any] = Field(default_factory=dict, description="Document metadata")
    
    data: DocumentEventData = Field(..., description="Document event data")


class ProcessingEvent(BaseEvent):
    """Processing pipeline events"""
    
    class ProcessingEventData(BaseModel):
        job_id: str = Field(..., description="Processing job identifier")
        pipeline_name: str = Field(..., description="Processing pipeline name")
        stage: str = Field(..., description="Current processing stage")
        progress_percentage: float = Field(..., ge=0.0, le=100.0, description="Processing progress")
        estimated_completion: Optional[datetime] = Field(None, description="Estimated completion time")
        resource_usage: Dict[str, Any] = Field(default_factory=dict, description="Resource usage metrics")
    
    data: ProcessingEventData = Field(..., description="Processing event data")


class UserEvent(BaseEvent):
    """User-related events"""
    
    class UserEventData(BaseModel):
        user_id: str = Field(..., description="User identifier")
        session_id: Optional[str] = Field(None, description="User session identifier")
        action: str = Field(..., description="User action performed")
        resource: Optional[str] = Field(None, description="Resource affected by action")
        ip_address: Optional[str] = Field(None, description="User IP address")
        user_agent: Optional[str] = Field(None, description="User agent string")
    
    data: UserEventData = Field(..., description="User event data")


class SystemEvent(BaseEvent):
    """System-level events"""
    
    class SystemEventData(BaseModel):
        component: str = Field(..., description="System component")
        metric_name: str = Field(..., description="Metric or status name")
        metric_value: Union[str, int, float, bool] = Field(..., description="Metric value")
        threshold: Optional[Union[int, float]] = Field(None, description="Alert threshold if applicable")
        severity: Literal["info", "warning", "error", "critical"] = Field(..., description="Event severity")
        additional_context: Dict[str, Any] = Field(default_factory=dict, description="Additional context")
    
    data: SystemEventData = Field(..., description="System event data")


# Event Processing Models

class EventFilter(BaseModel):
    """Event filtering criteria"""
    event_types: Optional[List[EventType]] = Field(None, description="Event types to include")
    source_services: Optional[List[str]] = Field(None, description="Source services to include")
    priority_levels: Optional[List[EventPriority]] = Field(None, description="Priority levels to include")
    created_after: Optional[datetime] = Field(None, description="Events created after this timestamp")
    created_before: Optional[datetime] = Field(None, description="Events created before this timestamp")
    correlation_id: Optional[str] = Field(None, description="Specific correlation ID")


class EventSubscription(BaseModel):
    """Event subscription configuration"""
    subscription_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique subscription ID")
    subscriber_service: str = Field(..., description="Subscribing service name")
    subscriber_endpoint: str = Field(..., description="Endpoint to receive events")
    
    # Subscription criteria
    event_filter: EventFilter = Field(..., description="Event filtering criteria")
    delivery_guarantee: Literal["at_least_once", "at_most_once", "exactly_once"] = Field(
        default="at_least_once", description="Delivery guarantee level"
    )
    
    # Delivery configuration
    batch_size: int = Field(default=1, ge=1, le=100, description="Batch size for event delivery")
    max_delivery_delay_seconds: int = Field(default=5, ge=1, description="Maximum delivery delay")
    retry_policy: Dict[str, Any] = Field(default_factory=dict, description="Retry policy configuration")
    
    # Subscription metadata
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Subscription creation time")
    is_active: bool = Field(default=True, description="Whether subscription is active")


class EventDeliveryStatus(BaseModel):
    """Event delivery status tracking"""
    delivery_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique delivery ID")
    event_id: str = Field(..., description="Event identifier")
    subscription_id: str = Field(..., description="Subscription identifier")
    
    # Delivery information
    status: EventStatus = Field(..., description="Delivery status")
    delivered_at: Optional[datetime] = Field(None, description="Delivery timestamp")
    acknowledged_at: Optional[datetime] = Field(None, description="Acknowledgment timestamp")
    
    # Error information
    error_message: Optional[str] = Field(None, description="Error message if delivery failed")
    retry_count: int = Field(default=0, ge=0, description="Number of delivery retries")
    next_retry_at: Optional[datetime] = Field(None, description="Next retry timestamp")


# Event Store Models

class EventStoreQuery(BaseModel):
    """Query parameters for event store"""
    stream_id: Optional[str] = Field(None, description="Specific event stream ID")
    event_filter: EventFilter = Field(default_factory=EventFilter, description="Event filtering criteria")
    
    # Pagination
    offset: int = Field(default=0, ge=0, description="Number of events to skip")
    limit: int = Field(default=100, ge=1, le=1000, description="Maximum events to return")
    
    # Ordering
    order_by: Literal["created_at", "event_type", "priority"] = Field(
        default="created_at", description="Field to order by"
    )
    order_direction: Literal["asc", "desc"] = Field(default="desc", description="Order direction")


class EventStoreResult(BaseModel):
    """Event store query result"""
    events: List[BaseEvent] = Field(..., description="Retrieved events")
    total_count: int = Field(..., ge=0, description="Total number of matching events")
    has_more: bool = Field(..., description="Whether there are more events available")
    next_offset: Optional[int] = Field(None, description="Offset for next page")


# Saga and Workflow Events

class SagaEvent(BaseEvent):
    """Saga orchestration events"""
    
    class SagaEventData(BaseModel):
        saga_id: str = Field(..., description="Saga instance identifier")
        saga_type: str = Field(..., description="Type of saga")
        step_name: str = Field(..., description="Current saga step")
        step_status: Literal["started", "completed", "failed", "compensating", "compensated"] = Field(
            ..., description="Step execution status"
        )
        compensation_data: Optional[Dict[str, Any]] = Field(None, description="Data needed for compensation")
        next_step: Optional[str] = Field(None, description="Next step to execute")
    
    data: SagaEventData = Field(..., description="Saga event data")


class WorkflowEvent(BaseEvent):
    """Workflow execution events"""
    
    class WorkflowEventData(BaseModel):
        workflow_id: str = Field(..., description="Workflow instance identifier")
        workflow_definition_id: str = Field(..., description="Workflow definition identifier")
        current_state: str = Field(..., description="Current workflow state")
        transition: Optional[str] = Field(None, description="State transition being executed")
        context: Dict[str, Any] = Field(default_factory=dict, description="Workflow execution context")
        variables: Dict[str, Any] = Field(default_factory=dict, description="Workflow variables")
    
    data: WorkflowEventData = Field(..., description="Workflow event data")


# Event Schemas for PDT-specific Events

class PDTProcessingEvent(ProcessingEvent):
    """PDT document processing events"""
    
    class PDTProcessingEventData(ProcessingEvent.ProcessingEventData):
        pdt_id: str = Field(..., description="PDT document identifier")
        municipality_code: Optional[str] = Field(None, description="Municipality DANE code")
        processing_stage: Literal[
            "document_upload", "ocr_processing", "table_extraction", 
            "structure_analysis", "quality_assessment", "scoring", 
            "recommendations", "packaging", "completion"
        ] = Field(..., description="Specific PDT processing stage")
        quality_metrics: Dict[str, float] = Field(default_factory=dict, description="Quality metrics")
    
    data: PDTProcessingEventData = Field(..., description="PDT processing event data")


class AdaptiveScoringEvent(BaseEvent):
    """Adaptive scoring engine events"""
    
    class AdaptiveScoringEventData(BaseModel):
        pdt_id: str = Field(..., description="PDT document identifier")
        scoring_type: Literal["dimension", "decalogo", "global"] = Field(..., description="Type of scoring")
        model_version: str = Field(..., description="Scoring model version")
        features_used: List[str] = Field(..., description="Features used in scoring")
        score_value: float = Field(..., ge=0.0, le=1.0, description="Calculated score")
        confidence_level: float = Field(..., ge=0.0, le=1.0, description="Model confidence")
        processing_time_ms: float = Field(..., ge=0.0, description="Scoring processing time")
    
    data: AdaptiveScoringEventData = Field(..., description="Adaptive scoring event data")