from __future__ import annotations

import asyncio
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, Generic, Optional, Tuple, TypeVar

T = TypeVar("T")

try:  # Optional OpenTelemetry
    from opentelemetry import trace  # type: ignore
except Exception:  # pragma: no cover
    trace = None  # type: ignore


class LastGoodCache(Generic[T]):
    """
    In-memory last-good-value cache with LRU eviction and optional TTL.
    Designed to provide graceful degradation in fallback flows.
    """

    def __init__(self, max_items: int = 1024, ttl_seconds: Optional[float] = None) -> None:
        self.max_items = max(1, max_items)
        self.ttl_seconds = ttl_seconds
        self._store: "OrderedDict[str, Tuple[float, T]]" = OrderedDict()

    def put(self, key: str, value: T) -> None:
        now = time.time()
        self._store[key] = (now, value)
        self._store.move_to_end(key)
        if len(self._store) > self.max_items:
            self._store.popitem(last=False)

    def get(self, key: str) -> Optional[T]:
        item = self._store.get(key)
        if not item:
            return None
        ts, value = item
        if self.ttl_seconds is not None and (time.time() - ts) > self.ttl_seconds:
            try:
                del self._store[key]
            except Exception:
                pass
            return None
        self._store.move_to_end(key)
        return value


@dataclass
class FallbackContext:
    reason: str
    details: Optional[Dict[str, Any]] = None


class FallbackHandler(Generic[T]):
    """
    Flexible fallback strategies:
    - static(value): returns a static value
    - function(callable): computes a degraded value
    - alternate(callable): calls an alternate service
    - last_good(cache, key_fn): serves last good value from cache

    Works for sync and async callables.
    """

    def __init__(self, tracer_name: str = "orchestration.resilience") -> None:
        self.tracer_name = tracer_name

    def _span(self, name: str):
        class _Span:
            def __enter__(self_inner):
                if trace:
                    tracer = trace.get_tracer(self.tracer_name)
                    self_inner.span = tracer.start_as_current_span(name)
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

    # ---------- Strategies ----------
    def static(self, value: T) -> Callable[[FallbackContext], T]:
        def _fn(ctx: FallbackContext) -> T:
            return value
        return _fn

    def function(self, fn: Callable[[FallbackContext], T]) -> Callable[[FallbackContext], T]:
        return fn

    def function_async(self, fn: Callable[[FallbackContext], Awaitable[T]]) -> Callable[[FallbackContext], Awaitable[T]]:
        return fn

    def alternate(self, alt: Callable[..., T]) -> Callable[[FallbackContext, Tuple, Dict], T]:
        def _fn(ctx: FallbackContext, args: Tuple, kwargs: Dict) -> T:
            return alt(*args, **kwargs)
        return _fn

    def alternate_async(self, alt: Callable[..., Awaitable[T]]) -> Callable[[FallbackContext, Tuple, Dict], Awaitable[T]]:
        async def _fn(ctx: FallbackContext, args: Tuple, kwargs: Dict) -> T:
            return await alt(*args, **kwargs)
        return _fn

    def last_good(self, cache: LastGoodCache[T], key_fn: Callable[[Tuple, Dict], str], default: Optional[T] = None) -> Callable[[FallbackContext, Tuple, Dict], T]:
        def _fn(ctx: FallbackContext, args: Tuple, kwargs: Dict) -> T:
            key = key_fn(args, kwargs)
            val = cache.get(key)
            if val is not None:
                return val
            if default is not None:
                return default
            raise RuntimeError("No last-good value available for key: " + key)
        return _fn

    # ---------- Orchestrators ----------
    def run_sync(self, strategy: Callable[..., T], ctx: FallbackContext, *args, **kwargs) -> T:
        with self._span("fallback.sync"):
            return strategy(ctx, *args, **kwargs) if callable(strategy) else strategy  # type: ignore

    async def run_async(self, strategy: Callable[..., Awaitable[T]], ctx: FallbackContext, *args, **kwargs) -> T:
        with self._span("fallback.async"):
            return await strategy(ctx, *args, **kwargs)

    # ---------- Utilities ----------
    @staticmethod
    def persist_last_good(cache: LastGoodCache[T], key: str, value: T) -> None:
        try:
            cache.put(key, value)
        except Exception:
            pass
