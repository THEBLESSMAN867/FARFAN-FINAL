"""
OpenTelemetry instrumentation setup and configuration for distributed tracing.
"""

import os
import logging
from typing import Dict, List, Optional, Any, Callable
from contextlib import contextmanager

from opentelemetry import trace, baggage, propagate
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.propagators.b3 import B3MultiFormat, B3SingleFormat
from opentelemetry.propagators.jaeger import JaegerPropagator
from opentelemetry.propagators.baggage import W3CBaggagePropagator
from opentelemetry.propagators.composite import CompositeHTTPPropagator
from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_VERSION, SERVICE_INSTANCE_ID
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.semconv.trace import SpanAttributes
from opentelemetry.trace import Status, StatusCode, Span
from opentelemetry.util.http import get_excluded_urls

# Configure logging
logger = logging.getLogger(__name__)

class TracingConfiguration:
    """Configuration for OpenTelemetry tracing"""
    
    def __init__(
        self,
        service_name: str,
        service_version: str = "1.0.0",
        service_instance_id: Optional[str] = None,
        environment: str = "development",
        jaeger_endpoint: Optional[str] = None,
        otlp_endpoint: Optional[str] = None,
        console_exporter: bool = False,
        sampling_rate: float = 1.0,
        excluded_urls: Optional[List[str]] = None,
        custom_attributes: Optional[Dict[str, str]] = None
    ):
        self.service_name = service_name
        self.service_version = service_version
        self.service_instance_id = service_instance_id or f"{service_name}-{os.getpid()}"
        self.environment = environment
        self.jaeger_endpoint = jaeger_endpoint
        self.otlp_endpoint = otlp_endpoint
        self.console_exporter = console_exporter
        self.sampling_rate = sampling_rate
        self.excluded_urls = excluded_urls or []
        self.custom_attributes = custom_attributes or {}


class TracingManager:
    """Centralized tracing management"""
    
    def __init__(self, config: TracingConfiguration):
        self.config = config
        self.tracer_provider: Optional[TracerProvider] = None
        self.tracer = None
        self.is_initialized = False
    
    def initialize(self) -> None:
        """Initialize OpenTelemetry tracing"""
        if self.is_initialized:
            logger.warning("Tracing already initialized")
            return
        
        # Create resource
        resource_attributes = {
            SERVICE_NAME: self.config.service_name,
            SERVICE_VERSION: self.config.service_version,
            SERVICE_INSTANCE_ID: self.config.service_instance_id,
            "environment": self.config.environment,
            **self.config.custom_attributes
        }
        resource = Resource.create(resource_attributes)
        
        # Create tracer provider
        self.tracer_provider = TracerProvider(resource=resource)
        trace.set_tracer_provider(self.tracer_provider)
        
        # Configure exporters
        self._configure_exporters()
        
        # Configure propagators
        self._configure_propagators()
        
        # Get tracer
        self.tracer = trace.get_tracer(
            instrumenting_module_name=__name__,
            instrumenting_library_version=self.config.service_version
        )
        
        # Auto-instrument frameworks
        self._auto_instrument()
        
        self.is_initialized = True
        logger.info(f"Tracing initialized for service: {self.config.service_name}")
    
    def _configure_exporters(self) -> None:
        """Configure span exporters"""
        exporters = []
        
        # Console exporter (for development)
        if self.config.console_exporter:
            exporters.append(ConsoleSpanExporter())
        
        # Jaeger exporter
        if self.config.jaeger_endpoint:
            jaeger_exporter = JaegerExporter(
                agent_host_name=self.config.jaeger_endpoint.split(':')[0] if ':' in self.config.jaeger_endpoint else self.config.jaeger_endpoint,
                agent_port=int(self.config.jaeger_endpoint.split(':')[1]) if ':' in self.config.jaeger_endpoint else 6832,
            )
            exporters.append(jaeger_exporter)
        
        # OTLP exporter
        if self.config.otlp_endpoint:
            otlp_exporter = OTLPSpanExporter(
                endpoint=self.config.otlp_endpoint,
                headers={"Authorization": f"Bearer {os.getenv('OTLP_TOKEN', '')}"}
            )
            exporters.append(otlp_exporter)
        
        # Add batch processors
        for exporter in exporters:
            batch_processor = BatchSpanProcessor(exporter)
            self.tracer_provider.add_span_processor(batch_processor)
    
    def _configure_propagators(self) -> None:
        """Configure trace context propagators"""
        propagators = [
            # W3C Trace Context (default)
            trace.get_tracer_provider().get_tracer(__name__).start_span("dummy").get_span_context(),
            # B3 propagation for Zipkin compatibility
            B3MultiFormat(),
            B3SingleFormat(),
            # Jaeger propagation
            JaegerPropagator(),
            # Baggage propagation
            W3CBaggagePropagator()
        ]
        
        # Set composite propagator
        composite_propagator = CompositeHTTPPropagator(propagators)
        propagate.set_global_textmap(composite_propagator)
    
    def _auto_instrument(self) -> None:
        """Auto-instrument common frameworks"""
        # HTTP clients
        HTTPXClientInstrumentor().instrument(
            excluded_urls=get_excluded_urls("OTEL_PYTHON_HTTPX_EXCLUDED_URLS")
        )
        RequestsInstrumentor().instrument(
            excluded_urls=get_excluded_urls("OTEL_PYTHON_REQUESTS_EXCLUDED_URLS")
        )
        
        # Logging
        LoggingInstrumentor().instrument(set_logging_format=True)
        
        # SQLAlchemy (if available)
        try:
            import sqlalchemy
            SQLAlchemyInstrumentor().instrument()
        except ImportError:
            logger.debug("SQLAlchemy not available, skipping instrumentation")
    
    def get_tracer(self) -> trace.Tracer:
        """Get tracer instance"""
        if not self.is_initialized:
            raise RuntimeError("Tracing not initialized. Call initialize() first.")
        return self.tracer
    
    def shutdown(self) -> None:
        """Shutdown tracing"""
        if self.tracer_provider:
            self.tracer_provider.shutdown()
            self.is_initialized = False
            logger.info("Tracing shutdown completed")


# Decorators and Context Managers

def trace_method(
    name: Optional[str] = None,
    attributes: Optional[Dict[str, Any]] = None,
    record_exception: bool = True
):
    """Decorator to trace method calls"""
    def decorator(func: Callable) -> Callable:
        def wrapper(*args, **kwargs):
            span_name = name or f"{func.__module__}.{func.__qualname__}"
            tracer = trace.get_tracer(__name__)
            
            with tracer.start_as_current_span(span_name) as span:
                # Add custom attributes
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)
                
                # Add function metadata
                span.set_attribute("function.name", func.__name__)
                span.set_attribute("function.module", func.__module__)
                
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


@contextmanager
def trace_span(
    name: str,
    attributes: Optional[Dict[str, Any]] = None,
    kind: trace.SpanKind = trace.SpanKind.INTERNAL
):
    """Context manager for manual span creation"""
    tracer = trace.get_tracer(__name__)
    
    with tracer.start_as_current_span(name, kind=kind) as span:
        # Add custom attributes
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        
        try:
            yield span
        except Exception as e:
            span.record_exception(e)
            span.set_status(Status(StatusCode.ERROR, str(e)))
            raise


def add_span_attributes(**attributes) -> None:
    """Add attributes to current span"""
    current_span = trace.get_current_span()
    if current_span.is_recording():
        for key, value in attributes.items():
            current_span.set_attribute(key, value)


def add_span_event(name: str, attributes: Optional[Dict[str, Any]] = None) -> None:
    """Add event to current span"""
    current_span = trace.get_current_span()
    if current_span.is_recording():
        current_span.add_event(name, attributes or {})


def set_span_error(error: Exception) -> None:
    """Mark current span as error"""
    current_span = trace.get_current_span()
    if current_span.is_recording():
        current_span.record_exception(error)
        current_span.set_status(Status(StatusCode.ERROR, str(error)))


# Service-to-Service Tracing Utilities

class ServiceTracer:
    """Utilities for tracing service interactions"""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.tracer = trace.get_tracer(__name__)
    
    @contextmanager
    def trace_service_call(
        self,
        target_service: str,
        operation: str,
        method: str = "POST",
        endpoint: str = "",
        **attributes
    ):
        """Trace outgoing service call"""
        span_name = f"{self.service_name} -> {target_service}.{operation}"
        
        with self.tracer.start_as_current_span(span_name, kind=trace.SpanKind.CLIENT) as span:
            # Add HTTP attributes
            span.set_attribute(SpanAttributes.HTTP_METHOD, method)
            span.set_attribute(SpanAttributes.HTTP_URL, endpoint)
            span.set_attribute("service.target", target_service)
            span.set_attribute("service.operation", operation)
            
            # Add custom attributes
            for key, value in attributes.items():
                span.set_attribute(key, value)
            
            try:
                yield span
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise
    
    @contextmanager
    def trace_service_handler(
        self,
        operation: str,
        **attributes
    ):
        """Trace incoming service request handling"""
        span_name = f"{self.service_name}.{operation}"
        
        with self.tracer.start_as_current_span(span_name, kind=trace.SpanKind.SERVER) as span:
            # Add service attributes
            span.set_attribute("service.name", self.service_name)
            span.set_attribute("service.operation", operation)
            
            # Add custom attributes
            for key, value in attributes.items():
                span.set_attribute(key, value)
            
            try:
                yield span
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise


# Sampling Strategies

class CustomSampler:
    """Custom sampling strategies for trace collection"""
    
    @staticmethod
    def probability_sampler(probability: float):
        """Probability-based sampling"""
        from opentelemetry.sdk.trace.sampling import TraceIdRatioBasedSampler
        return TraceIdRatioBasedSampler(probability)
    
    @staticmethod
    def rate_limiting_sampler(max_traces_per_second: int):
        """Rate-limiting sampler"""
        from opentelemetry.sdk.trace.sampling import RateLimitingSampler
        return RateLimitingSampler(max_traces_per_second)
    
    @staticmethod
    def parent_based_sampler(root_sampler):
        """Parent-based sampling"""
        from opentelemetry.sdk.trace.sampling import ParentBased
        return ParentBased(root_sampler)


# Global tracing instance
_tracing_manager: Optional[TracingManager] = None

def initialize_tracing(config: TracingConfiguration) -> TracingManager:
    """Initialize global tracing"""
    global _tracing_manager
    _tracing_manager = TracingManager(config)
    _tracing_manager.initialize()
    return _tracing_manager

def get_tracing_manager() -> Optional[TracingManager]:
    """Get global tracing manager"""
    return _tracing_manager

def get_service_tracer(service_name: str) -> ServiceTracer:
    """Get service tracer instance"""
    return ServiceTracer(service_name)