"""
Sistema de Orquestación Virtuosa para PDT Processing Engine

Implementa un diseño de cobertor sistémico que asegura:
- Contratos comunes y trazabilidad
- Gestión de backpressure y dependencias  
- Coreografía automática
- Patrones de estrangulamiento
- Análisis adaptativo en tiempo real
- Fiabilidad e idempotencia
- Observabilidad completa
"""

from .workflow_orchestrator import WorkflowOrchestrator
from .event_choreography import EventChoreography
from .circuit_breaker import CircuitBreaker
from .backpressure_manager import BackpressureManager
from .strangler_facade import StranglerFacade
from .adaptive_analyzer import AdaptiveAnalyzer
from .telemetry_collector import TelemetryCollector
from .contract_validator import ContractValidator
from .dependency_manager import DependencyManager
from .compensation_engine import CompensationEngine

__all__ = [
    'WorkflowOrchestrator',
    'EventChoreography', 
    'CircuitBreaker',
    'BackpressureManager',
    'StranglerFacade',
    'AdaptiveAnalyzer',
    'TelemetryCollector',
    'ContractValidator',
    'DependencyManager',
    'CompensationEngine'
]