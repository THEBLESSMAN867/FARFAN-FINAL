"""
Sistema de Coreografía de Eventos para coordinación distribuida
sin acoplamiento central usando patrones de Event Sourcing y CQRS
"""

import asyncio
import json
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Any, Optional, Callable, Set, Union
from dataclasses import dataclass, field
import logging
import hashlib
import uuid
from collections import defaultdict, deque

from pydantic import BaseModel, Field
from opentelemetry import trace

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


class EventType(str, Enum):
    """Tipos de eventos del sistema"""
    PROCESSING_STARTED = "processing.started"
    PROCESSING_COMPLETED = "processing.completed" 
    PROCESSING_FAILED = "processing.failed"
    STEP_COMPLETED = "step.completed"
    STEP_FAILED = "step.failed"
    COMPENSATION_TRIGGERED = "compensation.triggered"
    CIRCUIT_BREAKER_OPENED = "circuit_breaker.opened"
    BACKPRESSURE_DETECTED = "backpressure.detected"
    RESOURCE_EXHAUSTED = "resource.exhausted"
    METRICS_COLLECTED = "metrics.collected"
    SYSTEM_DEGRADED = "system.degraded"
    SYSTEM_RECOVERED = "system.recovered"


class Event(BaseModel):
    """Evento del sistema con trazabilidad completa"""
    event_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    event_type: EventType
    timestamp: datetime = Field(default_factory=datetime.now)
    source: str
    correlation_id: Optional[str] = None
    causation_id: Optional[str] = None  # ID del evento que causó este
    payload: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    version: str = "1.0"
    
    def __hash__(self):
        return hash(self.event_id)


class EventHandler(BaseModel):
    """Definición de un manejador de eventos"""
    handler_id: str
    event_types: List[EventType]
    handler_func: str  # Nombre de la función
    priority: int = 0
    async_processing: bool = True
    max_retries: int = 3
    retry_delay: float = 1.0
    dead_letter_queue: bool = True
    filter_condition: Optional[str] = None
    
    class Config:
        arbitrary_types_allowed = True


class Subscription(BaseModel):
    """Suscripción a eventos"""
    subscription_id: str
    subscriber: str
    event_patterns: List[str]  # Patrones de eventos a escuchar
    handler: EventHandler
    active: bool = True
    created_at: datetime = Field(default_factory=datetime.now)
    stats: Dict[str, int] = Field(default_factory=lambda: {
        "events_processed": 0,
        "events_failed": 0,
        "last_processed": None
    })


class EventStore:
    """Almacén de eventos con capacidades de replay y projection"""
    
    def __init__(self, max_events: int = 10000):
        self.events: deque = deque(maxlen=max_events)
        self.events_by_type: Dict[EventType, List[Event]] = defaultdict(list)
        self.events_by_correlation: Dict[str, List[Event]] = defaultdict(list)
        self._event_index: Dict[str, Event] = {}
        
    async def append_event(self, event: Event):
        """Almacena un evento de forma atómica"""
        self.events.append(event)
        self.events_by_type[event.event_type].append(event)
        self._event_index[event.event_id] = event
        
        if event.correlation_id:
            self.events_by_correlation[event.correlation_id].append(event)
    
    def get_events_by_type(self, event_type: EventType, since: Optional[datetime] = None) -> List[Event]:
        """Obtiene eventos por tipo opcionalmente desde una fecha"""
        events = self.events_by_type[event_type]
        if since:
            events = [e for e in events if e.timestamp >= since]
        return events
    
    def get_event_stream(self, correlation_id: str) -> List[Event]:
        """Obtiene la secuencia completa de eventos para una correlación"""
        return sorted(
            self.events_by_correlation[correlation_id], 
            key=lambda e: e.timestamp
        )
    
    def get_event_by_id(self, event_id: str) -> Optional[Event]:
        """Obtiene un evento por ID"""
        return self._event_index.get(event_id)


class EventChoreography:
    """
    Motor de coreografía que coordina servicios a través de eventos
    sin orquestación central, permitiendo autonomía y resiliencia
    """
    
    def __init__(self, telemetry_collector=None):
        self.event_store = EventStore()
        self.subscriptions: Dict[str, Subscription] = {}
        self.handlers: Dict[str, Callable] = {}
        self.active_handlers: Dict[str, asyncio.Task] = {}
        self.telemetry = telemetry_collector
        self._processing_lock = asyncio.Lock()
        self._saga_compensations: Dict[str, List[Callable]] = {}
        
        # Métricas de rendimiento
        self.metrics = {
            "events_published": 0,
            "events_processed": 0,
            "events_failed": 0,
            "avg_processing_time": 0.0,
            "active_subscriptions": 0
        }
    
    def register_handler(self, name: str, handler: Callable):
        """Registra un manejador de eventos"""
        self.handlers[name] = handler
        logger.info(f"Registered event handler: {name}")
    
    def subscribe(self, subscription: Subscription) -> str:
        """Registra una suscripción a eventos"""
        self.subscriptions[subscription.subscription_id] = subscription
        self.metrics["active_subscriptions"] = len(self.subscriptions)
        
        logger.info(f"Added subscription: {subscription.subscription_id} for {subscription.event_patterns}")
        return subscription.subscription_id
    
    def unsubscribe(self, subscription_id: str):
        """Cancela una suscripción"""
        if subscription_id in self.subscriptions:
            self.subscriptions[subscription_id].active = False
            self.subscriptions.pop(subscription_id)
            self.metrics["active_subscriptions"] = len(self.subscriptions)
            logger.info(f"Removed subscription: {subscription_id}")
    
    async def publish_event(self, event: Event) -> str:
        """Publica un evento y dispara handlers corresponden"""
        
        # Almacenar evento
        await self.event_store.append_event(event)
        self.metrics["events_published"] += 1
        
        with tracer.start_as_current_span("event.publish") as span:
            span.set_attribute("event.type", event.event_type.value)
            span.set_attribute("event.id", event.event_id)
            span.set_attribute("event.source", event.source)
            
            if event.correlation_id:
                span.set_attribute("event.correlation_id", event.correlation_id)
        
            # Encontrar suscripciones que coincidan
            matching_subscriptions = await self._find_matching_subscriptions(event)
            
            # Procesar suscripciones
            for subscription in matching_subscriptions:
                if subscription.handler.async_processing:
                    # Procesamiento asíncrono
                    task = asyncio.create_task(
                        self._process_event_async(event, subscription)
                    )
                    self.active_handlers[f"{subscription.subscription_id}_{event.event_id}"] = task
                else:
                    # Procesamiento síncrono
                    await self._process_event_sync(event, subscription)
        
        logger.debug(f"Published event {event.event_type} with {len(matching_subscriptions)} handlers")
        return event.event_id
    
    async def _find_matching_subscriptions(self, event: Event) -> List[Subscription]:
        """Encuentra suscripciones que coinciden con el evento"""
        matching = []
        
        for subscription in self.subscriptions.values():
            if not subscription.active:
                continue
                
            # Verificar patrones de evento
            if self._matches_event_patterns(event, subscription.event_patterns):
                # Verificar condición de filtro si existe
                if subscription.handler.filter_condition:
                    if await self._evaluate_filter_condition(event, subscription.handler.filter_condition):
                        matching.append(subscription)
                else:
                    matching.append(subscription)
        
        # Ordenar por prioridad
        return sorted(matching, key=lambda s: s.handler.priority, reverse=True)
    
    def _matches_event_patterns(self, event: Event, patterns: List[str]) -> bool:
        """Verifica si el evento coincide con los patrones"""
        import fnmatch
        
        event_type_str = event.event_type.value
        
        for pattern in patterns:
            if fnmatch.fnmatch(event_type_str, pattern):
                return True
        return False
    
    async def _evaluate_filter_condition(self, event: Event, condition: str) -> bool:
        """Evalúa condición de filtro"""
        try:
            # Contexto seguro para evaluación
            context = {
                'event_type': event.event_type.value,
                'source': event.source,
                'payload': event.payload,
                'correlation_id': event.correlation_id
            }
            from .compensation_engine import SafeExpressionEvaluator, ConditionEvaluationError
            
            result = SafeExpressionEvaluator.evaluate(condition, context)
            return bool(result)
            
        except ConditionEvaluationError as e:
            logger.warning(f"Filter condition evaluation failed: {e}")
            return True
        except Exception as e:
            logger.error(f"Unexpected error evaluating filter condition: {e}")
            return True
    
    async def _process_event_async(self, event: Event, subscription: Subscription):
        """Procesa un evento de forma asíncrona con retry"""
        handler_name = subscription.handler.handler_func
        
        if handler_name not in self.handlers:
            logger.error(f"Handler {handler_name} not found")
            return
        
        handler = self.handlers[handler_name]
        retry_count = 0
        last_exception = None
        
        while retry_count <= subscription.handler.max_retries:
            try:
                start_time = datetime.now()
                
                with tracer.start_as_current_span("event.handler") as span:
                    span.set_attribute("handler.name", handler_name)
                    span.set_attribute("event.type", event.event_type.value)
                    span.set_attribute("retry.attempt", retry_count)
                    
                    # Ejecutar handler
                    await handler(event)
                    
                    # Actualizar estadísticas
                    processing_time = (datetime.now() - start_time).total_seconds()
                    subscription.stats["events_processed"] += 1
                    subscription.stats["last_processed"] = datetime.now()
                    
                    self.metrics["events_processed"] += 1
                    self._update_avg_processing_time(processing_time)
                    
                    if self.telemetry:
                        await self.telemetry.record_event_processed(
                            event.event_type.value, 
                            handler_name, 
                            processing_time
                        )
                
                logger.debug(f"Event {event.event_id} processed by {handler_name}")
                return
                
            except Exception as e:
                last_exception = e
                retry_count += 1
                
                logger.warning(
                    f"Handler {handler_name} failed (attempt {retry_count}): {str(e)}"
                )
                
                if retry_count <= subscription.handler.max_retries:
                    await asyncio.sleep(subscription.handler.retry_delay * retry_count)
        
        # Todas las tentativas fallaron
        subscription.stats["events_failed"] += 1
        self.metrics["events_failed"] += 1
        
        if subscription.handler.dead_letter_queue:
            await self._send_to_dead_letter_queue(event, subscription, last_exception)
        
        logger.error(f"Handler {handler_name} failed permanently for event {event.event_id}")
    
    async def _process_event_sync(self, event: Event, subscription: Subscription):
        """Procesa un evento de forma síncrona"""
        async with self._processing_lock:
            await self._process_event_async(event, subscription)
    
    def _update_avg_processing_time(self, processing_time: float):
        """Actualiza el tiempo promedio de procesamiento"""
        current_avg = self.metrics["avg_processing_time"]
        processed_count = self.metrics["events_processed"]
        
        if processed_count == 1:
            self.metrics["avg_processing_time"] = processing_time
        else:
            self.metrics["avg_processing_time"] = (
                (current_avg * (processed_count - 1) + processing_time) / processed_count
            )
    
    async def _send_to_dead_letter_queue(self, event: Event, subscription: Subscription, error: Exception):
        """Envía evento fallido a cola de mensajes muertos"""
        dead_letter_event = Event(
            event_type=EventType.PROCESSING_FAILED,
            source="choreography.dead_letter",
            correlation_id=event.correlation_id,
            causation_id=event.event_id,
            payload={
                "original_event": event.model_dump(),
                "failed_handler": subscription.handler.handler_id,
                "error_message": str(error),
                "retry_count": subscription.handler.max_retries
            }
        )
        
        await self.event_store.append_event(dead_letter_event)
        
        if self.telemetry:
            await self.telemetry.record_event_failed(
                event.event_type.value,
                subscription.handler.handler_func,
                str(error)
            )
    
    # Patrones de compensación para Sagas
    
    def register_compensation(self, correlation_id: str, compensation_handler: Callable):
        """Registra un handler de compensación para una saga"""
        if correlation_id not in self._saga_compensations:
            self._saga_compensations[correlation_id] = []
        
        self._saga_compensations[correlation_id].append(compensation_handler)
    
    async def trigger_compensation(self, correlation_id: str):
        """Dispara compensación para todos los pasos de una saga"""
        if correlation_id not in self._saga_compensations:
            return
        
        compensation_event = Event(
            event_type=EventType.COMPENSATION_TRIGGERED,
            source="choreography.compensation",
            correlation_id=correlation_id,
            payload={"saga_id": correlation_id}
        )
        
        await self.publish_event(compensation_event)
        
        # Ejecutar compensaciones en orden reverso
        compensations = self._saga_compensations[correlation_id]
        for compensation in reversed(compensations):
            try:
                await compensation(correlation_id)
                logger.info(f"Compensation executed for saga {correlation_id}")
            except Exception as e:
                logger.error(f"Compensation failed for saga {correlation_id}: {str(e)}")
    
    # Consultas y proyecciones
    
    async def get_event_history(
        self, 
        correlation_id: str = None,
        event_type: EventType = None,
        since: datetime = None
    ) -> List[Event]:
        """Obtiene historial de eventos con filtros"""
        
        if correlation_id:
            events = self.event_store.get_event_stream(correlation_id)
        elif event_type:
            events = self.event_store.get_events_by_type(event_type, since)
        else:
            events = list(self.event_store.events)
            if since:
                events = [e for e in events if e.timestamp >= since]
        
        return events
    
    async def get_metrics(self) -> Dict[str, Any]:
        """Obtiene métricas del sistema de coreografía"""
        active_handlers_count = len([
            task for task in self.active_handlers.values() 
            if not task.done()
        ])
        
        subscription_stats = {}
        for sub_id, subscription in self.subscriptions.items():
            subscription_stats[sub_id] = subscription.stats
        
        return {
            **self.metrics,
            "active_handlers": active_handlers_count,
            "subscription_stats": subscription_stats,
            "event_store_size": len(self.event_store.events)
        }
    
    async def replay_events(
        self,
        from_timestamp: datetime,
        to_timestamp: Optional[datetime] = None,
        correlation_id: Optional[str] = None,
        subscription_ids: Optional[List[str]] = None
    ):
        """Reproduce eventos para reconstruir estado o testing"""
        
        to_timestamp = to_timestamp or datetime.now()
        
        # Obtener eventos en rango
        if correlation_id:
            events = self.event_store.get_event_stream(correlation_id)
        else:
            events = [e for e in self.event_store.events 
                     if from_timestamp <= e.timestamp <= to_timestamp]
        
        # Filtrar suscripciones si se especificaron
        target_subscriptions = None
        if subscription_ids:
            target_subscriptions = {
                sub_id: sub for sub_id, sub in self.subscriptions.items()
                if sub_id in subscription_ids
            }
        
        # Reproducir eventos
        for event in sorted(events, key=lambda e: e.timestamp):
            matching_subs = await self._find_matching_subscriptions(event)
            
            if target_subscriptions:
                matching_subs = [
                    sub for sub in matching_subs 
                    if sub.subscription_id in target_subscriptions
                ]
            
            for subscription in matching_subs:
                await self._process_event_sync(event, subscription)
        
        logger.info(f"Replayed {len(events)} events")
    
    async def cleanup_completed_tasks(self):
        """Limpia tareas completadas para evitar memory leaks"""
        completed_tasks = [
            key for key, task in self.active_handlers.items()
            if task.done()
        ]
        
        for key in completed_tasks:
            self.active_handlers.pop(key)
        
        logger.debug(f"Cleaned up {len(completed_tasks)} completed tasks")
    
    async def shutdown(self):
        """Cierre elegante del sistema de coreografía"""
        logger.info("Shutting down event choreography...")
        
        # Cancelar todas las tareas activas
        for task in self.active_handlers.values():
            if not task.done():
                task.cancel()
        
        # Esperar a que terminen
        if self.active_handlers:
            await asyncio.gather(*self.active_handlers.values(), return_exceptions=True)
        
        self.active_handlers.clear()
        self.subscriptions.clear()
        
        logger.info("Event choreography shut down completed")