from __future__ import annotations

import asyncio
import math
import random
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Awaitable, Callable, Iterable, Optional, Tuple, Type, TypeVar, Union

from .circuit_breaker import CircuitBreaker, BreakerOpenError

T = TypeVar("T")

try:  # Optional OpenTelemetry
    from opentelemetry import trace  # type: ignore
except Exception:  # pragma: no cover
    trace = None  # type: ignore


class RetryError(RuntimeError):
    """Raised when retry attempts are exhausted or budget exceeded."""


class BackoffStrategy(str, Enum):
    CONSTANT = "constant"
    EXPONENTIAL = "exponential"
    DECORRELATED_JITTER = "decorrelated_jitter"  # See AWS architecture blog


@dataclass
class RetryHooks:
    before_attempt: Optional[Callable[[int], None]] = None
    after_attempt: Optional[Callable[[int, Optional[BaseException]], None]] = None
    on_give_up: Optional[Callable[[int, Optional[BaseException]], None]] = None


class RetryPolicy:
    """
    Advanced retry policy with:
    - Sync and async execution helpers and decorator
    - Exception filtering and result-based retry predicate
    - Multiple backoff strategies (constant/exponential/decorrelated jitter)
    - Per-attempt timeout and total elapsed budget
    - Optional cancellation via asyncio.Event
    - Optional integration with CircuitBreaker
    - Hooks and optional OpenTelemetry spans
    """

    def __init__(
        self,
        *,
        max_attempts: int = 3,
        exceptions: Tuple[Type[BaseException], ...] = (Exception,),
        ignore_exceptions: Tuple[Type[BaseException], ...] = tuple(),
        retry_on_result: Optional[Callable[[Any], bool]] = None,
        backoff: BackoffStrategy = BackoffStrategy.EXPONENTIAL,
        initial_delay: float = 0.1,
        max_delay: float = 5.0,
        multiplier: float = 2.0,
        jitter_ratio: float = 0.2,
        timeout_per_attempt: Optional[float] = None,
        max_elapsed: Optional[float] = None,
        circuit_breaker: Optional[CircuitBreaker] = None,
        hooks: Optional[RetryHooks] = None,
        _time_fn: Callable[[], float] = time.time,
        _sleep_fn: Optional[Callable[[float], None]] = None,
    ) -> None:
        self.max_attempts = max(1, max_attempts)
        self.exceptions = exceptions
        self.ignore_exceptions = ignore_exceptions
        self.retry_on_result = retry_on_result
        self.backoff = backoff
        self.initial_delay = max(0.0, initial_delay)
        self.max_delay = max(0.0, max_delay)
        self.multiplier = max(1.0, multiplier)
        self.jitter_ratio = max(0.0, min(1.0, jitter_ratio))
        self.timeout_per_attempt = timeout_per_attempt
        self.max_elapsed = max_elapsed
        self.circuit_breaker = circuit_breaker
        self.hooks = hooks or RetryHooks()
        self._time = _time_fn
        self._sleep_fn = _sleep_fn

    # ---------- Decorator ----------
    def __call__(self, fn: Callable[..., T]) -> Callable[..., T]:
        if asyncio.iscoroutinefunction(fn):  # type: ignore
            async def async_wrapped(*args, **kwargs):
                return await self.call_async(fn, *args, **kwargs)
            return async_wrapped  # type: ignore
        else:
            def wrapped(*args, **kwargs):
                return self.call(fn, *args, **kwargs)
            return wrapped  # type: ignore

    # ---------- Public API ----------
    def call(self, fn: Callable[..., T], *args, cancel_event: Optional[asyncio.Event] = None, **kwargs) -> T:
        start = self._time()
        attempt = 0
        delay = self.initial_delay
        last_exc: Optional[BaseException] = None

        while True:
            attempt += 1
            if self.max_elapsed is not None and (self._time() - start) > self.max_elapsed:
                if self.hooks.on_give_up:
                    try:
                        self.hooks.on_give_up(attempt - 1, last_exc)
                    except Exception:
                        pass
                raise RetryError("Retry budget exceeded") from last_exc

            if cancel_event and cancel_event.is_set():
                raise RetryError("Retry cancelled") from last_exc

            self._invoke_hook(self.hooks.before_attempt, attempt)

            try:
                # Circuit breaker guard (sync)
                if self.circuit_breaker is not None:
                    if self.timeout_per_attempt is not None:
                        # For sync functions, per-attempt timeout not enforceable without threads; skip here.
                        result = self.circuit_breaker.call(fn, *args, **kwargs)
                    else:
                        result = self.circuit_breaker.call(fn, *args, **kwargs)
                else:
                    result = fn(*args, **kwargs)

                if self.retry_on_result and self.retry_on_result(result):
                    raise RetryError("Retry on result predicate evaluated to True")

                self._invoke_hook(self.hooks.after_attempt, attempt, None)
                return result

            except self.ignore_exceptions:
                # Bubble up immediately
                self._invoke_hook(self.hooks.after_attempt, attempt, None)
                raise
            except self.exceptions as e:
                last_exc = e
                self._invoke_hook(self.hooks.after_attempt, attempt, e)
                if attempt >= self.max_attempts:
                    if self.hooks.on_give_up:
                        try:
                            self.hooks.on_give_up(attempt, e)
                        except Exception:
                            pass
                    raise RetryError("Max attempts reached") from e
                self._sleep(self._compute_delay(delay))
                delay = self._next_delay(delay)

    async def call_async(self, fn: Callable[..., Awaitable[T]], *args, cancel_event: Optional[asyncio.Event] = None, **kwargs) -> T:
        start = self._time()
        attempt = 0
        delay = self.initial_delay
        last_exc: Optional[BaseException] = None

        while True:
            attempt += 1
            if self.max_elapsed is not None and (self._time() - start) > self.max_elapsed:
                if self.hooks.on_give_up:
                    try:
                        self.hooks.on_give_up(attempt - 1, last_exc)
                    except Exception:
                        pass
                raise RetryError("Retry budget exceeded") from last_exc

            if cancel_event and cancel_event.is_set():
                raise RetryError("Retry cancelled") from last_exc

            self._invoke_hook(self.hooks.before_attempt, attempt)
            try:
                # Guard with circuit breaker if provided
                if self.circuit_breaker is not None:
                    # Check allowance: if open without half-open, this will raise or fallback inside breaker
                    result = await self.circuit_breaker.call_async(fn, *args, **kwargs)
                else:
                    if self.timeout_per_attempt is not None:
                        result = await asyncio.wait_for(fn(*args, **kwargs), timeout=self.timeout_per_attempt)
                    else:
                        result = await fn(*args, **kwargs)

                if self.retry_on_result and self.retry_on_result(result):
                    raise RetryError("Retry on result predicate evaluated to True")

                self._invoke_hook(self.hooks.after_attempt, attempt, None)
                return result

            except self.ignore_exceptions:
                self._invoke_hook(self.hooks.after_attempt, attempt, None)
                raise
            except (asyncio.TimeoutError, BreakerOpenError) as e:
                last_exc = e
            except self.exceptions as e:
                last_exc = e
            except Exception as e:
                # Treat unknown exceptions as retryable unless explicitly ignored
                last_exc = e

            if attempt >= self.max_attempts:
                if self.hooks.on_give_up:
                    try:
                        self.hooks.on_give_up(attempt, last_exc)
                    except Exception:
                        pass
                raise RetryError("Max attempts reached") from last_exc

            await self._sleep_async(self._compute_delay(delay))
            delay = self._next_delay(delay)

    # ---------- Helpers ----------
    def _compute_delay(self, delay: float) -> float:
        if self.backoff == BackoffStrategy.CONSTANT:
            base = self.initial_delay
        elif self.backoff == BackoffStrategy.EXPONENTIAL:
            base = delay
        else:  # DECORRELATED_JITTER
            base = min(self.max_delay, random.uniform(self.initial_delay, delay * self.multiplier))
        jitter = base * self.jitter_ratio
        return min(self.max_delay, max(0.0, base + random.uniform(-jitter, jitter)))

    def _next_delay(self, current: float) -> float:
        if self.backoff == BackoffStrategy.CONSTANT:
            return self.initial_delay
        elif self.backoff == BackoffStrategy.EXPONENTIAL:
            return min(self.max_delay, max(self.initial_delay, current * self.multiplier))
        else:  # DECORRELATED_JITTER keeps current for next iteration baseline
            return min(self.max_delay, max(self.initial_delay, current * self.multiplier))

    def _sleep(self, seconds: float) -> None:
        if seconds <= 0:
            return
        if self._sleep_fn is not None:
            try:
                self._sleep_fn(seconds)
                return
            except Exception:
                pass
        time.sleep(seconds)

    async def _sleep_async(self, seconds: float) -> None:
        if seconds <= 0:
            return
        await asyncio.sleep(seconds)

    def _invoke_hook(self, hook: Optional[Callable], *args) -> None:
        if not hook:
            return
        try:
            hook(*args)
        except Exception:
            pass


# Convenience decorator factory
def retry(**kwargs) -> RetryPolicy:
    return RetryPolicy(**kwargs)
