"""
OpenTelemetry instrumentation and distributed tracing system.
"""

from .instrumentation import *
from .middleware import *
from .metrics import *
from .correlation import *

__version__ = "1.0.0"

__all__ = [
    # Instrumentation
    "setup_instrumentation",
    "TracingConfig",
    "InstrumentationManager",
    
    # Middleware
    "TracingMiddleware",
    "MetricsMiddleware",
    "CorrelationMiddleware",
    "SLOMiddleware",
    
    # Metrics
    "MetricsCollector",
    "CustomMetrics",
    "SLOMonitor",
    
    # Correlation
    "CorrelationContext",
    "SpanContext",
    "trace_function",
    "trace_async_function",
    "get_correlation_context",
]