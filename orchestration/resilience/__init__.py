"""
Advanced resilience utilities for the orchestrator:
- CircuitBreaker: stateful breaker with rolling-window error rates and half-open probing
- RetryPolicy: rich retry semantics with multiple backoff strategies and async/sync support
- FallbackHandler: structured fallbacks including last-good-value cache and degradations

These tools are self-contained and optional: they don't require OpenTelemetry,
Ray, or external caches. If OpenTelemetry is installed, spans are recorded.
"""
from .circuit_breaker import CircuitBreaker, CircuitState, BreakerOpenError
from .retry_policy import RetryPolicy, RetryError, BackoffStrategy, retry
from .fallback_handler import FallbackHandler, LastGoodCache

__all__ = [
    "CircuitBreaker",
    "CircuitState",
    "BreakerOpenError",
    "RetryPolicy",
    "RetryError",
    "BackoffStrategy",
    "retry",
    "FallbackHandler",
    "LastGoodCache",
]
