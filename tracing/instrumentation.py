"""
OpenTelemetry instrumentation setup for comprehensive distributed tracing.
"""

import os
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.ray import RayInstrumentor
from opentelemetry.semantic_conventions.resource import ResourceAttributes

logger = logging.getLogger(__name__)


@dataclass
class TracingConfig:
    """Configuration for OpenTelemetry instrumentation"""
    # Service identification
    service_name: str = "pdt-ingestion-engine"
    service_version: str = "1.0.0"
    service_namespace: str = "pdt"
    environment: str = "development"
    
    # Jaeger configuration
    jaeger_endpoint: Optional[str] = None
    jaeger_agent_host: str = "localhost"
    jaeger_agent_port: int = 6831
    
    # Prometheus configuration
    prometheus_endpoint: str = "http://localhost:9090"
    metrics_port: int = 8000
    
    # Sampling configuration
    trace_sample_rate: float = 1.0  # Sample all traces in development
    
    # Export configuration
    export_console: bool = False
    export_jaeger: bool = True
    export_prometheus: bool = True
    
    # Instrumentation options
    instrument_fastapi: bool = True
    instrument_requests: bool = True
    instrument_sqlalchemy: bool = True
    instrument_ray: bool = True
    
    # Custom attributes
    custom_resource_attributes: Dict[str, str] = None
    
    def __post_init__(self):
        if self.custom_resource_attributes is None:
            self.custom_resource_attributes = {}
        
        # Set Jaeger endpoint from environment if not provided
        if self.jaeger_endpoint is None:
            self.jaeger_endpoint = os.getenv(
                "JAEGER_ENDPOINT", 
                f"http://{self.jaeger_agent_host}:14268/api/traces"
            )


class InstrumentationManager:
    """Manages OpenTelemetry instrumentation lifecycle"""
    
    def __init__(self, config: TracingConfig):
        self.config = config
        self.tracer_provider: Optional[TracerProvider] = None
        self.meter_provider: Optional[MeterProvider] = None
        self._initialized = False
        
    def setup(self) -> None:
        """Initialize OpenTelemetry instrumentation"""
        if self._initialized:
            logger.warning("Instrumentation already initialized")
            return
            
        try:
            self._setup_resource()
            self._setup_tracing()
            self._setup_metrics()
            self._setup_instrumentations()
            
            self._initialized = True
            logger.info(f"OpenTelemetry instrumentation initialized for {self.config.service_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize OpenTelemetry instrumentation: {e}")
            raise
    
    def _setup_resource(self) -> Resource:
        """Create resource with service information"""
        resource_attributes = {
            ResourceAttributes.SERVICE_NAME: self.config.service_name,
            ResourceAttributes.SERVICE_VERSION: self.config.service_version,
            ResourceAttributes.SERVICE_NAMESPACE: self.config.service_namespace,
            ResourceAttributes.DEPLOYMENT_ENVIRONMENT: self.config.environment,
        }
        
        # Add custom attributes
        resource_attributes.update(self.config.custom_resource_attributes)
        
        self.resource = Resource.create(resource_attributes)
        return self.resource
    
    def _setup_tracing(self) -> None:
        """Setup distributed tracing with exporters"""
        # Create tracer provider
        self.tracer_provider = TracerProvider(
            resource=self.resource,
            sampler=trace.sampling.TraceIdRatioBased(self.config.trace_sample_rate)
        )
        
        # Setup exporters
        if self.config.export_console:
            console_exporter = ConsoleSpanExporter()
            span_processor = BatchSpanProcessor(console_exporter)
            self.tracer_provider.add_span_processor(span_processor)
        
        if self.config.export_jaeger:
            jaeger_exporter = JaegerExporter(
                endpoint=self.config.jaeger_endpoint,
            )
            span_processor = BatchSpanProcessor(jaeger_exporter)
            self.tracer_provider.add_span_processor(span_processor)
        
        # Set global tracer provider
        trace.set_tracer_provider(self.tracer_provider)
        
        logger.info("Tracing setup completed")
    
    def _setup_metrics(self) -> None:
        """Setup metrics collection with Prometheus"""
        readers = []
        
        if self.config.export_prometheus:
            prometheus_reader = PrometheusMetricReader()
            readers.append(prometheus_reader)
        
        self.meter_provider = MeterProvider(
            resource=self.resource,
            metric_readers=readers
        )
        
        # Set global meter provider
        metrics.set_meter_provider(self.meter_provider)
        
        logger.info("Metrics setup completed")
    
    def _setup_instrumentations(self) -> None:
        """Setup automatic instrumentations"""
        # FastAPI instrumentation
        if self.config.instrument_fastapi:
            FastAPIInstrumentor.instrument()
            logger.info("FastAPI instrumentation enabled")
        
        # Requests instrumentation
        if self.config.instrument_requests:
            RequestsInstrumentor().instrument()
            logger.info("Requests instrumentation enabled")
        
        # SQLAlchemy instrumentation
        if self.config.instrument_sqlalchemy:
            SQLAlchemyInstrumentor().instrument()
            logger.info("SQLAlchemy instrumentation enabled")
        
        # Ray instrumentation
        if self.config.instrument_ray:
            try:
                RayInstrumentor().instrument()
                logger.info("Ray instrumentation enabled")
            except ImportError:
                logger.warning("Ray not available, skipping instrumentation")
    
    def get_tracer(self, name: str) -> trace.Tracer:
        """Get a tracer instance"""
        if not self._initialized:
            raise RuntimeError("Instrumentation not initialized. Call setup() first.")
        return trace.get_tracer(name)
    
    def get_meter(self, name: str) -> metrics.Meter:
        """Get a meter instance"""
        if not self._initialized:
            raise RuntimeError("Instrumentation not initialized. Call setup() first.")
        return metrics.get_meter(name)
    
    def shutdown(self) -> None:
        """Shutdown instrumentation and flush data"""
        if not self._initialized:
            return
            
        try:
            # Uninstrument all
            if self.config.instrument_fastapi:
                FastAPIInstrumentor.uninstrument()
            if self.config.instrument_requests:
                RequestsInstrumentor().uninstrument()
            if self.config.instrument_sqlalchemy:
                SQLAlchemyInstrumentor().uninstrument()
            if self.config.instrument_ray:
                try:
                    RayInstrumentor().uninstrument()
                except ImportError:
                    pass
            
            # Shutdown providers
            if self.tracer_provider:
                self.tracer_provider.shutdown()
            if self.meter_provider:
                self.meter_provider.shutdown()
            
            logger.info("OpenTelemetry instrumentation shutdown completed")
            
        except Exception as e:
            logger.error(f"Error during instrumentation shutdown: {e}")
        finally:
            self._initialized = False


# Global instrumentation manager instance
_instrumentation_manager: Optional[InstrumentationManager] = None


def setup_instrumentation(config: Optional[TracingConfig] = None) -> InstrumentationManager:
    """Setup global OpenTelemetry instrumentation"""
    global _instrumentation_manager
    
    if config is None:
        config = TracingConfig()
    
    if _instrumentation_manager is not None:
        logger.warning("Instrumentation already setup, returning existing manager")
        return _instrumentation_manager
    
    _instrumentation_manager = InstrumentationManager(config)
    _instrumentation_manager.setup()
    
    return _instrumentation_manager


def get_instrumentation_manager() -> Optional[InstrumentationManager]:
    """Get the global instrumentation manager"""
    return _instrumentation_manager


def get_tracer(name: str) -> trace.Tracer:
    """Get a tracer instance from the global manager"""
    if _instrumentation_manager is None:
        # Auto-setup with default config if not initialized
        setup_instrumentation()
    return _instrumentation_manager.get_tracer(name)


def get_meter(name: str) -> metrics.Meter:
    """Get a meter instance from the global manager"""
    if _instrumentation_manager is None:
        # Auto-setup with default config if not initialized
        setup_instrumentation()
    return _instrumentation_manager.get_meter(name)


def shutdown_instrumentation() -> None:
    """Shutdown global instrumentation"""
    global _instrumentation_manager
    if _instrumentation_manager is not None:
        _instrumentation_manager.shutdown()
        _instrumentation_manager = None


# Configuration from environment variables
def create_config_from_env() -> TracingConfig:
    """Create tracing configuration from environment variables"""
    return TracingConfig(
        service_name=os.getenv("OTEL_SERVICE_NAME", "pdt-ingestion-engine"),
        service_version=os.getenv("OTEL_SERVICE_VERSION", "1.0.0"),
        service_namespace=os.getenv("OTEL_SERVICE_NAMESPACE", "pdt"),
        environment=os.getenv("OTEL_ENVIRONMENT", "development"),
        jaeger_endpoint=os.getenv("JAEGER_ENDPOINT"),
        jaeger_agent_host=os.getenv("JAEGER_AGENT_HOST", "localhost"),
        jaeger_agent_port=int(os.getenv("JAEGER_AGENT_PORT", "6831")),
        prometheus_endpoint=os.getenv("PROMETHEUS_ENDPOINT", "http://localhost:9090"),
        metrics_port=int(os.getenv("METRICS_PORT", "8000")),
        trace_sample_rate=float(os.getenv("OTEL_TRACES_SAMPLER_ARG", "1.0")),
        export_console=os.getenv("OTEL_EXPORTER_CONSOLE", "false").lower() == "true",
        export_jaeger=os.getenv("OTEL_EXPORTER_JAEGER", "true").lower() == "true",
        export_prometheus=os.getenv("OTEL_EXPORTER_PROMETHEUS", "true").lower() == "true",
        custom_resource_attributes={
            k.replace("OTEL_RESOURCE_ATTRIBUTE_", ""): v 
            for k, v in os.environ.items() 
            if k.startswith("OTEL_RESOURCE_ATTRIBUTE_")
        }
    )