"""
FastAPI middleware for distributed tracing and request correlation.
"""

import time
import uuid
import logging
from typing import Callable, Optional, Dict, Any

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from opentelemetry import trace, context, baggage
from opentelemetry.trace import Status, StatusCode
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from opentelemetry.baggage.propagation import W3CBaggagePropagator

from .correlation import CorrelationContext
from .metrics import MetricsCollector

logger = logging.getLogger(__name__)


class TracingMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware for distributed tracing and span management"""
    
    def __init__(self, app: ASGIApp, tracer_name: str = "fastapi-middleware"):
        super().__init__(app)
        self.tracer = trace.get_tracer(tracer_name)
        self.propagator = TraceContextTextMapPropagator()
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Extract trace context from headers
        context_carrier = dict(request.headers)
        ctx = self.propagator.extract(context_carrier)
        
        # Start a new span for this request
        with trace.use_context(ctx):
            with self.tracer.start_as_current_span(
                name=f"{request.method} {request.url.path}",
                kind=trace.SpanKind.SERVER,
                attributes={
                    "http.method": request.method,
                    "http.url": str(request.url),
                    "http.scheme": request.url.scheme,
                    "http.host": request.url.hostname,
                    "http.target": request.url.path,
                    "http.user_agent": request.headers.get("user-agent", ""),
                    "http.client_ip": request.client.host if request.client else "",
                }
            ) as span:
                
                # Set span attributes
                span.set_attribute("service.name", "pdt-ingestion-engine")
                
                try:
                    # Process request
                    response = await call_next(request)
                    
                    # Set response attributes
                    span.set_attribute("http.status_code", response.status_code)
                    
                    # Set span status based on HTTP status
                    if response.status_code >= 400:
                        span.set_status(
                            Status(
                                StatusCode.ERROR,
                                f"HTTP {response.status_code}"
                            )
                        )
                    else:
                        span.set_status(Status(StatusCode.OK))
                    
                    # Inject trace context into response headers
                    carrier = {}
                    self.propagator.inject(carrier)
                    for key, value in carrier.items():
                        response.headers[key] = value
                    
                    return response
                    
                except Exception as e:
                    # Record exception
                    span.record_exception(e)
                    span.set_status(
                        Status(StatusCode.ERROR, str(e))
                    )
                    raise


class CorrelationMiddleware(BaseHTTPMiddleware):
    """Middleware for request correlation and context propagation"""
    
    def __init__(self, app: ASGIApp, header_name: str = "X-Correlation-ID"):
        super().__init__(app)
        self.header_name = header_name
        self.baggage_propagator = W3CBaggagePropagator()
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Get or generate correlation ID
        correlation_id = request.headers.get(self.header_name)
        if not correlation_id:
            correlation_id = str(uuid.uuid4())
        
        # Extract baggage from headers
        context_carrier = dict(request.headers)
        ctx = self.baggage_propagator.extract(context_carrier)
        
        # Set correlation ID in baggage
        ctx = baggage.set_baggage("correlation.id", correlation_id, ctx)
        ctx = baggage.set_baggage("request.method", request.method, ctx)
        ctx = baggage.set_baggage("request.path", request.url.path, ctx)
        
        # Create correlation context
        correlation_context = CorrelationContext(
            correlation_id=correlation_id,
            trace_id=trace.get_current_span().get_span_context().trace_id,
            span_id=trace.get_current_span().get_span_context().span_id,
            request_method=request.method,
            request_path=request.url.path,
            user_agent=request.headers.get("user-agent", ""),
            client_ip=request.client.host if request.client else ""
        )
        
        # Store in request state
        request.state.correlation_context = correlation_context
        
        with context.use_context(ctx):
            try:
                response = await call_next(request)
                
                # Add correlation ID to response headers
                response.headers[self.header_name] = correlation_id
                
                # Inject baggage into response headers
                carrier = {}
                self.baggage_propagator.inject(carrier, ctx)
                for key, value in carrier.items():
                    response.headers[key] = value
                
                return response
                
            except Exception as e:
                logger.error(
                    f"Request failed with correlation ID {correlation_id}: {str(e)}"
                )
                raise


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware for collecting request metrics"""
    
    def __init__(self, app: ASGIApp, metrics_collector: Optional[MetricsCollector] = None):
        super().__init__(app)
        self.metrics_collector = metrics_collector or MetricsCollector()
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        # Get correlation context if available
        correlation_context = getattr(request.state, 'correlation_context', None)
        correlation_id = correlation_context.correlation_id if correlation_context else None
        
        try:
            # Process request
            response = await call_next(request)
            
            # Calculate metrics
            duration_ms = (time.time() - start_time) * 1000
            
            # Record metrics
            self.metrics_collector.record_request_duration(
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=duration_ms,
                correlation_id=correlation_id
            )
            
            self.metrics_collector.increment_request_counter(
                method=request.method,
                path=request.url.path,
                status_code=response.status_code
            )
            
            # Record throughput
            self.metrics_collector.record_throughput(
                endpoint=f"{request.method} {request.url.path}"
            )
            
            return response
            
        except Exception as e:
            # Calculate duration for error cases
            duration_ms = (time.time() - start_time) * 1000
            
            # Record error metrics
            self.metrics_collector.increment_error_counter(
                method=request.method,
                path=request.url.path,
                error_type=type(e).__name__,
                correlation_id=correlation_id
            )
            
            self.metrics_collector.record_request_duration(
                method=request.method,
                path=request.url.path,
                status_code=500,
                duration_ms=duration_ms,
                correlation_id=correlation_id
            )
            
            raise


class SLOMiddleware(BaseHTTPMiddleware):
    """Middleware for SLO monitoring and alerting"""
    
    def __init__(
        self, 
        app: ASGIApp, 
        response_time_threshold_ms: float = 1000.0,
        error_rate_threshold: float = 0.05,
        availability_target: float = 0.999
    ):
        super().__init__(app)
        self.response_time_threshold_ms = response_time_threshold_ms
        self.error_rate_threshold = error_rate_threshold
        self.availability_target = availability_target
        self.metrics_collector = MetricsCollector()
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        try:
            response = await call_next(request)
            duration_ms = (time.time() - start_time) * 1000
            
            # Check SLO violations
            self._check_response_time_slo(request, duration_ms)
            self._check_availability_slo(request, response.status_code)
            
            return response
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            
            # Record SLO violation for errors
            self._check_response_time_slo(request, duration_ms)
            self._check_availability_slo(request, 500)
            
            raise
    
    def _check_response_time_slo(self, request: Request, duration_ms: float) -> None:
        """Check response time SLO"""
        if duration_ms > self.response_time_threshold_ms:
            self.metrics_collector.record_slo_violation(
                slo_name="response_time",
                endpoint=f"{request.method} {request.url.path}",
                threshold_value=self.response_time_threshold_ms,
                actual_value=duration_ms,
                severity="warning" if duration_ms < self.response_time_threshold_ms * 2 else "error"
            )
            
            logger.warning(
                f"Response time SLO violation: {duration_ms:.2f}ms > {self.response_time_threshold_ms}ms "
                f"for {request.method} {request.url.path}"
            )
    
    def _check_availability_slo(self, request: Request, status_code: int) -> None:
        """Check availability SLO"""
        if status_code >= 500:
            self.metrics_collector.record_slo_violation(
                slo_name="availability",
                endpoint=f"{request.method} {request.url.path}",
                threshold_value=self.availability_target,
                actual_value=0.0,  # Represents a failure
                severity="error"
            )
            
            logger.error(
                f"Availability SLO violation: HTTP {status_code} "
                f"for {request.method} {request.url.path}"
            )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware for adding security headers and tracing metadata"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        
        # Add tracing metadata
        current_span = trace.get_current_span()
        if current_span and current_span.is_recording():
            span_context = current_span.get_span_context()
            response.headers["X-Trace-ID"] = f"{span_context.trace_id:032x}"
            response.headers["X-Span-ID"] = f"{span_context.span_id:016x}"
        
        return response