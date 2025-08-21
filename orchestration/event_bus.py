"""
Event Bus for the orchestration system with async support and persistence
"""

import asyncio
import logging
import json
import time
from typing import Dict, List, Optional, Callable, Any
from collections import defaultdict
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import threading

from .models import Event, EventType

logger = logging.getLogger(__name__)


class EventHandler:
    """Event handler wrapper with metadata"""
    
    def __init__(self, handler: Callable, priority: int = 0, max_retries: int = 3):
        self.handler = handler
        self.priority = priority
        self.max_retries = max_retries
        self.created_at = datetime.now(timezone.utc)
        
    def __lt__(self, other):
        return self.priority > other.priority  # Higher priority first


class EventBus:
    """
    Event bus with async support, persistence, and retry mechanisms
    """
    
    def __init__(self, max_workers: int = 10, event_retention_hours: int = 24):
        self._handlers: Dict[EventType, List[EventHandler]] = defaultdict(list)
        self._event_queue = asyncio.Queue()
        self._running = False
        self._workers: List[asyncio.Task] = []
        self._max_workers = max_workers
        self._event_retention_hours = event_retention_hours
        self._event_store: Dict[str, Event] = {}
        self._failed_events: Dict[str, Event] = {}
        self._stats = {
            'events_published': 0,
            'events_processed': 0,
            'events_failed': 0,
            'handler_executions': 0,
            'handler_failures': 0
        }
        self._lock = threading.Lock()
        self._thread_pool = ThreadPoolExecutor(max_workers=max_workers)
    
    def subscribe(self, event_type: EventType, handler: Callable, 
                  priority: int = 0, max_retries: int = 3):
        """
        Subscribe to events of a specific type
        
        Args:
            event_type: Type of event to subscribe to
            handler: Async or sync handler function
            priority: Handler priority (higher = executed first)
            max_retries: Max retry attempts for failed handlers
        """
        event_handler = EventHandler(handler, priority, max_retries)
        self._handlers[event_type].append(event_handler)
        self._handlers[event_type].sort()  # Sort by priority
        
        logger.info(f"Subscribed handler {handler.__name__} to {event_type.value}")
    
    def unsubscribe(self, event_type: EventType, handler: Callable):
        """Unsubscribe handler from event type"""
        handlers = self._handlers.get(event_type, [])
        self._handlers[event_type] = [h for h in handlers if h.handler != handler]
        
        logger.info(f"Unsubscribed handler {handler.__name__} from {event_type.value}")
    
    async def publish(self, event: Event):
        """
        Publish an event to the bus
        
        Args:
            event: Event to publish
        """
        # Store event for persistence
        self._event_store[event.id] = event
        
        # Add to processing queue
        await self._event_queue.put(event)
        
        with self._lock:
            self._stats['events_published'] += 1
        
        logger.debug(f"Published event {event.id} of type {event.type.value}")
    
    async def start(self):
        """Start the event bus processing"""
        if self._running:
            return
        
        self._running = True
        
        # Create worker tasks
        for i in range(self._max_workers):
            task = asyncio.create_task(self._event_worker(f"worker-{i}"))
            self._workers.append(task)
        
        # Start cleanup task
        cleanup_task = asyncio.create_task(self._cleanup_worker())
        self._workers.append(cleanup_task)
        
        logger.info(f"Event bus started with {self._max_workers} workers")
    
    async def stop(self):
        """Stop the event bus processing"""
        self._running = False
        
        # Cancel all workers
        for worker in self._workers:
            worker.cancel()
        
        # Wait for workers to finish
        await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers.clear()
        
        # Shutdown thread pool
        self._thread_pool.shutdown(wait=True)
        
        logger.info("Event bus stopped")
    
    async def _event_worker(self, worker_id: str):
        """Worker coroutine to process events"""
        logger.info(f"Event worker {worker_id} started")
        
        while self._running:
            try:
                # Wait for events with timeout
                event = await asyncio.wait_for(self._event_queue.get(), timeout=1.0)
                
                await self._process_event(event, worker_id)
                
                with self._lock:
                    self._stats['events_processed'] += 1
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
        
        logger.info(f"Event worker {worker_id} stopped")
    
    async def _process_event(self, event: Event, worker_id: str):
        """Process a single event with all its handlers"""
        event_handlers = self._handlers.get(event.type, [])
        
        if not event_handlers:
            logger.debug(f"No handlers for event type {event.type.value}")
            return
        
        logger.debug(f"Processing event {event.id} with {len(event_handlers)} handlers")
        
        # Execute handlers in priority order
        for event_handler in event_handlers:
            await self._execute_handler(event, event_handler, worker_id)
    
    async def _execute_handler(self, event: Event, event_handler: EventHandler, worker_id: str):
        """Execute a single event handler with retry logic"""
        handler = event_handler.handler
        max_retries = event_handler.max_retries
        
        for attempt in range(max_retries + 1):
            try:
                with self._lock:
                    self._stats['handler_executions'] += 1
                
                # Execute handler (async or sync)
                if asyncio.iscoroutinefunction(handler):
                    await handler(event)
                else:
                    # Run sync handler in thread pool
                    await asyncio.get_event_loop().run_in_executor(
                        self._thread_pool, handler, event
                    )
                
                logger.debug(f"Handler {handler.__name__} processed event {event.id}")
                return
                
            except Exception as e:
                logger.error(
                    f"Handler {handler.__name__} failed (attempt {attempt + 1}/{max_retries + 1}): {e}"
                )
                
                if attempt == max_retries:
                    # Final failure
                    with self._lock:
                        self._stats['handler_failures'] += 1
                    
                    # Store failed event
                    self._failed_events[f"{event.id}_{handler.__name__}"] = event
                    
                    # Publish failure event
                    failure_event = Event(
                        type=EventType.SYSTEM_ERROR,
                        source=f"event_bus.{worker_id}",
                        data={
                            'original_event_id': event.id,
                            'failed_handler': handler.__name__,
                            'error': str(e),
                            'attempts': attempt + 1
                        },
                        correlation_id=event.correlation_id
                    )
                    
                    await self.publish(failure_event)
                else:
                    # Retry with exponential backoff
                    await asyncio.sleep(2 ** attempt)
    
    async def _cleanup_worker(self):
        """Background task to clean up old events"""
        logger.info("Event cleanup worker started")
        
        while self._running:
            try:
                await asyncio.sleep(3600)  # Run every hour
                await self._cleanup_old_events()
            except Exception as e:
                logger.error(f"Event cleanup error: {e}")
        
        logger.info("Event cleanup worker stopped")
    
    async def _cleanup_old_events(self):
        """Remove old events from storage"""
        cutoff_time = datetime.now(timezone.utc).timestamp() - (self._event_retention_hours * 3600)
        
        # Cleanup event store
        old_event_ids = [
            event_id for event_id, event in self._event_store.items()
            if event.timestamp.timestamp() < cutoff_time
        ]
        
        for event_id in old_event_ids:
            del self._event_store[event_id]
        
        # Cleanup failed events
        old_failed_ids = [
            event_id for event_id, event in self._failed_events.items()
            if event.timestamp.timestamp() < cutoff_time
        ]
        
        for event_id in old_failed_ids:
            del self._failed_events[event_id]
        
        if old_event_ids or old_failed_ids:
            logger.info(f"Cleaned up {len(old_event_ids)} events and {len(old_failed_ids)} failed events")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get event bus statistics"""
        with self._lock:
            return {
                **self._stats.copy(),
                'queue_size': self._event_queue.qsize(),
                'stored_events': len(self._event_store),
                'failed_events': len(self._failed_events),
                'active_handlers': sum(len(handlers) for handlers in self._handlers.values()),
                'worker_count': len(self._workers)
            }
    
    def get_event(self, event_id: str) -> Optional[Event]:
        """Retrieve a stored event by ID"""
        return self._event_store.get(event_id)
    
    def get_failed_events(self) -> Dict[str, Event]:
        """Get all failed events"""
        return self._failed_events.copy()
    
    async def replay_failed_events(self):
        """Retry all failed events"""
        failed_events = list(self._failed_events.values())
        self._failed_events.clear()
        
        logger.info(f"Replaying {len(failed_events)} failed events")
        
        for event in failed_events:
            await self.publish(event)
    
    def get_handlers_for_event(self, event_type: EventType) -> List[str]:
        """Get list of handler names for an event type"""
        handlers = self._handlers.get(event_type, [])
        return [handler.handler.__name__ for handler in handlers]

# Lightweight module-level publish function for compatibility
# Some components import `from orchestration.event_bus import publish` expecting a sync helper.
# This function provides best-effort logging-based publication without requiring an EventBus instance.
# For full-featured eventing, instantiate EventBus and use its async publish method.

def publish(event_name: str, payload: Dict[str, Any]) -> None:
    """Synchronous helper to publish events (best-effort).

    Maps known query optimization event names to EventType for clarity and logs the payload.
    """
    try:
        mapping = {
            "query_optimization.requested": EventType.QUERY_OPTIMIZATION_REQUESTED,
            "query_optimization.completed": EventType.QUERY_OPTIMIZATION_COMPLETED,
            "query_optimizer.metrics": EventType.QUERY_OPTIMIZATION_METRICS,
        }
        et = mapping.get(event_name, EventType.WORKFLOW_STARTED)
        snippet = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)[:500]
        logger.debug(f"[event_bus.publish] {et.value} :: {event_name} :: {snippet}")
    except Exception as e:
        logger.debug(f"[event_bus.publish] {event_name} :: <unserializable payload> ({e})")
