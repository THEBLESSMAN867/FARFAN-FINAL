from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Awaitable, Callable, Deque, Dict, Optional, Tuple, Type, TypeVar, Union
from collections import deque

T = TypeVar("T")

try:  # Optional OpenTelemetry
    from opentelemetry import trace  # type: ignore
except Exception:  # pragma: no cover - otel not required
    trace = None  # type: ignore


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class BreakerOpenError(RuntimeError):
    """Raised when the circuit is OPEN and calls are not allowed."""


@dataclass
class CircuitMetrics:
    state: CircuitState = CircuitState.CLOSED
    failures: int = 0
    successes: int = 0
    opened_at: Optional[float] = None
    half_open_probes: int = 0
    consecutive_failures: int = 0


class CircuitBreaker:
    """
    Advanced circuit breaker supporting:
    - Rolling-window error-rate threshold and consecutive-failure threshold
    - OPEN -> HALF_OPEN with exponentially increasing open durations and jitter
    - LIMITED probing in HALF_OPEN state (success_threshold to close)
    - Sync and async call wrappers and decorator interface
    - Optional fallback callable when circuit is OPEN
    - Lightweight metrics and optional OpenTelemetry spans
    """

    def __init__(
        self,
        name: str,
        *,
        # Failure conditions
        error_rate_threshold: float = 0.5,
        window_seconds: float = 30.0,
        consecutive_failure_threshold: int = 5,
        # Half-open
        half_open_max_probes: int = 5,
        half_open_success_threshold: int = 2,
        # Open durations
        open_base_duration: float = 5.0,
        open_max_duration: float = 60.0,
        backoff_multiplier: float = 2.0,
        jitter_ratio: float = 0.2,
        # Filtering
        record_exception_types: Tuple[Type[BaseException], ...] = (Exception,),
        ignore_exception_types: Tuple[Type[BaseException], ...] = tuple(),
        # Fallback
        fallback: Optional[Callable[..., Any]] = None,
        # Metrics hooks
        on_state_change: Optional[Callable[[CircuitState, CircuitState], None]] = None,
        on_event: Optional[Callable[[str, Dict[str, Any]], None]] = None,
        # Time source (testing)
        _time_fn: Callable[[], float] = time.time,
    ) -> None:
        self.name = name
        self.error_rate_threshold = error_rate_threshold
        self.window_seconds = window_seconds
        self.consecutive_failure_threshold = consecutive_failure_threshold
        self.half_open_max_probes = max(1, half_open_max_probes)
        self.half_open_success_threshold = max(1, half_open_success_threshold)
        self.open_base_duration = open_base_duration
        self.open_max_duration = open_max_duration
        self.backoff_multiplier = backoff_multiplier
        self.jitter_ratio = max(0.0, min(1.0, jitter_ratio))
        self.record_exception_types = record_exception_types
        self.ignore_exception_types = ignore_exception_types
        self.fallback = fallback
        self.on_state_change = on_state_change
        self.on_event = on_event
        self._time = _time_fn

        self._state: CircuitState = CircuitState.CLOSED
        self._events: Deque[Tuple[float, bool]] = deque()  # (timestamp, success)
        self._metrics = CircuitMetrics()
        self._open_duration = open_base_duration
        self._half_open_probe_count = 0
        self._half_open_successes = 0
        self._lock = asyncio.Lock()

    # ---------- Public API ----------
    @property
    def state(self) -> CircuitState:
        return self._state

    @property
    def metrics(self) -> CircuitMetrics:
        return self._metrics

    def allow_call(self) -> bool:
        now = self._time()
        self._prune(now)
        if self._state == CircuitState.OPEN:
            if self._can_transition_to_half_open(now):
                self._set_state(CircuitState.HALF_OPEN)
                self._half_open_probe_count = 0
                self._half_open_successes = 0
                return True
            return False
        return True

    def __call__(self, fn: Callable[..., T]) -> Callable[..., T]:
        # Decorator for sync functions
        if asyncio.iscoroutinefunction(fn):  # type: ignore
            async def async_wrapped(*args, **kwargs):
                return await self.call_async(fn, *args, **kwargs)
            return async_wrapped  # type: ignore
        else:
            def wrapped(*args, **kwargs):
                return self.call(fn, *args, **kwargs)
            return wrapped  # type: ignore

    def call(self, fn: Callable[..., T], *args, **kwargs) -> T:
        """Synchronous guarded call."""
        now = self._time()
        self._prune(now)
        if self._state == CircuitState.OPEN and not self._can_transition_to_half_open(now):
            if self.fallback:
                return self.fallback(*args, **kwargs)  # type: ignore
            raise BreakerOpenError(f"Circuit {self.name} is OPEN")

        if self._state == CircuitState.OPEN and self._can_transition_to_half_open(now):
            self._set_state(CircuitState.HALF_OPEN)
            self._half_open_probe_count = 0
            self._half_open_successes = 0

        with self._span("cb.call"):
            try:
                result = fn(*args, **kwargs)
                self._on_success()
                return result
            except self.ignore_exception_types:
                # Ignored exceptions do not count as failure
                self._emit("ignored_exception", {"name": self.name})
                raise
            except self.record_exception_types as e:
                self._on_failure(e)
                raise

    async def call_async(self, fn: Callable[..., Awaitable[T]], *args, **kwargs) -> T:
        """Asynchronous guarded call."""
        now = self._time()
        self._prune(now)
        if self._state == CircuitState.OPEN and not self._can_transition_to_half_open(now):
            if self.fallback:
                if asyncio.iscoroutinefunction(self.fallback):  # type: ignore
                    return await self.fallback(*args, **kwargs)  # type: ignore
                return self.fallback(*args, **kwargs)  # type: ignore
            raise BreakerOpenError(f"Circuit {self.name} is OPEN")

        if self._state == CircuitState.OPEN and self._can_transition_to_half_open(now):
            self._set_state(CircuitState.HALF_OPEN)
            self._half_open_probe_count = 0
            self._half_open_successes = 0

        async with self._async_span("cb.call_async"):
            try:
                result = await fn(*args, **kwargs)
                self._on_success()
                return result
            except self.ignore_exception_types:
                self._emit("ignored_exception", {"name": self.name})
                raise
            except self.record_exception_types as e:
                self._on_failure(e)
                raise

    # ---------- Internals ----------
    def _prune(self, now: float) -> None:
        cutoff = now - self.window_seconds
        while self._events and self._events[0][0] < cutoff:
            self._events.popleft()

    def _record(self, success: bool) -> None:
        self._events.append((self._time(), success))
        if success:
            self._metrics.successes += 1
        else:
            self._metrics.failures += 1

    def _error_rate(self) -> float:
        if not self._events:
            return 0.0
        total = len(self._events)
        failures = sum(1 for _, s in self._events if not s)
        return failures / max(1, total)

    def _on_success(self) -> None:
        self._record(True)
        self._metrics.consecutive_failures = 0
        if self._state == CircuitState.HALF_OPEN:
            self._half_open_probe_count += 1
            self._half_open_successes += 1
            if self._half_open_successes >= self.half_open_success_threshold:
                self._reset()
            elif self._half_open_probe_count >= self.half_open_max_probes:
                # Not enough successes among probes -> re-open
                if self._half_open_successes < self.half_open_success_threshold:
                    self._trip()
        # When closed, keep closed unless error rate dictates otherwise (handled on failure)

    def _on_failure(self, exc: BaseException) -> None:
        self._record(False)
        self._metrics.consecutive_failures += 1
        if self._state == CircuitState.HALF_OPEN:
            # Any failure in half-open trips immediately
            self._trip()
            return
        # In closed state: check thresholds
        if self._metrics.consecutive_failures >= self.consecutive_failure_threshold:
            self._trip()
            return
        if self._error_rate() >= self.error_rate_threshold:
            self._trip()

    def _trip(self) -> None:
        prev = self._state
        self._set_state(CircuitState.OPEN)
        self._metrics.opened_at = self._time()
        # Exponential backoff for next half-open opportunity
        self._open_duration = min(self.open_max_duration, self._open_duration * self.backoff_multiplier)
        self._emit("trip", {"name": self.name, "open_duration": self._open_duration})
        if prev != CircuitState.OPEN:
            self._emit("state_change", {"from": prev.value, "to": CircuitState.OPEN.value})

    def _reset(self) -> None:
        prev = self._state
        self._set_state(CircuitState.CLOSED)
        self._metrics.consecutive_failures = 0
        self._half_open_probe_count = 0
        self._half_open_successes = 0
        self._open_duration = self.open_base_duration
        self._emit("reset", {"name": self.name})
        if prev != CircuitState.CLOSED:
            self._emit("state_change", {"from": prev.value, "to": CircuitState.CLOSED.value})

    def _can_transition_to_half_open(self, now: float) -> bool:
        if self._metrics.opened_at is None:
            return False
        base = self._metrics.opened_at + self._open_duration
        # Jitter window
        jitter = self._open_duration * self.jitter_ratio
        return now >= (base - jitter)

    def _set_state(self, new_state: CircuitState) -> None:
        old = self._state
        self._state = new_state
        self._metrics.state = new_state
        if self.on_state_change and old != new_state:
            try:
                self.on_state_change(old, new_state)
            except Exception:
                pass

    def _emit(self, event: str, payload: Dict[str, Any]) -> None:
        if self.on_event:
            try:
                self.on_event(event, payload)
            except Exception:
                pass

    # ---------- Tracing helpers ----------
    def _span(self, name: str):
        class _Span:
            def __enter__(self_inner):
                if trace:
                    tracer = trace.get_tracer("orchestration.resilience")
                    self_inner.span = tracer.start_as_current_span(f"{self.name}.{name}")
                    self_inner.token = self_inner.span.__enter__()
                return self_inner

            def __exit__(self_inner, exc_type, exc, tb):
                if trace:
                    if exc:
                        try:
                            self_inner.span.record_exception(exc)  # type: ignore
                        except Exception:
                            pass
                    try:
                        self_inner.span.__exit__(exc_type, exc, tb)  # type: ignore
                    except Exception:
                        pass
        return _Span()

    def _async_span(self, name: str):
        class _ASpan:
            async def __aenter__(self_inner):
                if trace:
                    tracer = trace.get_tracer("orchestration.resilience")
                    self_inner.span = tracer.start_as_current_span(f"{self.name}.{name}")
                    self_inner.token = self_inner.span.__enter__()  # start sync context
                return self_inner

            async def __aexit__(self_inner, exc_type, exc, tb):
                if trace:
                    try:
                        if exc:
                            self_inner.span.record_exception(exc)  # type: ignore
                        self_inner.span.__exit__(exc_type, exc, tb)  # type: ignore
                    except Exception:
                        pass
        return _ASpan()
