"""
Patrón Strangler Fig para migración gradual sin corrupción del sistema existente
usando anti-corruption layers y feature toggles
"""

import asyncio
import json
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, field
import logging
from abc import ABC, abstractmethod
import hashlib
import uuid

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class MigrationPhase(str, Enum):
    """Fases de migración usando patrón Strangler"""
    NOT_STARTED = "not_started"
    SHADOW_MODE = "shadow_mode"      # Ejecutar en paralelo sin impacto
    CANARY = "canary"               # % pequeño de tráfico real
    RAMPING_UP = "ramping_up"       # Incrementar % gradualmente  
    ACTIVE = "active"               # Sistema nuevo maneja mayoría
    LEGACY_DEPRECATED = "legacy_deprecated" # Preparar eliminación legacy
    COMPLETED = "completed"         # Migración completa


class FeatureToggle(BaseModel):
    """Configuración de feature toggle"""
    name: str
    enabled: bool = False
    percentage: float = 0.0  # Porcentaje de tráfico (0-100)
    conditions: Dict[str, Any] = Field(default_factory=dict)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MigrationConfig(BaseModel):
    """Configuración de migración para un componente"""
    component_name: str
    current_phase: MigrationPhase = MigrationPhase.NOT_STARTED
    traffic_percentage: float = 0.0
    rollback_criteria: Dict[str, Any] = Field(default_factory=dict)
    success_criteria: Dict[str, Any] = Field(default_factory=dict)
    feature_toggles: Dict[str, FeatureToggle] = Field(default_factory=dict)
    
    # Anti-corruption layer config
    enable_input_translation: bool = True
    enable_output_translation: bool = True
    enable_monitoring: bool = True
    enable_comparison: bool = True  # Comparar resultados legacy vs nuevo


class MigrationMetrics(BaseModel):
    """Métricas de migración y comparación"""
    requests_processed: int = 0
    legacy_requests: int = 0
    new_requests: int = 0
    shadow_requests: int = 0
    
    # Métricas de rendimiento
    legacy_avg_latency: float = 0.0
    new_avg_latency: float = 0.0
    legacy_success_rate: float = 0.0
    new_success_rate: float = 0.0
    
    # Métricas de comparación
    output_matches: int = 0
    output_mismatches: int = 0
    compatibility_score: float = 0.0
    
    # Errores y problemas
    legacy_errors: int = 0
    new_errors: int = 0
    translation_errors: int = 0


class LegacyInterface(ABC):
    """Interfaz abstracta para sistemas legacy"""
    
    @abstractmethod
    async def process_request(self, request: Any) -> Any:
        """Procesa request usando sistema legacy"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Verifica salud del sistema legacy"""
        pass


class NewInterface(ABC):
    """Interfaz abstracta para nuevo sistema"""
    
    @abstractmethod
    async def process_request(self, request: Any) -> Any:
        """Procesa request usando nuevo sistema"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Verifica salud del nuevo sistema"""
        pass


class AntiCorruptionLayer:
    """Capa anti-corrupción para traducción entre sistemas"""
    
    def __init__(self, component_name: str):
        self.component_name = component_name
        self.input_translators: Dict[str, Callable] = {}
        self.output_translators: Dict[str, Callable] = {}
        self.validation_rules: Dict[str, Callable] = {}
        
    def register_input_translator(self, request_type: str, translator: Callable):
        """Registra traductor de entrada legacy -> nuevo"""
        self.input_translators[request_type] = translator
        
    def register_output_translator(self, request_type: str, translator: Callable):
        """Registra traductor de salida nuevo -> legacy"""
        self.output_translators[request_type] = translator
        
    def register_validator(self, request_type: str, validator: Callable):
        """Registra validador de compatibilidad"""
        self.validation_rules[request_type] = validator
    
    async def translate_input(self, request: Any, request_type: str) -> Any:
        """Traduce request de formato legacy a nuevo"""
        if request_type in self.input_translators:
            try:
                return await self.input_translators[request_type](request)
            except Exception as e:
                logger.error(f"Input translation failed for {request_type}: {e}")
                raise
        return request
    
    async def translate_output(self, response: Any, request_type: str) -> Any:
        """Traduce response de formato nuevo a legacy"""
        if request_type in self.output_translators:
            try:
                return await self.output_translators[request_type](response)
            except Exception as e:
                logger.error(f"Output translation failed for {request_type}: {e}")
                raise
        return response
    
    async def validate_compatibility(self, legacy_result: Any, new_result: Any, request_type: str) -> bool:
        """Valida compatibilidad entre resultados legacy y nuevos"""
        if request_type in self.validation_rules:
            try:
                return await self.validation_rules[request_type](legacy_result, new_result)
            except Exception as e:
                logger.error(f"Validation failed for {request_type}: {e}")
                return False
        
        # Validación básica por defecto
        return self._basic_compatibility_check(legacy_result, new_result)
    
    def _basic_compatibility_check(self, legacy_result: Any, new_result: Any) -> bool:
        """Verificación básica de compatibilidad"""
        try:
            # Para diccionarios, verificar claves principales
            if isinstance(legacy_result, dict) and isinstance(new_result, dict):
                legacy_keys = set(legacy_result.keys())
                new_keys = set(new_result.keys())
                key_overlap = len(legacy_keys.intersection(new_keys))
                key_union = len(legacy_keys.union(new_keys))
                return key_overlap / key_union >= 0.8 if key_union > 0 else True
            
            # Para otros tipos, conversión básica a string y comparación
            return str(legacy_result) == str(new_result)
            
        except:
            return False


class StranglerFacade:
    """
    Fachada que implementa el patrón Strangler Fig para migración gradual
    con capacidades de anti-corruption y feature toggles
    """
    
    def __init__(self, component_name: str, telemetry_collector=None):
        self.component_name = component_name
        self.config = MigrationConfig(component_name=component_name)
        self.metrics = MigrationMetrics()
        self.telemetry = telemetry_collector
        
        # Interfaces
        self.legacy_interface: Optional[LegacyInterface] = None
        self.new_interface: Optional[NewInterface] = None
        
        # Anti-corruption layer
        self.acl = AntiCorruptionLayer(component_name)
        
        # Feature toggles
        self.feature_toggles: Dict[str, FeatureToggle] = {}
        
        # Historiales para análisis
        self._request_history: List[Dict[str, Any]] = []
        self._comparison_history: List[Dict[str, Any]] = []
        
        # Estado interno
        self._last_health_check = datetime.now()
        self._health_check_interval = timedelta(minutes=5)
    
    def set_legacy_interface(self, interface: LegacyInterface):
        """Configura interfaz del sistema legacy"""
        self.legacy_interface = interface
        logger.info(f"Legacy interface set for {self.component_name}")
    
    def set_new_interface(self, interface: NewInterface):
        """Configura interfaz del nuevo sistema"""
        self.new_interface = interface
        logger.info(f"New interface set for {self.component_name}")
    
    def configure_migration(self, config: MigrationConfig):
        """Actualiza configuración de migración"""
        old_phase = self.config.current_phase
        self.config = config
        
        if old_phase != config.current_phase:
            logger.info(f"Migration phase changed: {old_phase} -> {config.current_phase}")
            if self.telemetry:
                asyncio.create_task(
                    self.telemetry.record_migration_phase_change(
                        self.component_name, old_phase.value, config.current_phase.value
                    )
                )
    
    def add_feature_toggle(self, toggle: FeatureToggle):
        """Añade o actualiza feature toggle"""
        self.feature_toggles[toggle.name] = toggle
        self.config.feature_toggles[toggle.name] = toggle
        logger.info(f"Feature toggle '{toggle.name}' configured: {toggle.enabled} ({toggle.percentage}%)")
    
    def is_feature_enabled(self, feature_name: str, context: Dict[str, Any] = None) -> bool:
        """Verifica si una feature está habilitada para el contexto dado"""
        if feature_name not in self.feature_toggles:
            return False
        
        toggle = self.feature_toggles[feature_name]
        
        # Verificar si está globalmente habilitada
        if not toggle.enabled:
            return False
        
        # Verificar fechas
        now = datetime.now()
        if toggle.start_date and now < toggle.start_date:
            return False
        if toggle.end_date and now > toggle.end_date:
            return False
        
        # Verificar porcentaje (usando hash determinístico)
        if toggle.percentage < 100.0:
            context_key = str(context) if context else "default"
            hash_value = int(hashlib.md5(context_key.encode()).hexdigest()[:8], 16)
            percentage_threshold = (hash_value % 100) / 100.0
            if percentage_threshold >= (toggle.percentage / 100.0):
                return False
        
        # Verificar condiciones adicionales
        if toggle.conditions and context:
            for condition_key, expected_value in toggle.conditions.items():
                if context.get(condition_key) != expected_value:
                    return False
        
        return True
    
    async def process_request(self, request: Any, request_type: str = "default", context: Dict[str, Any] = None) -> Any:
        """
        Procesa request usando la estrategia de migración configurada
        
        Args:
            request: Request a procesar
            request_type: Tipo de request para traducción
            context: Contexto para feature toggles
        
        Returns:
            Response procesado
        """
        request_id = str(uuid.uuid4())[:8]
        start_time = datetime.now()
        
        try:
            # Determinar qué sistema usar
            use_new_system = await self._should_use_new_system(context)
            
            if self.config.current_phase == MigrationPhase.SHADOW_MODE:
                # En shadow mode, siempre usar legacy pero ejecutar nuevo en paralelo
                return await self._process_shadow_mode(request, request_type, request_id, context)
            
            elif use_new_system:
                # Usar nuevo sistema
                return await self._process_with_new_system(request, request_type, request_id, context)
            
            else:
                # Usar sistema legacy
                return await self._process_with_legacy_system(request, request_type, request_id, context)
        
        except Exception as e:
            logger.error(f"Error processing request {request_id}: {e}")
            
            # En caso de error, fallback a legacy si es posible
            if use_new_system and self.legacy_interface:
                logger.info(f"Falling back to legacy system for request {request_id}")
                return await self._process_with_legacy_system(request, request_type, request_id, context, fallback=True)
            
            raise e
        
        finally:
            # Registrar métricas
            processing_time = (datetime.now() - start_time).total_seconds()
            self._record_request_metrics(request_id, processing_time)
    
    async def _should_use_new_system(self, context: Dict[str, Any] = None) -> bool:
        """Determina si debe usar el nuevo sistema basado en configuración"""
        
        # Verificar feature toggle global
        if not self.is_feature_enabled("use_new_system", context):
            return False
        
        # Verificar fase de migración
        if self.config.current_phase in [MigrationPhase.NOT_STARTED, MigrationPhase.SHADOW_MODE]:
            return False
        
        if self.config.current_phase == MigrationPhase.COMPLETED:
            return True
        
        # Verificar porcentaje de tráfico
        if self.config.traffic_percentage <= 0:
            return False
        
        if self.config.traffic_percentage >= 100:
            return True
        
        # Usar hash determinístico para decisión de porcentaje
        context_key = str(context) if context else str(datetime.now().minute)
        hash_value = int(hashlib.md5(context_key.encode()).hexdigest()[:8], 16)
        percentage_threshold = (hash_value % 100) / 100.0
        
        return percentage_threshold < (self.config.traffic_percentage / 100.0)
    
    async def _process_shadow_mode(self, request: Any, request_type: str, request_id: str, context: Dict[str, Any]) -> Any:
        """Procesa request en shadow mode (legacy + nuevo en paralelo sin impacto)"""
        
        # Siempre usar legacy para la respuesta
        legacy_result = await self._execute_legacy(request, request_type, request_id)
        
        # Ejecutar nuevo sistema en paralelo (sin esperar resultado)
        if self.new_interface:
            asyncio.create_task(
                self._execute_shadow_request(request, request_type, request_id, legacy_result)
            )
        
        self.metrics.legacy_requests += 1
        self.metrics.shadow_requests += 1
        
        return legacy_result
    
    async def _execute_shadow_request(self, request: Any, request_type: str, request_id: str, legacy_result: Any):
        """Ejecuta request en shadow mode y compara resultados"""
        try:
            # Traducir request si es necesario
            translated_request = await self.acl.translate_input(request, request_type)
            
            # Ejecutar nuevo sistema
            new_result = await self.new_interface.process_request(translated_request)
            
            # Traducir resultado back si es necesario
            if self.config.enable_output_translation:
                new_result = await self.acl.translate_output(new_result, request_type)
            
            # Comparar resultados
            if self.config.enable_comparison:
                is_compatible = await self.acl.validate_compatibility(legacy_result, new_result, request_type)
                
                if is_compatible:
                    self.metrics.output_matches += 1
                else:
                    self.metrics.output_mismatches += 1
                    logger.warning(f"Output mismatch in shadow mode for request {request_id}")
                
                # Actualizar score de compatibilidad
                total_comparisons = self.metrics.output_matches + self.metrics.output_mismatches
                self.metrics.compatibility_score = self.metrics.output_matches / total_comparisons if total_comparisons > 0 else 0.0
                
                # Almacenar para análisis
                self._comparison_history.append({
                    "request_id": request_id,
                    "timestamp": datetime.now(),
                    "compatible": is_compatible,
                    "request_type": request_type
                })
        
        except Exception as e:
            logger.error(f"Shadow execution failed for request {request_id}: {e}")
            self.metrics.new_errors += 1
    
    async def _process_with_new_system(self, request: Any, request_type: str, request_id: str, context: Dict[str, Any]) -> Any:
        """Procesa request usando el nuevo sistema"""
        
        if not self.new_interface:
            raise RuntimeError(f"New interface not configured for {self.component_name}")
        
        try:
            # Traducir request si es necesario
            if self.config.enable_input_translation:
                translated_request = await self.acl.translate_input(request, request_type)
            else:
                translated_request = request
            
            # Ejecutar nuevo sistema
            result = await self.new_interface.process_request(translated_request)
            
            # Traducir resultado back si es necesario
            if self.config.enable_output_translation:
                result = await self.acl.translate_output(result, request_type)
            
            self.metrics.new_requests += 1
            
            return result
        
        except Exception as e:
            self.metrics.new_errors += 1
            raise e
    
    async def _process_with_legacy_system(self, request: Any, request_type: str, request_id: str, context: Dict[str, Any], fallback: bool = False) -> Any:
        """Procesa request usando el sistema legacy"""
        
        if not self.legacy_interface:
            raise RuntimeError(f"Legacy interface not configured for {self.component_name}")
        
        try:
            result = await self._execute_legacy(request, request_type, request_id)
            
            if not fallback:
                self.metrics.legacy_requests += 1
            
            return result
        
        except Exception as e:
            self.metrics.legacy_errors += 1
            raise e
    
    async def _execute_legacy(self, request: Any, request_type: str, request_id: str) -> Any:
        """Ejecuta request en sistema legacy"""
        return await self.legacy_interface.process_request(request)
    
    def _record_request_metrics(self, request_id: str, processing_time: float):
        """Registra métricas de request"""
        self.metrics.requests_processed += 1
        
        # Almacenar historial
        self._request_history.append({
            "request_id": request_id,
            "timestamp": datetime.now(),
            "processing_time": processing_time,
            "phase": self.config.current_phase.value
        })
        
        # Mantener solo últimos 1000 requests
        if len(self._request_history) > 1000:
            self._request_history = self._request_history[-1000:]
    
    async def increment_traffic_percentage(self, increment: float) -> bool:
        """Incrementa gradualmente el porcentaje de tráfico al nuevo sistema"""
        
        current_percentage = self.config.traffic_percentage
        new_percentage = min(current_percentage + increment, 100.0)
        
        # Verificar criterios de éxito antes de incrementar
        if not await self._check_success_criteria():
            logger.warning("Success criteria not met, not incrementing traffic")
            return False
        
        # Verificar criterios de rollback
        if await self._check_rollback_criteria():
            logger.error("Rollback criteria triggered, not incrementing traffic")
            await self.rollback()
            return False
        
        self.config.traffic_percentage = new_percentage
        
        # Actualizar fase si es necesario
        if new_percentage >= 100.0 and self.config.current_phase != MigrationPhase.COMPLETED:
            self.config.current_phase = MigrationPhase.ACTIVE
        elif new_percentage > 0 and self.config.current_phase == MigrationPhase.SHADOW_MODE:
            self.config.current_phase = MigrationPhase.CANARY
        elif new_percentage > 50 and self.config.current_phase == MigrationPhase.CANARY:
            self.config.current_phase = MigrationPhase.RAMPING_UP
        
        logger.info(f"Incremented traffic to {new_percentage}% (phase: {self.config.current_phase.value})")
        
        if self.telemetry:
            await self.telemetry.record_traffic_percentage_change(
                self.component_name, current_percentage, new_percentage
            )
        
        return True
    
    async def _check_success_criteria(self) -> bool:
        """Verifica criterios de éxito configurados"""
        
        if not self.config.success_criteria:
            return True
        
        criteria = self.config.success_criteria
        
        # Verificar tasa de error mínima del nuevo sistema
        if "max_error_rate" in criteria:
            max_error_rate = criteria["max_error_rate"]
            total_new_requests = self.metrics.new_requests
            if total_new_requests > 0:
                current_error_rate = self.metrics.new_errors / total_new_requests
                if current_error_rate > max_error_rate:
                    logger.warning(f"Error rate too high: {current_error_rate} > {max_error_rate}")
                    return False
        
        # Verificar score de compatibilidad mínimo
        if "min_compatibility_score" in criteria:
            min_score = criteria["min_compatibility_score"]
            if self.metrics.compatibility_score < min_score:
                logger.warning(f"Compatibility score too low: {self.metrics.compatibility_score} < {min_score}")
                return False
        
        # Verificar latencia máxima
        if "max_latency_ratio" in criteria:
            max_ratio = criteria["max_latency_ratio"]
            if (self.metrics.new_avg_latency > 0 and self.metrics.legacy_avg_latency > 0):
                latency_ratio = self.metrics.new_avg_latency / self.metrics.legacy_avg_latency
                if latency_ratio > max_ratio:
                    logger.warning(f"Latency ratio too high: {latency_ratio} > {max_ratio}")
                    return False
        
        return True
    
    async def _check_rollback_criteria(self) -> bool:
        """Verifica si se deben activar criterios de rollback"""
        
        if not self.config.rollback_criteria:
            return False
        
        criteria = self.config.rollback_criteria
        
        # Verificar tasa de error crítica
        if "critical_error_rate" in criteria:
            critical_rate = criteria["critical_error_rate"]
            total_new_requests = self.metrics.new_requests
            if total_new_requests > 0:
                current_error_rate = self.metrics.new_errors / total_new_requests
                if current_error_rate > critical_rate:
                    logger.error(f"Critical error rate reached: {current_error_rate}")
                    return True
        
        # Verificar tiempo de inactividad
        if "max_downtime_minutes" in criteria:
            max_downtime = criteria["max_downtime_minutes"]
            if self.new_interface:
                try:
                    is_healthy = await self.new_interface.health_check()
                    if not is_healthy:
                        # TODO: Implementar tracking de downtime
                        pass
                except:
                    return True
        
        return False
    
    async def rollback(self, reason: str = "Manual rollback"):
        """Ejecuta rollback a sistema legacy"""
        
        old_percentage = self.config.traffic_percentage
        old_phase = self.config.current_phase
        
        self.config.traffic_percentage = 0.0
        
        # Determinar nueva fase
        if old_phase in [MigrationPhase.CANARY, MigrationPhase.RAMPING_UP, MigrationPhase.ACTIVE]:
            self.config.current_phase = MigrationPhase.SHADOW_MODE
        
        logger.error(f"Rolled back migration for {self.component_name}. Reason: {reason}")
        
        if self.telemetry:
            await self.telemetry.record_migration_rollback(
                self.component_name, old_phase.value, reason
            )
    
    def get_metrics(self) -> Dict[str, Any]:
        """Obtiene métricas detalladas de la migración"""
        
        # Calcular métricas derivadas
        total_requests = self.metrics.requests_processed
        error_rate_legacy = self.metrics.legacy_errors / max(self.metrics.legacy_requests, 1)
        error_rate_new = self.metrics.new_errors / max(self.metrics.new_requests, 1)
        
        return {
            "component_name": self.component_name,
            "current_phase": self.config.current_phase.value,
            "traffic_percentage": self.config.traffic_percentage,
            "metrics": {
                "total_requests": total_requests,
                "legacy_requests": self.metrics.legacy_requests,
                "new_requests": self.metrics.new_requests,
                "shadow_requests": self.metrics.shadow_requests,
                "legacy_error_rate": error_rate_legacy,
                "new_error_rate": error_rate_new,
                "compatibility_score": self.metrics.compatibility_score,
                "output_matches": self.metrics.output_matches,
                "output_mismatches": self.metrics.output_mismatches
            },
            "feature_toggles": {
                name: {
                    "enabled": toggle.enabled,
                    "percentage": toggle.percentage
                }
                for name, toggle in self.feature_toggles.items()
            }
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Realiza health check completo del sistema de migración"""
        
        now = datetime.now()
        health_status = {
            "overall_healthy": True,
            "component_name": self.component_name,
            "current_phase": self.config.current_phase.value,
            "systems": {},
            "issues": [],
            "last_check": now.isoformat()
        }
        
        # Verificar sistema legacy
        if self.legacy_interface:
            try:
                legacy_healthy = await self.legacy_interface.health_check()
                health_status["systems"]["legacy"] = {
                    "healthy": legacy_healthy,
                    "last_check": now.isoformat()
                }
                if not legacy_healthy:
                    health_status["overall_healthy"] = False
                    health_status["issues"].append("Legacy system unhealthy")
            except Exception as e:
                health_status["systems"]["legacy"] = {
                    "healthy": False,
                    "error": str(e)
                }
                health_status["overall_healthy"] = False
                health_status["issues"].append(f"Legacy health check failed: {e}")
        
        # Verificar nuevo sistema
        if self.new_interface:
            try:
                new_healthy = await self.new_interface.health_check()
                health_status["systems"]["new"] = {
                    "healthy": new_healthy,
                    "last_check": now.isoformat()
                }
                if not new_healthy and self.config.traffic_percentage > 0:
                    health_status["overall_healthy"] = False
                    health_status["issues"].append("New system unhealthy but receiving traffic")
            except Exception as e:
                health_status["systems"]["new"] = {
                    "healthy": False,
                    "error": str(e)
                }
                if self.config.traffic_percentage > 0:
                    health_status["overall_healthy"] = False
                    health_status["issues"].append(f"New system health check failed: {e}")
        
        return health_status