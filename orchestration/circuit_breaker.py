"""
Compatibility shim that re-exports the advanced CircuitBreaker from
orchestration.resilience.circuit_breaker.

This file exists to satisfy modules that import `orchestration.circuit_breaker`
(e.g., advanced loader alias map) while keeping the canonical implementation
under `orchestration/resilience/`.
"""
from .resilience.circuit_breaker import CircuitBreaker, CircuitState, BreakerOpenError

__all__ = ["CircuitBreaker", "CircuitState", "BreakerOpenError"]
