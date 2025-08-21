"""
Gestor de Backpressure para control de flujo adaptativo
que previene sobrecarga del sistema y optimiza throughput
"""

import asyncio
import time
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any, Callable, Tuple
from dataclasses import dataclass, field
import logging
from collections import deque
import statistics

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class BackpressureStrategy(str, Enum):
    """Estrategias de manejo de backpressure"""
    DROP_OLDEST = "drop_oldest"      # Eliminar elementos más antiguos
    DROP_NEWEST = "drop_newest"      # Rechazar nuevos elementos
    ADAPTIVE_RATE = "adaptive_rate"   # Ajustar tasa dinámicamente
    CIRCUIT_BREAKER = "circuit_breaker" # Activar circuit breaker
    LOAD_SHEDDING = "load_shedding"  # Eliminar carga selectivamente
    PRIORITY_QUEUE = "priority_queue" # Cola con prioridades


class LoadLevel(str, Enum):
    """Niveles de carga del sistema"""
    LOW = "low"           # < 30% capacidad
    NORMAL = "normal"     # 30-70% capacidad  
    HIGH = "high"         # 70-90% capacidad
    CRITICAL = "critical" # > 90% capacidad
    OVERLOADED = "overloaded" # > 100% capacidad


@dataclass
class BackpressureMetrics:
    """Métricas de backpressure y control de flujo"""
    queue_size: int = 0
    queue_capacity: int = 0
    processing_rate: float = 0.0  # elementos/segundo
    arrival_rate: float = 0.0     # elementos/segundo
    average_wait_time: float = 0.0
    dropped_items: int = 0
    rejected_items: int = 0
    load_level: LoadLevel = LoadLevel.LOW
    
    # Métricas de rendimiento
    throughput: float = 0.0
    latency_p50: float = 0.0
    latency_p95: float = 0.0
    latency_p99: float = 0.0
    
    # Tendencias
    load_trend: str = "stable"  # increasing, decreasing, stable
    prediction_next_minute: LoadLevel = LoadLevel.LOW


class QueueItem(BaseModel):
    """Elemento en cola con metadatos"""
    item_id: str
    payload: Any
    priority: int = 0
    created_at: datetime = Field(default_factory=datetime.now)
    processing_attempts: int = 0
    max_retries: int = 3
    timeout: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    def is_expired(self) -> bool:
        """Verifica si el elemento ha expirado"""
        return self.timeout and datetime.now() > self.timeout
    
    class Config:
        arbitrary_types_allowed = True


class AdaptiveQueue:
    """Cola adaptativa con múltiples estrategias de backpressure"""
    
    def __init__(
        self,
        name: str,
        max_size: int = 1000,
        strategy: BackpressureStrategy = BackpressureStrategy.ADAPTIVE_RATE,
        priority_levels: int = 3
    ):
        self.name = name
        self.max_size = max_size
        self.strategy = strategy
        self.priority_levels = priority_levels
        
        # Colas por prioridad
        self.queues: List[deque] = [deque() for _ in range(priority_levels)]
        self.total_size = 0
        
        # Métricas y estadísticas
        self.metrics = BackpressureMetrics(queue_capacity=max_size)
        self._arrival_times: deque = deque(maxlen=1000)
        self._processing_times: deque = deque(maxlen=1000)
        self._wait_times: deque = deque(maxlen=1000)
        
        # Control de flujo adaptativo
        self.current_rate_limit = 100.0  # elementos/segundo
        self.min_rate_limit = 1.0
        self.max_rate_limit = 1000.0
        self.rate_adjustment_factor = 1.1
        
        # Predicción y tendencias
        self._load_history: deque = deque(maxlen=60)  # último minuto
        self._last_metrics_update = datetime.now()
        
        # Lock para thread safety
        self._lock = asyncio.Lock()
    
    async def enqueue(self, item: QueueItem) -> bool:
        """
        Añade elemento a la cola aplicando estrategias de backpressure
        
        Returns:
            True si se añadió, False si se rechazó/eliminó
        """
        async with self._lock:
            self._arrival_times.append(datetime.now())
            
            # Verificar si el item está expirado
            if item.is_expired():
                self.metrics.dropped_items += 1
                return False
            
            # Aplicar estrategias de backpressure si estamos llenos
            if self.total_size >= self.max_size:
                if not await self._handle_backpressure(item):
                    self.metrics.rejected_items += 1
                    return False
            
            # Añadir a la cola apropiada por prioridad
            priority = min(item.priority, self.priority_levels - 1)
            self.queues[priority].append(item)
            self.total_size += 1
            
            # Actualizar métricas
            await self._update_metrics()
            
            logger.debug(f"Enqueued item {item.item_id} with priority {priority}")
            return True
    
    async def dequeue(self, timeout: Optional[float] = None) -> Optional[QueueItem]:
        """
        Extrae elemento de mayor prioridad de la cola
        
        Args:
            timeout: Tiempo máximo a esperar por un elemento
            
        Returns:
            Elemento o None si timeout/vacía
        """
        start_time = time.time()
        
        while True:
            async with self._lock:
                # Buscar elemento de mayor prioridad
                for priority_queue in self.queues:
                    if priority_queue:
                        item = priority_queue.popleft()
                        self.total_size -= 1
                        
                        # Registrar tiempo de espera
                        wait_time = (datetime.now() - item.created_at).total_seconds()
                        self._wait_times.append(wait_time)
                        
                        # Verificar expiración
                        if item.is_expired():
                            self.metrics.dropped_items += 1
                            continue
                        
                        self._processing_times.append(datetime.now())
                        await self._update_metrics()
                        
                        return item
                
                # No hay elementos disponibles
                if timeout and (time.time() - start_time) >= timeout:
                    return None
            
            # Esperar un poco antes de intentar de nuevo
            await asyncio.sleep(0.01)
    
    async def _handle_backpressure(self, new_item: QueueItem) -> bool:
        """
        Maneja backpressure según la estrategia configurada
        
        Returns:
            True si se puede añadir el elemento, False si se rechaza
        """
        
        if self.strategy == BackpressureStrategy.DROP_OLDEST:
            # Eliminar el elemento más antiguo de menor prioridad
            for priority in reversed(range(self.priority_levels)):
                if self.queues[priority]:
                    dropped_item = self.queues[priority].popleft()
                    self.total_size -= 1
                    self.metrics.dropped_items += 1
                    logger.debug(f"Dropped oldest item {dropped_item.item_id}")
                    return True
            
        elif self.strategy == BackpressureStrategy.DROP_NEWEST:
            # Rechazar el nuevo elemento
            return False
            
        elif self.strategy == BackpressureStrategy.ADAPTIVE_RATE:
            # Ajustar tasa de procesamiento
            await self._adjust_processing_rate()
            # Si la tasa no es suficiente, rechazar
            if self.metrics.arrival_rate > self.current_rate_limit:
                return False
            return True
            
        elif self.strategy == BackpressureStrategy.LOAD_SHEDDING:
            # Eliminar elementos de menor prioridad
            return await self._shed_load(new_item)
            
        elif self.strategy == BackpressureStrategy.PRIORITY_QUEUE:
            # Solo rechazar si el nuevo elemento tiene menor prioridad
            # que el más bajo en la cola
            min_priority_in_queue = self._get_min_priority_in_queue()
            if new_item.priority >= min_priority_in_queue:
                # Eliminar elemento de menor prioridad
                return await self._remove_lowest_priority_item()
            else:
                return False
        
        return False
    
    async def _adjust_processing_rate(self):
        """Ajusta la tasa de procesamiento basada en métricas"""
        current_load = self.total_size / self.max_size
        
        if current_load > 0.9:
            # Reducir tasa si estamos muy llenos
            self.current_rate_limit = max(
                self.current_rate_limit / self.rate_adjustment_factor,
                self.min_rate_limit
            )
        elif current_load < 0.5:
            # Aumentar tasa si tenemos capacidad
            self.current_rate_limit = min(
                self.current_rate_limit * self.rate_adjustment_factor,
                self.max_rate_limit
            )
        
        logger.debug(f"Adjusted rate limit to {self.current_rate_limit:.2f} items/sec")
    
    async def _shed_load(self, new_item: QueueItem) -> bool:
        """Implementa load shedding inteligente"""
        # Eliminar elementos expirados primero
        removed_expired = await self._remove_expired_items()
        if removed_expired and self.total_size < self.max_size:
            return True
        
        # Eliminar elementos con muchos reintentos
        removed_failed = await self._remove_failed_items()
        if removed_failed and self.total_size < self.max_size:
            return True
        
        # Como último recurso, eliminar elementos de menor prioridad
        return await self._remove_lowest_priority_item()
    
    async def _remove_expired_items(self) -> bool:
        """Remueve elementos expirados"""
        removed = False
        for priority_queue in self.queues:
            items_to_remove = []
            for item in priority_queue:
                if item.is_expired():
                    items_to_remove.append(item)
            
            for item in items_to_remove:
                priority_queue.remove(item)
                self.total_size -= 1
                self.metrics.dropped_items += 1
                removed = True
        
        return removed
    
    async def _remove_failed_items(self) -> bool:
        """Remueve elementos con muchos fallos"""
        removed = False
        for priority_queue in self.queues:
            items_to_remove = []
            for item in priority_queue:
                if item.processing_attempts >= item.max_retries:
                    items_to_remove.append(item)
            
            for item in items_to_remove:
                priority_queue.remove(item)
                self.total_size -= 1
                self.metrics.dropped_items += 1
                removed = True
        
        return removed
    
    def _get_min_priority_in_queue(self) -> int:
        """Obtiene la prioridad mínima de elementos en cola"""
        for priority in reversed(range(self.priority_levels)):
            if self.queues[priority]:
                return priority
        return 0
    
    async def _remove_lowest_priority_item(self) -> bool:
        """Remueve un elemento de menor prioridad"""
        for priority in reversed(range(self.priority_levels)):
            if self.queues[priority]:
                dropped_item = self.queues[priority].popleft()
                self.total_size -= 1
                self.metrics.dropped_items += 1
                logger.debug(f"Removed low priority item {dropped_item.item_id}")
                return True
        return False
    
    async def _update_metrics(self):
        """Actualiza métricas y predicciones"""
        now = datetime.now()
        
        # Calcular tasas solo si ha pasado suficiente tiempo
        if (now - self._last_metrics_update).seconds >= 1:
            
            # Tasa de llegada (elementos por segundo en último minuto)
            recent_arrivals = [
                t for t in self._arrival_times 
                if (now - t).seconds <= 60
            ]
            self.metrics.arrival_rate = len(recent_arrivals) / 60.0
            
            # Tasa de procesamiento
            recent_processing = [
                t for t in self._processing_times 
                if (now - t).seconds <= 60
            ]
            self.metrics.processing_rate = len(recent_processing) / 60.0
            
            # Actualizar métricas de cola
            self.metrics.queue_size = self.total_size
            
            # Calcular nivel de carga
            load_ratio = self.total_size / self.max_size
            if load_ratio < 0.3:
                self.metrics.load_level = LoadLevel.LOW
            elif load_ratio < 0.7:
                self.metrics.load_level = LoadLevel.NORMAL
            elif load_ratio < 0.9:
                self.metrics.load_level = LoadLevel.HIGH
            elif load_ratio <= 1.0:
                self.metrics.load_level = LoadLevel.CRITICAL
            else:
                self.metrics.load_level = LoadLevel.OVERLOADED
            
            # Calcular latencias
            if self._wait_times:
                sorted_waits = sorted(self._wait_times)
                self.metrics.latency_p50 = statistics.median(sorted_waits)
                self.metrics.latency_p95 = statistics.quantiles(sorted_waits, n=20)[18]  # 95th percentile
                self.metrics.latency_p99 = statistics.quantiles(sorted_waits, n=100)[98] # 99th percentile
                self.metrics.average_wait_time = statistics.mean(sorted_waits)
            
            # Calcular throughput
            self.metrics.throughput = min(
                self.metrics.arrival_rate, 
                self.metrics.processing_rate
            )
            
            # Añadir a historial para predicciones
            self._load_history.append(load_ratio)
            
            # Calcular tendencias
            await self._calculate_trends()
            
            self._last_metrics_update = now
    
    async def _calculate_trends(self):
        """Calcula tendencias y predicciones"""
        if len(self._load_history) < 10:
            return
        
        recent_loads = list(self._load_history)[-10:]
        older_loads = list(self._load_history)[-20:-10] if len(self._load_history) >= 20 else recent_loads
        
        recent_avg = statistics.mean(recent_loads)
        older_avg = statistics.mean(older_loads)
        
        if recent_avg > older_avg * 1.1:
            self.metrics.load_trend = "increasing"
        elif recent_avg < older_avg * 0.9:
            self.metrics.load_trend = "decreasing" 
        else:
            self.metrics.load_trend = "stable"
        
        # Predicción simple para el próximo minuto
        if self.metrics.load_trend == "increasing":
            predicted_load = recent_avg * 1.2
        elif self.metrics.load_trend == "decreasing":
            predicted_load = recent_avg * 0.8
        else:
            predicted_load = recent_avg
        
        # Convertir a LoadLevel
        if predicted_load < 0.3:
            self.metrics.prediction_next_minute = LoadLevel.LOW
        elif predicted_load < 0.7:
            self.metrics.prediction_next_minute = LoadLevel.NORMAL
        elif predicted_load < 0.9:
            self.metrics.prediction_next_minute = LoadLevel.HIGH
        else:
            self.metrics.prediction_next_minute = LoadLevel.CRITICAL
    
    def get_metrics(self) -> Dict[str, Any]:
        """Obtiene métricas actuales de la cola"""
        return {
            "name": self.name,
            "queue_size": self.metrics.queue_size,
            "queue_capacity": self.metrics.queue_capacity,
            "utilization": self.metrics.queue_size / self.metrics.queue_capacity,
            "load_level": self.metrics.load_level.value,
            "arrival_rate": self.metrics.arrival_rate,
            "processing_rate": self.metrics.processing_rate,
            "throughput": self.metrics.throughput,
            "average_wait_time": self.metrics.average_wait_time,
            "latency_p50": self.metrics.latency_p50,
            "latency_p95": self.metrics.latency_p95,
            "latency_p99": self.metrics.latency_p99,
            "dropped_items": self.metrics.dropped_items,
            "rejected_items": self.metrics.rejected_items,
            "load_trend": self.metrics.load_trend,
            "prediction_next_minute": self.metrics.prediction_next_minute.value,
            "current_rate_limit": self.current_rate_limit,
            "strategy": self.strategy.value
        }
    
    async def clear_expired(self):
        """Limpia elementos expirados de todas las colas"""
        await self._remove_expired_items()
        await self._update_metrics()
    
    def is_empty(self) -> bool:
        """Verifica si la cola está vacía"""
        return self.total_size == 0
    
    def is_full(self) -> bool:
        """Verifica si la cola está llena"""
        return self.total_size >= self.max_size


class BackpressureManager:
    """Administrador global de backpressure para múltiples componentes"""
    
    def __init__(self, telemetry_collector=None):
        self.queues: Dict[str, AdaptiveQueue] = {}
        self.telemetry = telemetry_collector
        self._monitoring_task: Optional[asyncio.Task] = None
        self._global_metrics = {
            "total_queued_items": 0,
            "total_dropped_items": 0,
            "total_rejected_items": 0,
            "overall_load_level": LoadLevel.LOW,
            "active_queues": 0
        }
    
    def create_queue(
        self,
        name: str,
        max_size: int = 1000,
        strategy: BackpressureStrategy = BackpressureStrategy.ADAPTIVE_RATE,
        priority_levels: int = 3
    ) -> AdaptiveQueue:
        """Crea y registra una nueva cola adaptativa"""
        
        if name in self.queues:
            logger.warning(f"Queue {name} already exists, returning existing instance")
            return self.queues[name]
        
        queue = AdaptiveQueue(name, max_size, strategy, priority_levels)
        self.queues[name] = queue
        
        logger.info(f"Created adaptive queue: {name} (max_size={max_size}, strategy={strategy.value})")
        return queue
    
    def get_queue(self, name: str) -> Optional[AdaptiveQueue]:
        """Obtiene una cola por nombre"""
        return self.queues.get(name)
    
    async def start_monitoring(self, interval: float = 10.0):
        """Inicia monitoreo global de backpressure"""
        if self._monitoring_task:
            return
        
        self._monitoring_task = asyncio.create_task(
            self._monitoring_loop(interval)
        )
        logger.info("Started backpressure monitoring")
    
    async def stop_monitoring(self):
        """Detiene monitoreo global"""
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
            self._monitoring_task = None
        
        logger.info("Stopped backpressure monitoring")
    
    async def _monitoring_loop(self, interval: float):
        """Loop de monitoreo continuo"""
        while True:
            try:
                await self._update_global_metrics()
                await self._check_system_health()
                await self._cleanup_expired_items()
                
                if self.telemetry:
                    await self.telemetry.record_backpressure_metrics(self._global_metrics)
                
                await asyncio.sleep(interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in backpressure monitoring: {e}")
                await asyncio.sleep(interval)
    
    async def _update_global_metrics(self):
        """Actualiza métricas globales del sistema"""
        total_queued = 0
        total_dropped = 0
        total_rejected = 0
        max_load_level = LoadLevel.LOW
        
        for queue in self.queues.values():
            metrics = queue.get_metrics()
            total_queued += metrics["queue_size"]
            total_dropped += metrics["dropped_items"] 
            total_rejected += metrics["rejected_items"]
            
            # Determinar nivel máximo de carga
            queue_load = LoadLevel(metrics["load_level"])
            if (queue_load == LoadLevel.OVERLOADED or 
                (queue_load == LoadLevel.CRITICAL and max_load_level != LoadLevel.OVERLOADED) or
                (queue_load == LoadLevel.HIGH and max_load_level not in [LoadLevel.CRITICAL, LoadLevel.OVERLOADED])):
                max_load_level = queue_load
        
        self._global_metrics.update({
            "total_queued_items": total_queued,
            "total_dropped_items": total_dropped,
            "total_rejected_items": total_rejected,
            "overall_load_level": max_load_level,
            "active_queues": len(self.queues)
        })
    
    async def _check_system_health(self):
        """Verifica salud del sistema y toma acciones correctivas"""
        if self._global_metrics["overall_load_level"] in [LoadLevel.CRITICAL, LoadLevel.OVERLOADED]:
            logger.warning(
                f"System under high load: {self._global_metrics['overall_load_level'].value}"
            )
            
            # Aplicar medidas de emergencia
            await self._apply_emergency_measures()
    
    async def _apply_emergency_measures(self):
        """Aplica medidas de emergencia en caso de sobrecarga"""
        
        # Limpiar elementos expirados agresivamente
        for queue in self.queues.values():
            await queue.clear_expired()
        
        # Reducir tasas de procesamiento en colas críticas
        for queue in self.queues.values():
            if queue.metrics.load_level in [LoadLevel.CRITICAL, LoadLevel.OVERLOADED]:
                queue.current_rate_limit = max(
                    queue.current_rate_limit * 0.5,
                    queue.min_rate_limit
                )
        
        logger.warning("Applied emergency backpressure measures")
    
    async def _cleanup_expired_items(self):
        """Limpia elementos expirados de todas las colas"""
        for queue in self.queues.values():
            await queue.clear_expired()
    
    def get_global_metrics(self) -> Dict[str, Any]:
        """Obtiene métricas globales del sistema"""
        queue_metrics = {
            name: queue.get_metrics() 
            for name, queue in self.queues.items()
        }
        
        return {
            **self._global_metrics,
            "queue_details": queue_metrics
        }
    
    async def get_health_report(self) -> Dict[str, Any]:
        """Genera reporte de salud del sistema de backpressure"""
        health_score = 100
        issues = []
        recommendations = []
        
        for name, queue in self.queues.items():
            metrics = queue.get_metrics()
            
            # Evaluar problemas potenciales
            if metrics["utilization"] > 0.9:
                health_score -= 20
                issues.append(f"Queue {name} is at {metrics['utilization']:.1%} capacity")
                recommendations.append(f"Consider increasing capacity for {name} queue")
            
            if metrics["latency_p95"] > 30.0:  # >30 segundos
                health_score -= 15
                issues.append(f"Queue {name} has high latency (P95: {metrics['latency_p95']:.1f}s)")
                recommendations.append(f"Optimize processing speed for {name}")
            
            if metrics["dropped_items"] > metrics["queue_size"] * 0.1:
                health_score -= 10
                issues.append(f"Queue {name} is dropping many items ({metrics['dropped_items']})")
                recommendations.append(f"Review backpressure strategy for {name}")
        
        return {
            "health_score": max(health_score, 0),
            "overall_status": "healthy" if health_score >= 80 else "degraded" if health_score >= 50 else "critical",
            "issues": issues,
            "recommendations": recommendations,
            "global_metrics": self._global_metrics
        }