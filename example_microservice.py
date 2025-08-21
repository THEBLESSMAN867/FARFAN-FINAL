"""
Example implementation of a microservice using the comprehensive contract framework.

This example demonstrates:
- Shared Pydantic schemas for request/response validation
- Event versioning with semantic versioning headers
- OpenTelemetry instrumentation for distributed tracing
- SLO/SLI metrics using Prometheus exporters
- Automated quality gates
- Service registry integration
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, Request
from fastapi.responses import JSONResponse

# Import our microservices framework
from microservices_framework.contracts.base import (
    BaseRequest, BaseResponse, HealthCheckResponse, ServiceStatus,
    ServiceRegistration, ServiceEndpoint
)
from microservices_framework.contracts.events import DocumentEvent, ProcessingEvent
from microservices_framework.contracts.versioning import VersionHeaders, SemanticVersion

from microservices_framework.tracing.instrumentation import (
    initialize_tracing, TracingConfiguration, trace_method
)
from microservices_framework.tracing.fastapi_middleware import setup_tracing_middleware
from microservices_framework.tracing.context import create_distributed_tracer

from microservices_framework.metrics.prometheus_exporter import (
    create_prometheus_exporter, BusinessMetricsCollector
)
from microservices_framework.metrics.slo_sli import create_sli_collector, create_slo_monitor, StandardSLOs
from microservices_framework.metrics.collectors import (
    create_ray_metrics_collector, create_business_metrics_collector
)
from microservices_framework.metrics.alerts import create_alert_manager, StandardAlertRules

from microservices_framework.registry.service_registry import create_service_registry
from microservices_framework.quality_gates.schema_gates import (
    create_schema_gate_manager, StandardSchemaGates
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Service configuration
SERVICE_NAME = "pdt-processing-service"
SERVICE_VERSION = "1.2.0" 
SERVICE_PORT = 8000

# Initialize FastAPI app
app = FastAPI(
    title=SERVICE_NAME,
    version=SERVICE_VERSION,
    description="PDT Document Processing Service with Microservices Framework"
)

# Global components (would be initialized in main())
prometheus_exporter = None
sli_collector = None
slo_monitor = None
alert_manager = None
service_registry = None
distributed_tracer = None
schema_gate_manager = None
business_metrics = None

# Pydantic models for our service
class DocumentProcessingRequest(BaseRequest):
    """Request to process a document"""
    document_id: str
    document_url: str
    processing_options: Dict[str, any] = {}
    priority: str = "normal"

class DocumentProcessingResponse(BaseResponse[Dict[str, any]]):
    """Response from document processing"""
    document_id: str
    processing_status: str
    quality_score: float
    processing_time_ms: float
    output_artifacts: Dict[str, str]

# Service endpoints
@app.post("/process", response_model=DocumentProcessingResponse)
@trace_method("process_document")
async def process_document(
    request: DocumentProcessingRequest,
    background_tasks: BackgroundTasks,
    http_request: Request
) -> DocumentProcessingResponse:
    """Process a document with full instrumentation"""
    global prometheus_exporter, sli_collector, business_metrics, distributed_tracer
    
    start_time = datetime.now()
    
    try:
        # Extract version headers
        version_headers = VersionHeaders.from_http_headers(dict(http_request.headers))
        
        # Validate API version compatibility
        api_version = SemanticVersion.from_string(version_headers.api_version)
        service_version = SemanticVersion.from_string(SERVICE_VERSION)
        
        if not api_version.is_compatible_with(service_version):
            raise HTTPException(
                status_code=400,
                detail=f"API version {version_headers.api_version} not compatible with service version {SERVICE_VERSION}"
            )
        
        # Simulate document processing with tracing
        with distributed_tracer.trace_operation(
            "document_processing",
            attributes={
                "document.id": request.document_id,
                "document.url": request.document_url,
                "processing.priority": request.priority
            }
        ) as tracer:
            # Step 1: Download document
            tracer.add_step("download_document", {"url": request.document_url})
            await asyncio.sleep(0.1)  # Simulate download
            
            # Step 2: Process document
            tracer.add_step("process_content", {"options": str(request.processing_options)})
            await asyncio.sleep(0.5)  # Simulate processing
            
            # Step 3: Calculate quality score
            tracer.add_step("calculate_quality")
            quality_score = 0.85  # Simulated score
            
            # Step 4: Generate outputs
            tracer.add_step("generate_outputs")
            processing_time_ms = (datetime.now() - start_time).total_seconds() * 1000
            
            # Record metrics
            if sli_collector:
                sli_collector.record_request_success("process", processing_time_ms / 1000)
                sli_collector.record_quality_metric("document_quality", quality_score)
            
            if business_metrics:
                business_metrics.record_document_processed(
                    document_type="pdt",
                    status="success",
                    processing_duration=processing_time_ms / 1000,
                    document_size=1024000,  # Simulated
                    quality_score=quality_score
                )
            
            # Mark as successful
            tracer.mark_success(f"Document processed successfully with quality score {quality_score}")
        
        # Create response
        response_data = {
            "processing_details": {
                "steps_completed": 4,
                "quality_metrics": {
                    "completeness": quality_score,
                    "coherence": 0.90
                }
            }
        }
        
        return DocumentProcessingResponse(
            request_id=request.request_id,
            processing_time_ms=processing_time_ms,
            data=response_data,
            service_name=SERVICE_NAME,
            service_version=SERVICE_VERSION,
            service_instance_id="instance-1",
            document_id=request.document_id,
            processing_status="completed",
            quality_score=quality_score,
            output_artifacts={
                "processed_document": f"gs://output/{request.document_id}/processed.json",
                "quality_report": f"gs://output/{request.document_id}/quality.json"
            }
        )
        
    except Exception as e:
        # Record error metrics
        if sli_collector:
            sli_collector.record_request_failure("process", "processing_error", 0)
        
        if prometheus_exporter:
            prometheus_exporter.record_error("document_processing_error")
        
        logger.error(f"Document processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health", response_model=HealthCheckResponse)
async def health_check() -> HealthCheckResponse:
    """Health check with dependency status"""
    dependencies = []
    
    # Check service registry connection
    if service_registry:
        dependencies.append({
            "service_name": "service_registry",
            "service_url": "internal://registry",
            "status": ServiceStatus.HEALTHY,
            "response_time_ms": 5.0,
            "last_check": datetime.now()
        })
    
    return HealthCheckResponse(
        request_id="health-check",
        processing_time_ms=1.0,
        data={"status": "healthy"},
        service_name=SERVICE_NAME,
        service_version=SERVICE_VERSION,
        service_instance_id="instance-1",
        status=ServiceStatus.HEALTHY,
        dependencies=dependencies,
        system_info={
            "uptime_seconds": 3600,
            "version": SERVICE_VERSION,
            "environment": "production"
        },
        uptime_seconds=3600
    )

@app.get("/metrics")
async def get_metrics():
    """Prometheus metrics endpoint"""
    if prometheus_exporter:
        return Response(
            content=prometheus_exporter.get_metrics(),
            media_type="text/plain"
        )
    return {"error": "Metrics not available"}

@app.get("/slo-status")
async def get_slo_status():
    """Get SLO compliance status"""
    if slo_monitor:
        slo_results = slo_monitor.evaluate_all_slos()
        return {
            "slo_status": {slo_id: result.value for slo_id, result in slo_results.items()},
            "timestamp": datetime.now().isoformat()
        }
    return {"error": "SLO monitoring not available"}

# Service lifecycle management
async def startup_event():
    """Initialize service components"""
    global prometheus_exporter, sli_collector, slo_monitor, alert_manager
    global service_registry, distributed_tracer, schema_gate_manager, business_metrics
    
    logger.info(f"Starting {SERVICE_NAME} v{SERVICE_VERSION}")
    
    # 1. Initialize tracing
    tracing_config = TracingConfiguration(
        service_name=SERVICE_NAME,
        service_version=SERVICE_VERSION,
        environment="production",
        jaeger_endpoint="localhost:6832",
        console_exporter=True
    )
    initialize_tracing(tracing_config)
    setup_tracing_middleware(app, SERVICE_NAME)
    distributed_tracer = create_distributed_tracer(SERVICE_NAME)
    
    # 2. Initialize metrics
    prometheus_exporter = create_prometheus_exporter(SERVICE_NAME, SERVICE_VERSION)
    prometheus_exporter.start_metrics_server(8001)  # Metrics on separate port
    
    sli_collector = create_sli_collector(prometheus_exporter)
    slo_monitor = create_slo_monitor(sli_collector)
    
    # Register standard SLOs
    slo_monitor.register_slo(StandardSLOs.web_service_availability(SERVICE_NAME))
    slo_monitor.register_slo(StandardSLOs.web_service_latency(SERVICE_NAME))
    slo_monitor.register_slo(StandardSLOs.document_processing_quality(SERVICE_NAME))
    
    # 3. Initialize business metrics
    business_metrics = create_business_metrics_collector(prometheus_exporter)
    
    # 4. Initialize alerting
    alert_manager = create_alert_manager()
    alert_manager.register_alert_rule(StandardAlertRules.high_error_rate(SERVICE_NAME))
    alert_manager.register_alert_rule(StandardAlertRules.low_availability(SERVICE_NAME))
    alert_manager.register_alert_rule(StandardAlertRules.high_latency(SERVICE_NAME))
    
    # 5. Initialize service registry
    service_registry = create_service_registry("main", enable_persistence=True)
    await service_registry.start()
    
    # Register this service
    service_endpoints = [
        ServiceEndpoint(
            endpoint_id="process_document",
            path="/process",
            method="POST",
            description="Process PDT documents",
            version=SERVICE_VERSION
        ),
        ServiceEndpoint(
            endpoint_id="health_check",
            path="/health",
            method="GET", 
            description="Health check endpoint",
            version=SERVICE_VERSION
        )
    ]
    
    registration = ServiceRegistration(
        service_id=f"{SERVICE_NAME}-instance-1",
        service_name=SERVICE_NAME,
        service_version=SERVICE_VERSION,
        service_url=f"http://localhost:{SERVICE_PORT}",
        endpoints=service_endpoints,
        contract_version="1.0.0",
        capabilities=["document_processing", "pdt_analysis", "quality_assessment"],
        tags={"environment": "production", "region": "us-central1"}
    )
    
    await service_registry.register_service(registration)
    
    # 6. Initialize quality gates
    schema_gate_manager = create_schema_gate_manager()
    schema_gate_manager.register_gate(StandardSchemaGates.production_gate())
    
    logger.info("Service initialization completed successfully")

async def shutdown_event():
    """Cleanup service components"""
    global service_registry
    
    logger.info(f"Shutting down {SERVICE_NAME}")
    
    if service_registry:
        await service_registry.deregister_service(f"{SERVICE_NAME}-instance-1")
        await service_registry.stop()
    
    logger.info("Service shutdown completed")

# Register lifecycle events
app.add_event_handler("startup", startup_event)
app.add_event_handler("shutdown", shutdown_event)

# Error handling
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler with metrics"""
    if prometheus_exporter:
        prometheus_exporter.record_error("unhandled_exception")
    
    logger.error(f"Unhandled exception: {exc}")
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "request_id": getattr(request.state, 'correlation_id', 'unknown'),
            "timestamp": datetime.now().isoformat()
        }
    )

if __name__ == "__main__":
    # Run with uvicorn
    uvicorn.run(
        "example_microservice:app",
        host="0.0.0.0",
        port=SERVICE_PORT,
        reload=False,
        log_level="info"
    )