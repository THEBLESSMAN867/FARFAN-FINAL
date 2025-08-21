"""
FastAPI middleware for distributed tracing and request correlation.
"""

import time
import logging
from typing import Dict, List, Optional, Any, Callable
from uuid import uuid4
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from fastapi import FastAPI

from opentelemetry import trace, baggage, propagate
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.trace import Status, StatusCode, SpanKind
from opentelemetry.semconv.trace import SpanAttributes
from opentelemetry.propagators.composite import CompositeHTTPPropagator

from .instrumentation import get_service_tracer, add_span_attributes, add_span_event
from ..contracts.versioning import VersionHeaders

logger = logging.getLogger(__name__)

class TracingMiddleware(BaseHTTPMiddleware):
    """Custom tracing middleware with enhanced features"""
    
    def __init__(
        self,
        app,
        service_name: str,
        excluded_paths: Optional[List[str]] = None,
        include_request_body: bool = False,
        include_response_body: bool = False,
        max_body_size: int = 1024
    ):
        super().__init__(app)
        self.service_name = service_name
        self.excluded_paths = excluded_paths or ["/health", "/metrics", "/docs", "/openapi.json"]
        self.include_request_body = include_request_body
        self.include_response_body = include_response_body
        self.max_body_size = max_body_size
        self.tracer = trace.get_tracer(__name__)
        self.service_tracer = get_service_tracer(service_name)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process HTTP request with tracing"""
        # Skip tracing for excluded paths
        if any(request.url.path.startswith(path) for path in self.excluded_paths):
            return await call_next(request)
        
        # Extract tracing context from headers
        self._extract_trace_context(request)
        
        # Create correlation ID
        correlation_id = request.headers.get("X-Correlation-ID", str(uuid4()))
        
        # Create span for request
        span_name = f"{request.method} {request.url.path}"
        
        with self.tracer.start_as_current_span(span_name, kind=SpanKind.SERVER) as span:
            # Add standard HTTP attributes
            self._add_http_attributes(span, request, correlation_id)
            
            # Add version headers if present
            self._add_version_attributes(span, request)
            
            # Add baggage to span
            self._add_baggage_attributes(span)
            
            # Record request body if enabled
            if self.include_request_body:
                await self._record_request_body(span, request)
            
            start_time = time.time()
            
            try:
                # Process request
                response = await call_next(request)
                
                # Calculate processing time
                processing_time_ms = (time.time() - start_time) * 1000
                
                # Add response attributes
                self._add_response_attributes(span, response, processing_time_ms)
                
                # Record response body if enabled
                if self.include_response_body:
                    await self._record_response_body(span, response)
                
                # Add correlation ID to response
                response.headers["X-Correlation-ID"] = correlation_id
                
                # Set span status
                if response.status_code >= 400:
                    span.set_status(Status(StatusCode.ERROR, f"HTTP {response.status_code}"))
                else:
                    span.set_status(Status(StatusCode.OK))
                
                return response
                
            except Exception as e:
                # Record exception
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                
                # Add error event
                add_span_event("exception", {
                    "exception.type": type(e).__name__,
                    "exception.message": str(e)
                })
                
                raise
    
    def _extract_trace_context(self, request: Request) -> None:
        """Extract tracing context from request headers"""
        # Convert headers to dict for propagator
        carrier = dict(request.headers)
        
        # Extract context
        context = propagate.extract(carrier)
        
        # Attach context to current request
        # This sets the parent span context for child spans
        if context:
            trace.set_span_in_context(trace.get_current_span(), context)
    
    def _add_http_attributes(self, span: trace.Span, request: Request, correlation_id: str) -> None:
        """Add standard HTTP attributes to span"""
        # HTTP method and URL
        span.set_attribute(SpanAttributes.HTTP_METHOD, request.method)
        span.set_attribute(SpanAttributes.HTTP_URL, str(request.url))
        span.set_attribute(SpanAttributes.HTTP_SCHEME, request.url.scheme)
        span.set_attribute(SpanAttributes.HTTP_HOST, request.url.hostname or "unknown")
        span.set_attribute(SpanAttributes.HTTP_TARGET, request.url.path)
        
        # Request details
        span.set_attribute("http.request_size", request.headers.get("content-length", "0"))
        span.set_attribute("http.user_agent", request.headers.get("user-agent", ""))
        span.set_attribute("http.correlation_id", correlation_id)
        
        # Service information
        span.set_attribute("service.name", self.service_name)
        
        # Client information
        client_host = request.client.host if request.client else "unknown"
        span.set_attribute("net.peer.ip", client_host)
    
    def _add_version_attributes(self, span: trace.Span, request: Request) -> None:
        """Add version-related attributes from headers"""
        try:
            version_headers = VersionHeaders.from_http_headers(dict(request.headers))
            span.set_attribute("api.version", version_headers.api_version)
            span.set_attribute("contract.version", version_headers.contract_version)
            
            if version_headers.client_version:
                span.set_attribute("client.version", version_headers.client_version)
            
            if version_headers.deprecated_version:
                span.set_attribute("api.deprecated", version_headers.deprecated_version)
                add_span_event("api_version_deprecated", {
                    "version": version_headers.api_version
                })
        except Exception as e:
            logger.debug(f"Could not extract version headers: {e}")
    
    def _add_baggage_attributes(self, span: trace.Span) -> None:
        """Add baggage items as span attributes"""
        baggage_items = baggage.get_all()
        for key, value in baggage_items.items():
            span.set_attribute(f"baggage.{key}", value)
    
    async def _record_request_body(self, span: trace.Span, request: Request) -> None:
        """Record request body in span (if enabled)"""
        try:
            body = await request.body()
            if len(body) <= self.max_body_size:
                # Store body as string if it's text content
                content_type = request.headers.get("content-type", "")
                if "application/json" in content_type or "text/" in content_type:
                    span.set_attribute("http.request.body", body.decode("utf-8", errors="replace"))
                else:
                    span.set_attribute("http.request.body_size", len(body))
            else:
                span.set_attribute("http.request.body_size", len(body))
                span.set_attribute("http.request.body_truncated", True)
        except Exception as e:
            logger.debug(f"Could not record request body: {e}")
    
    async def _record_response_body(self, span: trace.Span, response: Response) -> None:
        """Record response body in span (if enabled)"""
        try:
            if hasattr(response, 'body') and len(response.body) <= self.max_body_size:
                content_type = response.headers.get("content-type", "")
                if "application/json" in content_type or "text/" in content_type:
                    span.set_attribute("http.response.body", response.body.decode("utf-8", errors="replace"))
                else:
                    span.set_attribute("http.response.body_size", len(response.body))
        except Exception as e:
            logger.debug(f"Could not record response body: {e}")
    
    def _add_response_attributes(self, span: trace.Span, response: Response, processing_time_ms: float) -> None:
        """Add response attributes to span"""
        # HTTP response attributes
        span.set_attribute(SpanAttributes.HTTP_STATUS_CODE, response.status_code)
        span.set_attribute("http.response_size", response.headers.get("content-length", "0"))
        span.set_attribute("http.processing_time_ms", processing_time_ms)
        
        # Performance attributes
        if processing_time_ms > 1000:  # Slow request threshold
            add_span_event("slow_request", {
                "processing_time_ms": processing_time_ms
            })


class RequestCorrelationMiddleware(BaseHTTPMiddleware):
    """Middleware for request correlation across services"""
    
    def __init__(
        self,
        app,
        header_name: str = "X-Correlation-ID",
        generate_if_missing: bool = True
    ):
        super().__init__(app)
        self.header_name = header_name
        self.generate_if_missing = generate_if_missing
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add correlation ID to request"""
        correlation_id = request.headers.get(self.header_name)
        
        if not correlation_id and self.generate_if_missing:
            correlation_id = str(uuid4())
            # Add to request state for access in route handlers
            request.state.correlation_id = correlation_id
        
        # Add correlation ID to baggage for automatic propagation
        if correlation_id:
            baggage.set_baggage("correlation.id", correlation_id)
            baggage.set_baggage("service.name", "current_service")  # Should be configurable
        
        response = await call_next(request)
        
        # Add correlation ID to response headers
        if correlation_id:
            response.headers[self.header_name] = correlation_id
        
        return response


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware for collecting request metrics alongside tracing"""
    
    def __init__(
        self,
        app,
        service_name: str,
        collect_histograms: bool = True,
        collect_counters: bool = True
    ):
        super().__init__(app)
        self.service_name = service_name
        self.collect_histograms = collect_histograms
        self.collect_counters = collect_counters
        
        # Initialize metrics (would typically use Prometheus client)
        # This is a placeholder for actual metrics implementation
        self.request_counter = None
        self.request_duration = None
        self.request_size = None
        self.response_size = None
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Collect metrics for requests"""
        start_time = time.time()
        
        # Get request size
        request_size = int(request.headers.get("content-length", "0"))
        
        response = await call_next(request)
        
        # Calculate processing time
        processing_time = time.time() - start_time
        
        # Get response size
        response_size = int(response.headers.get("content-length", "0"))
        
        # Add metrics to current span
        current_span = trace.get_current_span()
        if current_span.is_recording():
            current_span.set_attribute("metrics.request_size_bytes", request_size)
            current_span.set_attribute("metrics.response_size_bytes", response_size)
            current_span.set_attribute("metrics.processing_time_seconds", processing_time)
        
        # Record metrics (implementation would depend on metrics backend)
        self._record_metrics(request, response, processing_time, request_size, response_size)
        
        return response
    
    def _record_metrics(
        self,
        request: Request,
        response: Response,
        processing_time: float,
        request_size: int,
        response_size: int
    ) -> None:
        """Record metrics to backend (placeholder)"""
        # This would record to Prometheus or other metrics backend
        pass


def setup_tracing_middleware(
    app: FastAPI,
    service_name: str,
    enable_fastapi_instrumentation: bool = True,
    tracing_config: Optional[Dict[str, Any]] = None
) -> None:
    """Setup comprehensive tracing middleware for FastAPI application"""
    
    # Default configuration
    config = {
        "excluded_paths": ["/health", "/metrics", "/docs", "/openapi.json", "/favicon.ico"],
        "include_request_body": False,
        "include_response_body": False,
        "max_body_size": 1024,
        "enable_correlation": True,
        "enable_metrics": True
    }
    
    if tracing_config:
        config.update(tracing_config)
    
    # Add correlation middleware first
    if config.get("enable_correlation", True):
        app.add_middleware(RequestCorrelationMiddleware)
    
    # Add metrics middleware
    if config.get("enable_metrics", True):
        app.add_middleware(
            MetricsMiddleware,
            service_name=service_name
        )
    
    # Add custom tracing middleware
    app.add_middleware(
        TracingMiddleware,
        service_name=service_name,
        excluded_paths=config["excluded_paths"],
        include_request_body=config["include_request_body"],
        include_response_body=config["include_response_body"],
        max_body_size=config["max_body_size"]
    )
    
    # Add FastAPI auto-instrumentation
    if enable_fastapi_instrumentation:
        FastAPIInstrumentor.instrument_app(
            app,
            excluded_urls=",".join(config["excluded_paths"])
        )
    
    logger.info(f"Tracing middleware setup completed for service: {service_name}")


# Utility functions for route handlers

def get_correlation_id(request: Request) -> Optional[str]:
    """Get correlation ID from request"""
    return getattr(request.state, 'correlation_id', None) or request.headers.get("X-Correlation-ID")

def add_request_attributes(**attributes) -> None:
    """Add custom attributes to current request span"""
    add_span_attributes(**attributes)

def add_request_event(name: str, attributes: Optional[Dict[str, Any]] = None) -> None:
    """Add event to current request span"""
    add_span_event(name, attributes or {})