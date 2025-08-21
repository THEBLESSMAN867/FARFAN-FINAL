"""
Base contract schemas and utilities for microservices communication.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Union, Generic, TypeVar, Literal
from uuid import UUID, uuid4
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict, validator, model_validator
from pydantic.types import PositiveInt, NonNegativeFloat, constr

# Type variables for generic schemas
T = TypeVar('T')
ResponseData = TypeVar('ResponseData')

class ServiceStatus(str, Enum):
    """Standard service status enumeration"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    MAINTENANCE = "maintenance"


class ErrorSeverity(str, Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RequestPriority(str, Enum):
    """Request priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


# Base Models

class BaseRequest(BaseModel):
    """Base request schema with common fields"""
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique request identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Request timestamp")
    priority: RequestPriority = Field(default=RequestPriority.NORMAL, description="Request priority")
    timeout_seconds: Optional[PositiveInt] = Field(None, ge=1, le=300, description="Request timeout in seconds")
    correlation_id: Optional[str] = Field(None, description="Correlation ID for request tracking")
    
    # Service mesh headers
    service_name: str = Field(..., description="Name of the calling service")
    service_version: str = Field(..., description="Version of the calling service")
    
    model_config = ConfigDict(
        extra="allow",
        validate_assignment=True,
        use_enum_values=True
    )


class BaseResponse(BaseModel, Generic[ResponseData]):
    """Base response schema with common fields"""
    request_id: str = Field(..., description="Request identifier from the original request")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")
    processing_time_ms: NonNegativeFloat = Field(..., description="Processing time in milliseconds")
    
    # Response data
    data: Optional[ResponseData] = Field(None, description="Response data")
    success: bool = Field(default=True, description="Whether the request was successful")
    
    # Service information
    service_name: str = Field(..., description="Name of the responding service")
    service_version: str = Field(..., description="Version of the responding service")
    service_instance_id: str = Field(..., description="Instance ID of the responding service")
    
    model_config = ConfigDict(
        extra="allow",
        validate_assignment=True
    )


class ErrorDetail(BaseModel):
    """Detailed error information"""
    error_code: str = Field(..., description="Machine-readable error code")
    error_type: str = Field(..., description="Error type/category")
    message: str = Field(..., description="Human-readable error message")
    field: Optional[str] = Field(None, description="Field that caused the error (if applicable)")
    value: Optional[Any] = Field(None, description="Value that caused the error")
    severity: ErrorSeverity = Field(default=ErrorSeverity.MEDIUM, description="Error severity")


class ErrorResponse(BaseResponse[None]):
    """Standard error response schema"""
    success: bool = Field(default=False, description="Always false for error responses")
    errors: List[ErrorDetail] = Field(..., min_items=1, description="List of errors")
    debug_info: Optional[Dict[str, Any]] = Field(None, description="Debug information (dev/test only)")
    retry_after_seconds: Optional[PositiveInt] = Field(None, description="Seconds to wait before retry")


class PaginationRequest(BaseModel):
    """Standard pagination parameters"""
    page: PositiveInt = Field(default=1, ge=1, description="Page number (1-based)")
    size: PositiveInt = Field(default=20, ge=1, le=100, description="Items per page")
    sort_by: Optional[str] = Field(None, description="Field to sort by")
    sort_order: Literal["asc", "desc"] = Field(default="asc", description="Sort order")


class PaginationResponse(BaseModel):
    """Standard pagination metadata"""
    page: PositiveInt = Field(..., description="Current page number")
    size: PositiveInt = Field(..., description="Items per page")
    total_items: NonNegativeFloat = Field(..., description="Total number of items")
    total_pages: PositiveInt = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there are more pages")
    has_previous: bool = Field(..., description="Whether there are previous pages")


class PaginatedResponse(BaseResponse[List[T]], Generic[T]):
    """Paginated response wrapper"""
    pagination: PaginationResponse = Field(..., description="Pagination metadata")
    data: List[T] = Field(..., description="Paginated data items")


# Health Check Models

class ServiceDependency(BaseModel):
    """Service dependency health information"""
    service_name: str = Field(..., description="Name of the dependency service")
    service_url: str = Field(..., description="URL or endpoint of the dependency")
    status: ServiceStatus = Field(..., description="Current status of the dependency")
    response_time_ms: Optional[NonNegativeFloat] = Field(None, description="Last response time in milliseconds")
    last_check: datetime = Field(default_factory=datetime.utcnow, description="Last health check timestamp")
    error_message: Optional[str] = Field(None, description="Error message if unhealthy")


class HealthCheckResponse(BaseResponse[Dict[str, Any]]):
    """Health check response"""
    status: ServiceStatus = Field(..., description="Overall service status")
    dependencies: List[ServiceDependency] = Field(default_factory=list, description="Dependency health status")
    system_info: Dict[str, Any] = Field(default_factory=dict, description="System information")
    uptime_seconds: NonNegativeFloat = Field(..., description="Service uptime in seconds")


# Service Discovery Models

class ServiceEndpoint(BaseModel):
    """Service endpoint definition"""
    endpoint_id: str = Field(..., description="Unique endpoint identifier")
    path: str = Field(..., description="Endpoint path")
    method: str = Field(..., description="HTTP method")
    description: str = Field(..., description="Endpoint description")
    input_schema: Optional[Dict[str, Any]] = Field(None, description="Input schema definition")
    output_schema: Optional[Dict[str, Any]] = Field(None, description="Output schema definition")
    version: str = Field(..., description="Endpoint version")
    deprecated: bool = Field(default=False, description="Whether the endpoint is deprecated")


class ServiceRegistration(BaseModel):
    """Service registration information"""
    service_id: str = Field(..., description="Unique service identifier")
    service_name: str = Field(..., description="Service name")
    service_version: str = Field(..., description="Service version")
    service_url: str = Field(..., description="Service base URL")
    instance_id: str = Field(default_factory=lambda: str(uuid4()), description="Service instance ID")
    
    # Service metadata
    endpoints: List[ServiceEndpoint] = Field(default_factory=list, description="Available endpoints")
    contract_version: str = Field(..., description="Contract schema version")
    openapi_schema_url: Optional[str] = Field(None, description="OpenAPI schema URL")
    
    # Registration metadata
    registered_at: datetime = Field(default_factory=datetime.utcnow, description="Registration timestamp")
    heartbeat_interval_seconds: PositiveInt = Field(default=30, description="Heartbeat interval")
    
    # Service capabilities
    capabilities: List[str] = Field(default_factory=list, description="Service capabilities")
    tags: Dict[str, str] = Field(default_factory=dict, description="Service tags")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "service_id": "pdt-ingestion-service",
                "service_name": "PDT Ingestion Service",
                "service_version": "1.2.0",
                "service_url": "http://pdt-ingestion:8000",
                "contract_version": "1.0.0",
                "capabilities": ["pdf_processing", "ocr", "table_extraction"],
                "tags": {"environment": "production", "region": "us-central1"}
            }
        }
    )


# Batch Processing Models

class BatchItem(BaseModel, Generic[T]):
    """Individual item in a batch request"""
    item_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique item identifier")
    data: T = Field(..., description="Item data")
    priority: RequestPriority = Field(default=RequestPriority.NORMAL, description="Item priority")


class BatchRequest(BaseRequest, Generic[T]):
    """Batch processing request"""
    items: List[BatchItem[T]] = Field(..., min_items=1, max_items=100, description="Batch items")
    batch_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique batch identifier")
    max_parallel: PositiveInt = Field(default=5, ge=1, le=20, description="Maximum parallel processing")
    fail_fast: bool = Field(default=False, description="Stop processing on first failure")


class BatchItemResult(BaseModel, Generic[T]):
    """Result for individual batch item"""
    item_id: str = Field(..., description="Item identifier")
    success: bool = Field(..., description="Whether item processing succeeded")
    result: Optional[T] = Field(None, description="Processing result if successful")
    error: Optional[ErrorDetail] = Field(None, description="Error details if failed")
    processing_time_ms: NonNegativeFloat = Field(..., description="Processing time in milliseconds")


class BatchResponse(BaseResponse[List[BatchItemResult[T]]], Generic[T]):
    """Batch processing response"""
    batch_id: str = Field(..., description="Batch identifier")
    total_items: PositiveInt = Field(..., description="Total number of items")
    successful_items: NonNegativeFloat = Field(..., description="Number of successfully processed items")
    failed_items: NonNegativeFloat = Field(..., description="Number of failed items")
    results: List[BatchItemResult[T]] = Field(..., description="Individual item results")


# Configuration Models

class ServiceConfiguration(BaseModel):
    """Service configuration schema"""
    service_name: str = Field(..., description="Service name")
    service_version: str = Field(..., description="Service version")
    
    # Network configuration
    host: str = Field(default="0.0.0.0", description="Service host")
    port: PositiveInt = Field(default=8000, ge=1, le=65535, description="Service port")
    
    # Performance configuration
    max_concurrent_requests: PositiveInt = Field(default=100, description="Maximum concurrent requests")
    request_timeout_seconds: PositiveInt = Field(default=30, description="Default request timeout")
    
    # Feature flags
    enable_tracing: bool = Field(default=True, description="Enable distributed tracing")
    enable_metrics: bool = Field(default=True, description="Enable metrics collection")
    enable_auth: bool = Field(default=True, description="Enable authentication")
    
    # External service URLs
    registry_url: Optional[str] = Field(None, description="Service registry URL")
    metrics_endpoint: Optional[str] = Field(None, description="Metrics endpoint URL")
    tracing_endpoint: Optional[str] = Field(None, description="Tracing endpoint URL")
    
    model_config = ConfigDict(
        env_prefix="SERVICE_",
        case_sensitive=False
    )