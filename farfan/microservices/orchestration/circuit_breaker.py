"""
Implementación de Circuit Breaker pattern para proteger servicios
contra fallas en cascada con auto-recuperación inteligente
"""

import asyncio
import time
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, Optional, Any, Callable, List
from dataclasses import dataclass
import logging
import statistics
from collections import deque

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class CircuitState(str, Enum):
    """Estados del circuit breaker"""
    CLOSED = "closed"      # Funcionamiento normal
    OPEN = "open"          # Circuito abierto, rechaza requests
    HALF_OPEN = "half_open" # Probando si el servicio se recuperó


class CircuitBreakerConfig(BaseModel):
    """Configuración del circuit breaker"""
    name: str
    failure_threshold: int = 5           # Errores consecutivos para abrir
    recovery_timeout: float = 60.0       # Segundos antes de intentar half-open
    success_threshold: int = 3           # Éxitos en half-open para cerrar
    timeout: float = 30.0                # Timeout por request
    expected_exception: type = Exception
    half_open_max_calls: int = 5         # Máximo calls en half-open
    
    # Configuración adaptativa
    enable_adaptive_timeout: bool = True
    timeout_multiplier: float = 1.5
    min_timeout: float = 5.0
    max_timeout: float = 300.0
    
    # Métricas avanzadas
    slow_call_duration_threshold: float = 10.0
    slow_call_rate_threshold: float = 0.5
    minimum_number_of_calls: int = 10
    sliding_window_size: int = 100
    
    class Config:
        arbitrary_types_allowed = True


@dataclass
class CallAttempt:
    """Registro de un intento de llamada"""
    timestamp: datetime
    duration: float
    success: bool
    exception: Optional[str] = None


class CircuitBreakerMetrics:
    """Métricas detalladas del circuit breaker"""
    
    def __init__(self, window_size: int = 100):
        self.window_size = window_size
        self.calls: deque = deque(maxlen=window_size)
        self.total_calls = 0
        self.successful_calls = 0
        self.failed_calls = 0
        self.slow_calls = 0
        self.last_failure_time: Optional[datetime] = None
        self.state_transitions: List[tuple] = []
    
    def record_call(self, attempt: CallAttempt):
        """Registra un intento de llamada"""
        self.calls.append(attempt)
        self.total_calls += 1
        
        if attempt.success:
            self.successful_calls += 1
        else:
            self.failed_calls += 1
            self.last_failure_time = attempt.timestamp
    
    def record_slow_call(self):
        """Registra una llamada lenta"""
        self.slow_calls += 1
    
    def record_state_transition(self, from_state: CircuitState, to_state: CircuitState):
        """Registra transición de estado"""
        self.state_transitions.append((from_state, to_state, datetime.now()))
    
    def get_failure_rate(self) -> float:
        """Calcula tasa de fallas en ventana deslizante"""
        if not self.calls:
            return 0.0
        
        failed_calls = sum(1 for call in self.calls if not call.success)
        return failed_calls / len(self.calls)
    
    def get_slow_call_rate(self) -> float:
        """Calcula tasa de llamadas lentas"""
        if not self.calls:
            return 0.0
        
        slow_calls = sum(1 for call in self.calls 
                        if call.duration > 10.0)  # threshold configurable
        return slow_calls / len(self.calls)
    
    def get_average_response_time(self) -> float:
        """Calcula tiempo promedio de respuesta"""
        if not self.calls:
            return 0.0
        
        successful_calls = [call for call in self.calls if call.success]
        if not successful_calls:
            return 0.0
        
        return statistics.mean(call.duration for call in successful_calls)
    
    def get_percentile_response_time(self, percentile: float) -> float:
        """Calcula percentil de tiempo de respuesta"""
        if not self.calls:
            return 0.0
        
        successful_calls = [call for call in self.calls if call.success]
        if not successful_calls:
            return 0.0
        
        durations = [call.duration for call in successful_calls]
        return statistics.quantiles(durations, n=100)[int(percentile)]


class CircuitBreaker:
    """
    Circuit Breaker inteligente con capacidades adaptativas
    y métricas detalladas para protección contra fallas en cascada
    """
    
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.half_open_call_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.last_attempt_time: Optional[datetime] = None
        self.next_attempt_time: Optional[datetime] = None
        self.current_timeout = config.timeout
        
        # Métricas avanzadas
        self.metrics = CircuitBreakerMetrics(config.sliding_window_size)
        
        # Lock para thread safety
        self._lock = asyncio.Lock()
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Ejecuta función protegida por el circuit breaker
        
        Args:
            func: Función a ejecutar
            *args, **kwargs: Argumentos para la función
            
        Returns:
            Resultado de la función
            
        Raises:
            CircuitBreakerOpenException: Si el circuito está abierto
            Exception: Excepción original de la función
        """
        async with self._lock:
            if not await self._can_execute():
                raise CircuitBreakerOpenException(
                    f"Circuit breaker '{self.config.name}' is OPEN"
                )
            
            if self.state == CircuitState.HALF_OPEN:
                self.half_open_call_count += 1
        
        # Ejecutar la función con timeout y métricas
        start_time = datetime.now()
        attempt = None
        
        try:
            if asyncio.iscoroutinefunction(func):
                result = await asyncio.wait_for(
                    func(*args, **kwargs), 
                    timeout=self.current_timeout
                )
            else:
                result = func(*args, **kwargs)
            
            # Llamada exitosa
            duration = (datetime.now() - start_time).total_seconds()
            attempt = CallAttempt(start_time, duration, True)
            
            await self._on_success()
            
            return result
            
        except Exception as e:
            # Llamada falló
            duration = (datetime.now() - start_time).total_seconds()
            attempt = CallAttempt(start_time, duration, False, str(e))
            
            await self._on_failure(e)
            raise e
            
        finally:
            if attempt:
                self.metrics.record_call(attempt)
                
                # Detectar llamadas lentas
                if (attempt.duration > self.config.slow_call_duration_threshold and 
                    attempt.success):
                    self.metrics.record_slow_call()
            
            self.last_attempt_time = datetime.now()
    
    async def _can_execute(self) -> bool:
        """Verifica si se puede ejecutar una llamada"""
        now = datetime.now()
        
        if self.state == CircuitState.CLOSED:
            return True
            
        elif self.state == CircuitState.OPEN:
            # Verificar si es tiempo de intentar half-open
            if (self.next_attempt_time and 
                now >= self.next_attempt_time):
                await self._transition_to_half_open()
                return True
            return False
            
        elif self.state == CircuitState.HALF_OPEN:
            # Limitar llamadas en half-open
            return self.half_open_call_count < self.config.half_open_max_calls
        
        return False
    
    async def _on_success(self):
        """Maneja una llamada exitosa"""
        self.failure_count = 0
        
        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            
            if self.success_count >= self.config.success_threshold:
                await self._transition_to_closed()
        
        # Ajuste adaptativo de timeout
        if self.config.enable_adaptive_timeout:
            await self._adjust_timeout_on_success()
    
    async def _on_failure(self, exception: Exception):
        """Maneja una llamada fallida"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.state == CircuitState.CLOSED:
            # Verificar múltiples condiciones para abrir
            should_open = await self._should_open_circuit()
            if should_open:
                await self._transition_to_open()
                
        elif self.state == CircuitState.HALF_OPEN:
            # Volver a open inmediatamente en half-open
            await self._transition_to_open()
        
        # Ajuste adaptativo de timeout
        if self.config.enable_adaptive_timeout:
            await self._adjust_timeout_on_failure()
    
    async def _should_open_circuit(self) -> bool:
        """Determina si se debe abrir el circuito usando múltiples métricas"""
        
        # Condición básica: umbral de fallas
        if self.failure_count >= self.config.failure_threshold:
            return True
        
        # Verificar si tenemos suficientes llamadas para análisis
        if len(self.metrics.calls) < self.config.minimum_number_of_calls:
            return False
        
        # Condición: alta tasa de fallas
        failure_rate = self.metrics.get_failure_rate()
        if failure_rate > 0.5:  # 50% de fallas
            return True
        
        # Condición: alta tasa de llamadas lentas
        slow_call_rate = self.metrics.get_slow_call_rate()
        if slow_call_rate > self.config.slow_call_rate_threshold:
            return True
        
        return False
    
    async def _transition_to_open(self):
        """Transición a estado OPEN"""
        old_state = self.state
        self.state = CircuitState.OPEN
        self.half_open_call_count = 0
        self.success_count = 0
        
        # Calcular próximo intento con backoff exponencial
        backoff_multiplier = min(self.failure_count, 10)  # Limitar backoff
        recovery_delay = self.config.recovery_timeout * backoff_multiplier
        self.next_attempt_time = datetime.now() + timedelta(seconds=recovery_delay)
        
        self.metrics.record_state_transition(old_state, self.state)
        logger.warning(
            f"Circuit breaker '{self.config.name}' opened. "
            f"Next attempt at {self.next_attempt_time}"
        )
    
    async def _transition_to_half_open(self):
        """Transición a estado HALF_OPEN"""
        old_state = self.state
        self.state = CircuitState.HALF_OPEN
        self.half_open_call_count = 0
        self.success_count = 0
        
        self.metrics.record_state_transition(old_state, self.state)
        logger.info(f"Circuit breaker '{self.config.name}' half-opened")
    
    async def _transition_to_closed(self):
        """Transición a estado CLOSED"""
        old_state = self.state
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.half_open_call_count = 0
        self.success_count = 0
        self.next_attempt_time = None
        
        self.metrics.record_state_transition(old_state, self.state)
        logger.info(f"Circuit breaker '{self.config.name}' closed - service recovered")
    
    async def _adjust_timeout_on_success(self):
        """Ajusta timeout basado en éxito (reducir gradually)"""
        avg_response_time = self.metrics.get_average_response_time()
        if avg_response_time > 0:
            # Reducir timeout gradualmente hacia el tiempo promedio
            new_timeout = max(
                avg_response_time * 1.2,  # 20% buffer
                self.config.min_timeout
            )
            self.current_timeout = min(new_timeout, self.current_timeout * 0.95)
    
    async def _adjust_timeout_on_failure(self):
        """Ajusta timeout basado en falla (incrementar)"""
        self.current_timeout = min(
            self.current_timeout * self.config.timeout_multiplier,
            self.config.max_timeout
        )
    
    def can_execute(self) -> bool:
        """Versión síncrona de verificación de ejecución"""
        now = datetime.now()
        
        if self.state == CircuitState.CLOSED:
            return True
        elif self.state == CircuitState.OPEN:
            return (self.next_attempt_time and 
                   now >= self.next_attempt_time)
        elif self.state == CircuitState.HALF_OPEN:
            return self.half_open_call_count < self.config.half_open_max_calls
        
        return False
    
    def record_success(self):
        """Registra éxito manualmente (para integración legacy)"""
        asyncio.create_task(self._on_success())
    
    def record_failure(self):
        """Registra falla manualmente (para integración legacy)"""
        asyncio.create_task(self._on_failure(Exception("Manual failure record")))
    
    def get_metrics(self) -> Dict[str, Any]:
        """Obtiene métricas detalladas del circuit breaker"""
        return {
            "name": self.config.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "current_timeout": self.current_timeout,
            "failure_rate": self.metrics.get_failure_rate(),
            "slow_call_rate": self.metrics.get_slow_call_rate(),
            "average_response_time": self.metrics.get_average_response_time(),
            "total_calls": self.metrics.total_calls,
            "successful_calls": self.metrics.successful_calls,
            "failed_calls": self.metrics.failed_calls,
            "last_failure_time": self.last_failure_time.isoformat() if self.last_failure_time else None,
            "next_attempt_time": self.next_attempt_time.isoformat() if self.next_attempt_time else None,
            "state_transitions": [
                {
                    "from": from_state.value,
                    "to": to_state.value, 
                    "timestamp": timestamp.isoformat()
                }
                for from_state, to_state, timestamp in self.metrics.state_transitions
            ]
        }
    
    async def force_open(self):
        """Fuerza apertura del circuito (para testing/maintenance)"""
        await self._transition_to_open()
        logger.warning(f"Circuit breaker '{self.config.name}' forced open")
    
    async def force_closed(self):
        """Fuerza cierre del circuito (para recovery manual)"""
        await self._transition_to_closed()
        logger.info(f"Circuit breaker '{self.config.name}' forced closed")
    
    async def reset(self):
        """Resetea completamente el circuit breaker"""
        async with self._lock:
            self.state = CircuitState.CLOSED
            self.failure_count = 0
            self.success_count = 0
            self.half_open_call_count = 0
            self.last_failure_time = None
            self.next_attempt_time = None
            self.current_timeout = self.config.timeout
            self.metrics = CircuitBreakerMetrics(self.config.sliding_window_size)
        
        logger.info(f"Circuit breaker '{self.config.name}' reset")


class CircuitBreakerOpenException(Exception):
    """Excepción lanzada cuando el circuit breaker está abierto"""
    pass


class CircuitBreakerManager:
    """Administrador de múltiples circuit breakers"""
    
    def __init__(self):
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
    
    def get_circuit_breaker(
        self, 
        name: str, 
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        **kwargs
    ) -> CircuitBreaker:
        """Obtiene o crea un circuit breaker"""
        
        if name not in self.circuit_breakers:
            config = CircuitBreakerConfig(
                name=name,
                failure_threshold=failure_threshold,
                recovery_timeout=recovery_timeout,
                **kwargs
            )
            self.circuit_breakers[name] = CircuitBreaker(config)
        
        return self.circuit_breakers[name]
    
    def get_all_metrics(self) -> Dict[str, Any]:
        """Obtiene métricas de todos los circuit breakers"""
        return {
            name: cb.get_metrics()
            for name, cb in self.circuit_breakers.items()
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Realiza health check de todos los circuit breakers"""
        health_status = {}
        
        for name, cb in self.circuit_breakers.items():
            health_status[name] = {
                "healthy": cb.state == CircuitState.CLOSED,
                "state": cb.state.value,
                "failure_rate": cb.metrics.get_failure_rate()
            }
        
        overall_health = all(
            status["healthy"] 
            for status in health_status.values()
        )
        
        return {
            "overall_healthy": overall_health,
            "circuit_breakers": health_status
        }