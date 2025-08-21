"""
Request correlation and distributed tracing context management.
"""

import asyncio
import functools
import logging
import uuid
from contextlib import contextmanager
from typing import Optional, Dict, Any, Callable, TypeVar, Union
from dataclasses import dataclass

from opentelemetry import trace, baggage, context
from opentelemetry.trace import Span, Status, StatusCode

logger = logging.getLogger(__name__)

# Type variable for decorated functions
F = TypeVar('F', bound=Callable[..., Any])


@dataclass
class CorrelationContext:
    """Context information for request correlation"""
    correlation_id: str
    trace_id: int
    span_id: int
    request_method: Optional[str] = None
    request_path: Optional[str] = None
    user_agent: Optional[str] = None
    client_ip: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    
    @property
    def trace_id_hex(self) -> str:
        """Get trace ID as hex string"""
        return f"{self.trace_id:032x}"
    
    @property
    def span_id_hex(self) -> str:
        """Get span ID as hex string"""
        return f"{self.span_id:016x}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging/serialization"""
        return {
            "correlation_id": self.correlation_id,
            "trace_id": self.trace_id_hex,
            "span_id": self.span_id_hex,
            "request_method": self.request_method,
            "request_path": self.request_path,
            "user_agent": self.user_agent,
            "client_ip": self.client_ip,
            "user_id": self.user_id,
            "session_id": self.session_id
        }


class SpanContext:
    """Enhanced span context with correlation"""
    
    def __init__(self, correlation_context: Optional[CorrelationContext] = None):
        self.correlation_context = correlation_context or self._generate_correlation_context()
    
    def _generate_correlation_context(self) -> CorrelationContext:
        """Generate correlation context from current span"""
        current_span = trace.get_current_span()
        if current_span and current_span.is_recording():
            span_context = current_span.get_span_context()
            correlation_id = baggage.get_baggage("correlation.id") or str(uuid.uuid4())
            
            return CorrelationContext(
                correlation_id=correlation_id,
                trace_id=span_context.trace_id,
                span_id=span_context.span_id,
                request_method=baggage.get_baggage("request.method"),
                request_path=baggage.get_baggage("request.path")
            )
        else:
            # No active span, create minimal context
            return CorrelationContext(
                correlation_id=str(uuid.uuid4()),
                trace_id=0,
                span_id=0
            )
    
    @contextmanager
    def use_context(self):
        """Use this span context in the current execution"""
        # Set baggage with correlation information
        ctx = context.get_current()
        ctx = baggage.set_baggage("correlation.id", self.correlation_context.correlation_id, ctx)
        
        if self.correlation_context.request_method:
            ctx = baggage.set_baggage("request.method", self.correlation_context.request_method, ctx)
        
        if self.correlation_context.request_path:
            ctx = baggage.set_baggage("request.path", self.correlation_context.request_path, ctx)
        
        if self.correlation_context.user_id:
            ctx = baggage.set_baggage("user.id", self.correlation_context.user_id, ctx)
        
        with context.use_context(ctx):
            yield self.correlation_context


def get_correlation_context() -> Optional[CorrelationContext]:
    """Get current correlation context from baggage"""
    correlation_id = baggage.get_baggage("correlation.id")
    if not correlation_id:
        return None
    
    current_span = trace.get_current_span()
    if current_span and current_span.is_recording():
        span_context = current_span.get_span_context()
        trace_id = span_context.trace_id
        span_id = span_context.span_id
    else:
        trace_id = 0
        span_id = 0
    
    return CorrelationContext(
        correlation_id=correlation_id,
        trace_id=trace_id,
        span_id=span_id,
        request_method=baggage.get_baggage("request.method"),
        request_path=baggage.get_baggage("request.path"),
        user_id=baggage.get_baggage("user.id")
    )


def trace_function(
    name: Optional[str] = None,
    attributes: Optional[Dict[str, Any]] = None,
    record_exception: bool = True
) -> Callable[[F], F]:
    """Decorator to add tracing to synchronous functions"""
    
    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            tracer = trace.get_tracer(__name__)
            span_name = name or f"{func.__module__}.{func.__qualname__}"
            
            with tracer.start_as_current_span(span_name) as span:
                # Add function attributes
                span.set_attribute("function.name", func.__name__)
                span.set_attribute("function.module", func.__module__)
                
                # Add custom attributes
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, str(value))
                
                # Add correlation context
                correlation_context = get_correlation_context()
                if correlation_context:
                    span.set_attribute("correlation.id", correlation_context.correlation_id)
                    if correlation_context.user_id:
                        span.set_attribute("user.id", correlation_context.user_id)
                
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


def trace_async_function(
    name: Optional[str] = None,
    attributes: Optional[Dict[str, Any]] = None,
    record_exception: bool = True
) -> Callable[[F], F]:
    """Decorator to add tracing to async functions"""
    
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            tracer = trace.get_tracer(__name__)
            span_name = name or f"{func.__module__}.{func.__qualname__}"
            
            with tracer.start_as_current_span(span_name) as span:
                # Add function attributes
                span.set_attribute("function.name", func.__name__)
                span.set_attribute("function.module", func.__module__)
                span.set_attribute("function.async", True)
                
                # Add custom attributes
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, str(value))
                
                # Add correlation context
                correlation_context = get_correlation_context()
                if correlation_context:
                    span.set_attribute("correlation.id", correlation_context.correlation_id)
                    if correlation_context.user_id:
                        span.set_attribute("user.id", correlation_context.user_id)
                
                try:
                    result = await func(*args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result
                    
                except Exception as e:
                    if record_exception:
                        span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise
        
        return wrapper
    return decorator


class TracedRayActor:
    """Base class for Ray actors with distributed tracing support"""
    
    def __init__(self):
        self.tracer = trace.get_tracer(self.__class__.__name__)
        self._correlation_context = None
    
    def set_correlation_context(self, correlation_context: CorrelationContext):
        """Set correlation context for this actor"""
        self._correlation_context = correlation_context
    
    def _start_traced_span(self, operation_name: str, **attributes) -> Span:
        """Start a traced span with correlation context"""
        span = self.tracer.start_span(operation_name)
        
        # Add correlation attributes
        if self._correlation_context:
            span.set_attribute("correlation.id", self._correlation_context.correlation_id)
            span.set_attribute("parent.trace_id", self._correlation_context.trace_id_hex)
            span.set_attribute("parent.span_id", self._correlation_context.span_id_hex)
        
        # Add custom attributes
        for key, value in attributes.items():
            span.set_attribute(key, str(value))
        
        return span


def create_child_span(
    operation_name: str,
    parent_context: Optional[CorrelationContext] = None,
    **attributes
) -> Span:
    """Create a child span with correlation context"""
    tracer = trace.get_tracer(__name__)
    
    # Use provided context or get current one
    context_to_use = parent_context or get_correlation_context()
    
    span = tracer.start_span(operation_name)
    
    if context_to_use:
        span.set_attribute("correlation.id", context_to_use.correlation_id)
        span.set_attribute("parent.trace_id", context_to_use.trace_id_hex)
        span.set_attribute("parent.span_id", context_to_use.span_id_hex)
    
    # Add custom attributes
    for key, value in attributes.items():
        span.set_attribute(key, str(value))
    
    return span


class DistributedTraceLogger:
    """Logger that includes distributed tracing context"""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self._original_log = self.logger._log
        self.logger._log = self._log_with_context
    
    def _log_with_context(self, level, msg, args, **kwargs):
        """Log with tracing context"""
        correlation_context = get_correlation_context()
        
        if correlation_context:
            extra = kwargs.get('extra', {})
            extra.update({
                'correlation_id': correlation_context.correlation_id,
                'trace_id': correlation_context.trace_id_hex,
                'span_id': correlation_context.span_id_hex
            })
            kwargs['extra'] = extra
        
        return self._original_log(level, msg, args, **kwargs)
    
    def debug(self, msg, *args, **kwargs):
        return self.logger.debug(msg, *args, **kwargs)
    
    def info(self, msg, *args, **kwargs):
        return self.logger.info(msg, *args, **kwargs)
    
    def warning(self, msg, *args, **kwargs):
        return self.logger.warning(msg, *args, **kwargs)
    
    def error(self, msg, *args, **kwargs):
        return self.logger.error(msg, *args, **kwargs)
    
    def critical(self, msg, *args, **kwargs):
        return self.logger.critical(msg, *args, **kwargs)


def get_traced_logger(name: str) -> DistributedTraceLogger:
    """Get a logger with distributed tracing context"""
    return DistributedTraceLogger(name)


# Ray task decorators with tracing
def traced_ray_task(
    name: Optional[str] = None,
    num_cpus: Union[int, float] = 1,
    **ray_options
):
    """Decorator for Ray tasks with distributed tracing"""
    try:
        import ray
        
        def decorator(func):
            @ray.remote(num_cpus=num_cpus, **ray_options)
            @functools.wraps(func)
            def traced_task(correlation_context_dict: Optional[Dict] = None, *args, **kwargs):
                # Reconstruct correlation context
                if correlation_context_dict:
                    correlation_context = CorrelationContext(**correlation_context_dict)
                    with SpanContext(correlation_context).use_context():
                        return _execute_with_tracing(func, name, *args, **kwargs)
                else:
                    return _execute_with_tracing(func, name, *args, **kwargs)
            
            return traced_task
        return decorator
        
    except ImportError:
        logger.warning("Ray not available, returning untraced function")
        return lambda func: func


def _execute_with_tracing(func, span_name, *args, **kwargs):
    """Execute function with tracing"""
    tracer = trace.get_tracer(__name__)
    name = span_name or f"{func.__module__}.{func.__qualname__}"
    
    with tracer.start_as_current_span(name) as span:
        span.set_attribute("function.name", func.__name__)
        span.set_attribute("function.module", func.__module__)
        span.set_attribute("execution.type", "ray_task")
        
        try:
            result = func(*args, **kwargs)
            span.set_status(Status(StatusCode.OK))
            return result
        except Exception as e:
            span.record_exception(e)
            span.set_status(Status(StatusCode.ERROR, str(e)))
            raise