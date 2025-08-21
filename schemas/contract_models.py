"""
Comprehensive microservices contract models with validation and backward compatibility.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Union, Type
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator, create_model
from pydantic.types import PositiveInt, NonNegativeFloat

from .version_metadata import SchemaMetadata, BackwardCompatibilityMarker, ContractVersion


class ServiceType(str, Enum):
    """Types of microservices"""
    INGESTION = "ingestion"
    PROCESSING = "processing"
    ANALYTICS = "analytics"
    STORAGE = "storage"
    GATEWAY = "gateway"
    NOTIFICATION = "notification"


class MessageType(str, Enum):
    """Types of inter-service messages"""
    REQUEST = "request"
    RESPONSE = "response"
    EVENT = "event"
    ERROR = "error"
    COMMAND = "command"
    QUERY = "query"


class ValidationSeverity(str, Enum):
    """Severity levels for validation rules"""
    ERROR = "error"  # Must pass for deployment
    WARNING = "warning"  # Should pass but not blocking
    INFO = "info"  # Informational only


# Base contract models

class ServiceContract(BaseModel):
    """Base contract for service definitions"""
    service_name: str = Field(..., description="Unique service name")
    service_type: ServiceType = Field(..., description="Type of service")
    version: ContractVersion = Field(..., description="Service contract version")
    metadata: SchemaMetadata = Field(..., description="Schema metadata")
    
    # Service specifications
    endpoints: Dict[str, 'EndpointContract'] = Field(
        default_factory=dict, description="API endpoint contracts"
    )
    events: Dict[str, 'EventContract'] = Field(
        default_factory=dict, description="Event contracts this service publishes"
    )
    dependencies: Dict[str, ContractVersion] = Field(
        default_factory=dict, description="Service dependencies with required versions"
    )
    
    # Quality attributes
    slo_thresholds: Dict[str, 'SLOThreshold'] = Field(
        default_factory=dict, description="Service Level Objective thresholds"
    )
    quality_gates: List['QualityGate'] = Field(
        default_factory=list, description="Quality gates for deployment"
    )


class EndpointContract(BaseModel):
    """Contract for individual API endpoints"""
    endpoint_id: str = Field(..., description="Unique endpoint identifier")
    path: str = Field(..., description="URL path pattern")
    method: str = Field(..., description="HTTP method")
    version: ContractVersion = Field(..., description="Endpoint version")
    
    # Request/Response contracts
    request_contract: Optional['RequestContract'] = Field(None, description="Request contract")
    response_contract: 'ResponseContract' = Field(..., description="Response contract")
    error_contracts: Dict[int, 'ErrorContract'] = Field(
        default_factory=dict, description="Error contracts by HTTP status code"
    )
    
    # Documentation
    summary: str = Field(..., description="Endpoint summary")
    description: Optional[str] = Field(None, description="Detailed description")
    tags: List[str] = Field(default_factory=list, description="OpenAPI tags")
    
    # Quality requirements
    max_response_time_ms: Optional[PositiveInt] = Field(None, description="Maximum response time in ms")
    expected_throughput_rps: Optional[PositiveInt] = Field(None, description="Expected requests per second")
    availability_target: Optional[NonNegativeFloat] = Field(None, ge=0.0, le=1.0, description="Availability target")


class RequestContract(BaseModel):
    """Contract for request payloads"""
    contract_id: str = Field(default_factory=lambda: str(uuid4()), description="Contract identifier")
    version: ContractVersion = Field(..., description="Request contract version")
    
    # Schema definition
    content_type: str = Field(default="application/json", description="Content type")
    schema_class: str = Field(..., description="Pydantic model class name")
    schema_definition: Dict[str, Any] = Field(..., description="JSON schema definition")
    
    # Validation rules
    required_fields: List[str] = Field(default_factory=list, description="Required field names")
    optional_fields: List[str] = Field(default_factory=list, description="Optional field names")
    validation_rules: List['ValidationRule'] = Field(
        default_factory=list, description="Custom validation rules"
    )
    
    # Examples
    examples: List[Dict[str, Any]] = Field(
        default_factory=list, description="Example request payloads"
    )


class ResponseContract(BaseModel):
    """Contract for response payloads"""
    contract_id: str = Field(default_factory=lambda: str(uuid4()), description="Contract identifier")
    version: ContractVersion = Field(..., description="Response contract version")
    
    # Schema definition
    content_type: str = Field(default="application/json", description="Content type")
    schema_class: str = Field(..., description="Pydantic model class name")
    schema_definition: Dict[str, Any] = Field(..., description="JSON schema definition")
    
    # Success responses
    success_schemas: Dict[int, Dict[str, Any]] = Field(
        default_factory=dict, description="Success response schemas by status code"
    )
    
    # Headers
    required_headers: List[str] = Field(default_factory=list, description="Required response headers")
    optional_headers: List[str] = Field(default_factory=list, description="Optional response headers")
    
    # Examples
    examples: List[Dict[str, Any]] = Field(
        default_factory=list, description="Example response payloads"
    )


class EventContract(BaseModel):
    """Contract for event payloads"""
    event_name: str = Field(..., description="Unique event name")
    event_type: str = Field(..., description="Event type/category")
    version: ContractVersion = Field(..., description="Event contract version")
    
    # Schema definition
    schema_class: str = Field(..., description="Pydantic model class name")
    schema_definition: Dict[str, Any] = Field(..., description="JSON schema definition")
    
    # Event metadata
    publisher_service: str = Field(..., description="Service that publishes this event")
    consumer_services: List[str] = Field(default_factory=list, description="Known consumer services")
    
    # Delivery guarantees
    delivery_guarantee: str = Field(default="at-least-once", description="Delivery guarantee level")
    ordering_guarantee: bool = Field(default=False, description="Whether ordering is guaranteed")
    retention_hours: Optional[PositiveInt] = Field(None, description="Event retention period in hours")
    
    # Examples
    examples: List[Dict[str, Any]] = Field(
        default_factory=list, description="Example event payloads"
    )


class ErrorContract(BaseModel):
    """Contract for error responses"""
    error_code: str = Field(..., description="Unique error code")
    http_status: int = Field(..., ge=100, le=599, description="HTTP status code")
    version: ContractVersion = Field(..., description="Error contract version")
    
    # Schema definition
    schema_class: str = Field(..., description="Pydantic model class name")
    schema_definition: Dict[str, Any] = Field(..., description="JSON schema definition")
    
    # Error details
    category: str = Field(..., description="Error category")
    severity: str = Field(..., description="Error severity level")
    retryable: bool = Field(..., description="Whether the error is retryable")
    
    # Documentation
    description: str = Field(..., description="Error description")
    resolution_steps: List[str] = Field(default_factory=list, description="Resolution guidance")
    
    # Examples
    examples: List[Dict[str, Any]] = Field(
        default_factory=list, description="Example error payloads"
    )


# Inter-service communication models

class InterServiceMessage(BaseModel):
    """Base model for all inter-service messages"""
    message_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique message identifier")
    message_type: MessageType = Field(..., description="Type of message")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")
    
    # Routing
    source_service: str = Field(..., description="Originating service")
    target_service: Optional[str] = Field(None, description="Target service (if applicable)")
    
    # Versioning
    schema_version: ContractVersion = Field(..., description="Message schema version")
    
    # Tracing
    correlation_id: Optional[str] = Field(None, description="Correlation ID for request tracing")
    parent_span_id: Optional[str] = Field(None, description="Parent span ID for distributed tracing")
    trace_id: Optional[str] = Field(None, description="Distributed trace ID")
    
    # Metadata
    headers: Dict[str, str] = Field(default_factory=dict, description="Message headers")
    context: Dict[str, Any] = Field(default_factory=dict, description="Execution context")


class ServiceRequest(InterServiceMessage):
    """Request message between services"""
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique request identifier")
    operation: str = Field(..., description="Requested operation")
    payload: Dict[str, Any] = Field(..., description="Request payload")
    
    # Timeout and retry
    timeout_ms: Optional[PositiveInt] = Field(None, description="Request timeout in milliseconds")
    retry_count: int = Field(default=0, ge=0, description="Current retry count")
    max_retries: int = Field(default=3, ge=0, description="Maximum retry attempts")
    
    # Quality of service
    priority: int = Field(default=5, ge=1, le=10, description="Request priority (1=highest, 10=lowest)")
    
    model_config = {"extra": "forbid"}


class ServiceResponse(InterServiceMessage):
    """Response message between services"""
    request_id: str = Field(..., description="ID of the original request")
    success: bool = Field(..., description="Whether the request was successful")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Response payload")
    
    # Error information (if success=False)
    error_code: Optional[str] = Field(None, description="Error code if failed")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    error_details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    
    # Performance metrics
    processing_time_ms: Optional[NonNegativeFloat] = Field(None, description="Processing time in milliseconds")
    
    model_config = {"extra": "forbid"}


class EventPayload(InterServiceMessage):
    """Event message for pub/sub communication"""
    event_name: str = Field(..., description="Event name/type")
    event_version: str = Field(..., description="Event schema version")
    payload: Dict[str, Any] = Field(..., description="Event payload")
    
    # Event metadata
    aggregate_id: Optional[str] = Field(None, description="Aggregate identifier for domain events")
    sequence_number: Optional[int] = Field(None, description="Event sequence number")
    
    # Publishing metadata
    published_at: datetime = Field(default_factory=datetime.utcnow, description="Publishing timestamp")
    
    model_config = {"extra": "forbid"}


# Quality gates and validation

class ValidationRule(BaseModel):
    """Custom validation rule definition"""
    rule_id: str = Field(..., description="Unique rule identifier")
    rule_name: str = Field(..., description="Human-readable rule name")
    description: str = Field(..., description="Rule description")
    severity: ValidationSeverity = Field(..., description="Validation severity")
    
    # Rule definition
    field_path: str = Field(..., description="Field path to validate (dot notation)")
    rule_type: str = Field(..., description="Type of validation rule")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Rule parameters")
    
    # Error handling
    error_message: str = Field(..., description="Error message when rule fails")
    suggested_fix: Optional[str] = Field(None, description="Suggested fix for rule violation")


class SLOThreshold(BaseModel):
    """Service Level Objective threshold definition"""
    slo_name: str = Field(..., description="SLO name")
    metric_name: str = Field(..., description="Metric name to measure")
    threshold_value: float = Field(..., description="Threshold value")
    comparison_operator: str = Field(..., description="Comparison operator (gt, lt, eq, etc.)")
    
    # Measurement
    measurement_window_seconds: PositiveInt = Field(..., description="Measurement window in seconds")
    evaluation_frequency_seconds: PositiveInt = Field(..., description="How often to evaluate")
    
    # Actions
    alert_on_violation: bool = Field(default=True, description="Whether to alert on threshold violation")
    block_deployment_on_violation: bool = Field(default=False, description="Whether to block deployment")
    
    @validator('comparison_operator')
    def validate_comparison_operator(cls, v):
        allowed_operators = ['gt', 'gte', 'lt', 'lte', 'eq', 'ne']
        if v not in allowed_operators:
            raise ValueError(f'Comparison operator must be one of {allowed_operators}')
        return v


class QualityGate(BaseModel):
    """Quality gate definition for deployment gating"""
    gate_id: str = Field(..., description="Unique gate identifier")
    gate_name: str = Field(..., description="Human-readable gate name")
    description: str = Field(..., description="Gate description")
    
    # Gate conditions
    validation_rules: List[ValidationRule] = Field(
        default_factory=list, description="Validation rules that must pass"
    )
    slo_thresholds: List[SLOThreshold] = Field(
        default_factory=list, description="SLO thresholds that must be met"
    )
    
    # Gate behavior
    blocking: bool = Field(default=True, description="Whether gate failures block deployment")
    timeout_seconds: PositiveInt = Field(default=300, description="Gate evaluation timeout")
    
    # Dependencies
    depends_on: List[str] = Field(default_factory=list, description="Other gates this depends on")


# Update forward references
ServiceContract.model_rebuild()
EndpointContract.model_rebuild()
RequestContract.model_rebuild()
ResponseContract.model_rebuild()
EventContract.model_rebuild()
ErrorContract.model_rebuild()