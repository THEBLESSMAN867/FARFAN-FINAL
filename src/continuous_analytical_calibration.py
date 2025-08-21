"""
Módulo de Calibración Analítica Continua para el sistema PDT.
Integra outputs de AdaptiveScoringEngine e IntelligentRecommendationEngine
para recalibrar dinámicamente la lógica analítica central.
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import json
import logging
# import numpy as np  # Avoided for standalone operation

def mean(values):
    """Simple mean calculation"""
    return sum(values) / len(values) if values else 0

def std(values):
    """Simple standard deviation calculation"""
    if not values:
        return 0
    m = mean(values)
    variance = sum((x - m) ** 2 for x in values) / len(values)
    return variance ** 0.5
from pathlib import Path
import threading
from abc import ABC, abstractmethod

from .adaptive_scoring_engine import AdaptiveScoringEngine, FeedbackOutput
from .intelligent_recommendation_engine import IntelligentRecommendationEngine, RecommendationOutput

logger = logging.getLogger(__name__)

# Try to import scoring controller for integration
try:
    from .pdt_scoring_controller import PDTScoringController
    SCORING_CONTROLLER_AVAILABLE = True
except ImportError:
    SCORING_CONTROLLER_AVAILABLE = False


@dataclass
class CalibrationParameters:
    """Parámetros dinámicos de calibración del sistema"""
    criteria_weights: Dict[str, float]
    threshold_adjustments: Dict[str, float] 
    sufficiency_rules: Dict[str, Dict[str, Any]]
    dimension_importance_distribution: Dict[str, float]
    feature_scaling_factors: Dict[str, float]
    bias_correction_factors: Dict[str, float]
    last_updated: datetime
    calibration_version: str


@dataclass
class CalibrationEvent:
    """Evento de calibración del sistema"""
    timestamp: datetime
    trigger_type: str  # 'feedback_integration', 'performance_degradation', 'scheduled'
    parameters_changed: List[str]
    impact_metrics: Dict[str, float]
    calibration_source: str


class CalibrationRepository:
    """Repositorio de parámetros activos de calibración"""
    
    def __init__(self, storage_path: str = "data/calibration"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.current_parameters = self._load_current_parameters()
        self.calibration_history = []
        self._lock = threading.Lock()
    
    def get_current_parameters(self) -> CalibrationParameters:
        """Obtiene los parámetros de calibración actuales"""
        with self._lock:
            return self.current_parameters
    
    def update_parameters(
        self, 
        updates: Dict[str, Any], 
        source: str,
        impact_metrics: Dict[str, float]
    ) -> CalibrationEvent:
        """Actualiza parámetros de calibración"""
        
        with self._lock:
            # Crear evento de calibración
            event = CalibrationEvent(
                timestamp=datetime.now(),
                trigger_type=source,
                parameters_changed=list(updates.keys()),
                impact_metrics=impact_metrics,
                calibration_source=source
            )
            
            # Actualizar parámetros
            for param_name, new_value in updates.items():
                if hasattr(self.current_parameters, param_name):
                    setattr(self.current_parameters, param_name, new_value)
            
            # Actualizar metadatos
            self.current_parameters.last_updated = datetime.now()
            self.current_parameters.calibration_version = f"v{len(self.calibration_history) + 1}"
            
            # Almacenar evento
            self.calibration_history.append(event)
            
            # Persistir cambios
            self._save_current_parameters()
            
            logger.info(f"Parameters updated: {list(updates.keys())} from {source}")
            
            return event
    
    def _load_current_parameters(self) -> CalibrationParameters:
        """Carga parámetros desde almacenamiento persistente"""
        
        params_file = self.storage_path / "current_parameters.json"
        
        if params_file.exists():
            try:
                with open(params_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                return CalibrationParameters(
                    criteria_weights=data.get('criteria_weights', self._get_default_criteria_weights()),
                    threshold_adjustments=data.get('threshold_adjustments', {}),
                    sufficiency_rules=data.get('sufficiency_rules', self._get_default_sufficiency_rules()),
                    dimension_importance_distribution=data.get(
                        'dimension_importance_distribution', 
                        self._get_default_dimension_distribution()
                    ),
                    feature_scaling_factors=data.get('feature_scaling_factors', {}),
                    bias_correction_factors=data.get('bias_correction_factors', {}),
                    last_updated=datetime.fromisoformat(data.get('last_updated', datetime.now().isoformat())),
                    calibration_version=data.get('calibration_version', 'v1')
                )
            except Exception as e:
                logger.warning(f"Could not load parameters, using defaults: {e}")
        
        return self._create_default_parameters()
    
    def _save_current_parameters(self) -> None:
        """Guarda parámetros actuales en almacenamiento persistente"""
        
        params_file = self.storage_path / "current_parameters.json"
        
        try:
            data = {
                'criteria_weights': self.current_parameters.criteria_weights,
                'threshold_adjustments': self.current_parameters.threshold_adjustments,
                'sufficiency_rules': self.current_parameters.sufficiency_rules,
                'dimension_importance_distribution': self.current_parameters.dimension_importance_distribution,
                'feature_scaling_factors': self.current_parameters.feature_scaling_factors,
                'bias_correction_factors': self.current_parameters.bias_correction_factors,
                'last_updated': self.current_parameters.last_updated.isoformat(),
                'calibration_version': self.current_parameters.calibration_version
            }
            
            with open(params_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            logger.error(f"Could not save parameters: {e}")
    
    def _create_default_parameters(self) -> CalibrationParameters:
        """Crea parámetros por defecto"""
        
        return CalibrationParameters(
            criteria_weights=self._get_default_criteria_weights(),
            threshold_adjustments={},
            sufficiency_rules=self._get_default_sufficiency_rules(),
            dimension_importance_distribution=self._get_default_dimension_distribution(),
            feature_scaling_factors={},
            bias_correction_factors={},
            last_updated=datetime.now(),
            calibration_version="v1"
        )
    
    def _get_default_criteria_weights(self) -> Dict[str, float]:
        """Obtiene pesos por defecto de criterios"""
        return {
            'coherence_logic': 0.25,
            'evidence_quality': 0.2,
            'content_completeness': 0.2,
            'institutional_viability': 0.15,
            'methodological_rigor': 0.1,
            'territorial_adequacy': 0.1
        }
    
    def _get_default_sufficiency_rules(self) -> Dict[str, Dict[str, Any]]:
        """Obtiene reglas por defecto de suficiencia"""
        return {
            'minimum_evidence_threshold': {'value': 0.6, 'strict': False},
            'coherence_requirement': {'value': 0.7, 'strict': True},
            'completeness_threshold': {'value': 0.65, 'strict': False},
            'quality_gate': {'value': 0.75, 'strict': True}
        }
    
    def _get_default_dimension_distribution(self) -> Dict[str, float]:
        """Obtiene distribución por defecto de importancia dimensional"""
        return {
            'DE1': 0.3,  # Lógica de intervención
            'DE2': 0.25, # Cobertura cadena de valor
            'DE3': 0.25, # Recursos e implementación
            'DE4': 0.2   # Evaluación integral
        }


class CalibrationStrategy(ABC):
    """Estrategia abstracta de calibración"""
    
    @abstractmethod
    def apply_calibration(
        self, 
        current_params: CalibrationParameters,
        feedback_output: FeedbackOutput,
        recommendation_output: RecommendationOutput
    ) -> Dict[str, Any]:
        """Aplica estrategia de calibración específica"""
        pass
    
    @abstractmethod
    def get_strategy_name(self) -> str:
        """Obtiene nombre de la estrategia"""
        pass


class CriteriaWeightCalibration(CalibrationStrategy):
    """Estrategia de calibración de pesos de criterios"""
    
    def apply_calibration(
        self,
        current_params: CalibrationParameters,
        feedback_output: FeedbackOutput,
        recommendation_output: RecommendationOutput
    ) -> Dict[str, Any]:
        """Ajusta pesos de criterios basado en importancia de características"""
        
        new_weights = current_params.criteria_weights.copy()
        
        # Usar feature_importance del AdaptiveScoringEngine
        feature_importance = feedback_output.feature_importance
        
        # Mapear características a criterios
        feature_to_criteria_map = {
            'semantic_coherence': 'coherence_logic',
            'evidence_quality': 'evidence_quality', 
            'productos_coverage': 'content_completeness',
            'institutional_capacity': 'institutional_viability',
            'technical_vocabulary_ratio': 'methodological_rigor',
            'territorial_scope': 'territorial_adequacy'
        }
        
        # Ajustar pesos basado en importancia
        adjustment_factor = 0.1  # Factor de ajuste conservador
        
        for feature, importance in feature_importance.items():
            if feature in feature_to_criteria_map:
                criterion = feature_to_criteria_map[feature]
                if criterion in new_weights:
                    # Ajuste proporcional a la importancia
                    adjustment = (importance - 0.5) * adjustment_factor  # Centrado en 0.5
                    new_weights[criterion] = max(0.05, min(0.4, new_weights[criterion] + adjustment))
        
        # Renormalizar pesos para que sumen 1.0
        total_weight = sum(new_weights.values())
        if total_weight > 0:
            new_weights = {k: v / total_weight for k, v in new_weights.items()}
        
        return {'criteria_weights': new_weights}
    
    def get_strategy_name(self) -> str:
        return "criteria_weight_calibration"


class ThresholdCalibration(CalibrationStrategy):
    """Estrategia de calibración de umbrales"""
    
    def apply_calibration(
        self,
        current_params: CalibrationParameters,
        feedback_output: FeedbackOutput,
        recommendation_output: RecommendationOutput
    ) -> Dict[str, Any]:
        """Ajusta umbrales basado en brechas de rendimiento"""
        
        new_thresholds = current_params.threshold_adjustments.copy()
        
        # Usar performance_gaps del IntelligentRecommendationEngine
        performance_gaps = recommendation_output.performance_gaps
        
        # Ajustar umbrales basado en brechas sistemáticas
        threshold_adjustment_factor = 0.05
        
        for scope, gap in performance_gaps.items():
            if abs(gap) > 0.15:  # Solo ajustar brechas significativas
                # Sobrepredicción -> incrementar umbrales (más restrictivo)
                # Subpredicción -> reducir umbrales (más permisivo)
                adjustment = gap * threshold_adjustment_factor
                
                threshold_key = f"{scope}_threshold"
                current_adjustment = new_thresholds.get(threshold_key, 0.0)
                new_thresholds[threshold_key] = current_adjustment + adjustment
                
                # Limitar ajustes para evitar deriva excesiva
                new_thresholds[threshold_key] = max(-0.2, min(0.2, new_thresholds[threshold_key]))
        
        return {'threshold_adjustments': new_thresholds}
    
    def get_strategy_name(self) -> str:
        return "threshold_calibration"


class SufficiencyRulesCalibration(CalibrationStrategy):
    """Estrategia de calibración de reglas de suficiencia"""
    
    def apply_calibration(
        self,
        current_params: CalibrationParameters,
        feedback_output: FeedbackOutput,
        recommendation_output: RecommendationOutput
    ) -> Dict[str, Any]:
        """Ajusta reglas de suficiencia basado en recomendaciones"""
        
        new_rules = current_params.sufficiency_rules.copy()
        
        # Analizar recomendaciones para identificar ajustes necesarios
        recommendations = recommendation_output.recommendations
        
        for recommendation in recommendations:
            if recommendation.confidence_score >= 0.8:  # Solo recomendaciones de alta confianza
                
                if 'evidence' in recommendation.recommendation_text.lower():
                    # Ajustar umbrales de evidencia
                    if 'strengthen' in recommendation.recommendation_text.lower():
                        new_rules['minimum_evidence_threshold']['value'] = min(
                            0.8, new_rules['minimum_evidence_threshold']['value'] + 0.05
                        )
                    elif 'relax' in recommendation.recommendation_text.lower():
                        new_rules['minimum_evidence_threshold']['value'] = max(
                            0.4, new_rules['minimum_evidence_threshold']['value'] - 0.05
                        )
                
                elif 'coherence' in recommendation.recommendation_text.lower():
                    # Ajustar requerimientos de coherencia
                    if 'tighten' in recommendation.recommendation_text.lower():
                        new_rules['coherence_requirement']['value'] = min(
                            0.85, new_rules['coherence_requirement']['value'] + 0.03
                        )
                    elif 'flexible' in recommendation.recommendation_text.lower():
                        new_rules['coherence_requirement']['value'] = max(
                            0.5, new_rules['coherence_requirement']['value'] - 0.03
                        )
        
        return {'sufficiency_rules': new_rules}
    
    def get_strategy_name(self) -> str:
        return "sufficiency_rules_calibration"


class DimensionImportanceCalibration(CalibrationStrategy):
    """Estrategia de calibración de importancia dimensional"""
    
    def apply_calibration(
        self,
        current_params: CalibrationParameters,
        feedback_output: FeedbackOutput,
        recommendation_output: RecommendationOutput
    ) -> Dict[str, Any]:
        """Ajusta distribución de importancia entre dimensiones"""
        
        new_distribution = current_params.dimension_importance_distribution.copy()
        
        # Analizar brechas por dimensión
        dimension_gaps = {
            k.split(':')[1]: v for k, v in recommendation_output.performance_gaps.items() 
            if k.startswith('dimension:')
        }
        
        # Ajustar importancia basado en consistencia predictiva
        adjustment_factor = 0.02
        
        for dimension, gap in dimension_gaps.items():
            if dimension in new_distribution:
                current_importance = new_distribution[dimension]
                
                # Si hay alta brecha, reducir importancia relativa para balancear
                if abs(gap) > 0.2:
                    adjustment = -abs(gap) * adjustment_factor
                    new_distribution[dimension] = max(0.1, min(0.4, current_importance + adjustment))
        
        # Renormalizar distribución
        total_importance = sum(new_distribution.values())
        if total_importance > 0:
            new_distribution = {k: v / total_importance for k, v in new_distribution.items()}
        
        return {'dimension_importance_distribution': new_distribution}
    
    def get_strategy_name(self) -> str:
        return "dimension_importance_calibration"


class BiasCorrection(CalibrationStrategy):
    """Estrategia de corrección de sesgos sistemáticos"""
    
    def apply_calibration(
        self,
        current_params: CalibrationParameters,
        feedback_output: FeedbackOutput,
        recommendation_output: RecommendationOutput
    ) -> Dict[str, Any]:
        """Aplica correcciones de sesgo sistemático"""
        
        new_bias_factors = current_params.bias_correction_factors.copy()
        
        # Detectar sesgos sistemáticos
        performance_gaps = recommendation_output.performance_gaps
        gap_analysis = recommendation_output.gap_analysis_summary
        
        # Sesgo optimista/pesimista global
        systematic_bias = gap_analysis.get('systematic_bias_indicator', 'balanced')
        
        if systematic_bias == 'optimistic':
            # Aplicar corrección conservadora
            new_bias_factors['global_optimism_correction'] = current_params.bias_correction_factors.get(
                'global_optimism_correction', 0.0
            ) + 0.02
            
        elif systematic_bias == 'pessimistic':
            # Aplicar corrección optimista
            new_bias_factors['global_pessimism_correction'] = current_params.bias_correction_factors.get(
                'global_pessimism_correction', 0.0
            ) + 0.02
        
        # Limitar correcciones para evitar sobrecorrección
        for key in new_bias_factors:
            new_bias_factors[key] = max(-0.1, min(0.1, new_bias_factors[key]))
        
        return {'bias_correction_factors': new_bias_factors}
    
    def get_strategy_name(self) -> str:
        return "bias_correction"


class ContinuousAnalyticalCalibration:
    """
    Módulo principal de Calibración Analítica Continua.
    Integra outputs de retroalimentación para recalibrar el sistema.
    """
    
    def __init__(self, repository_path: str = "data/calibration"):
        self.repository = CalibrationRepository(repository_path)
        self.strategies = [
            CriteriaWeightCalibration(),
            ThresholdCalibration(),
            SufficiencyRulesCalibration(),
            DimensionImportanceCalibration(),
            BiasCorrection()
        ]
        self.calibration_events = []
        
        # Integración con controlador autoritativo si está disponible
        if SCORING_CONTROLLER_AVAILABLE:
            self.scoring_controller = PDTScoringController()
            logger.info("ContinuousAnalyticalCalibration integrated with PDTScoringController")
        else:
            self.scoring_controller = None
            logger.warning("PDTScoringController not available for calibration integration")
        
    def integrate_feedback_outputs(
        self,
        feedback_output: FeedbackOutput,
        recommendation_output: RecommendationOutput,
        trigger_type: str = "feedback_integration"
    ) -> List[CalibrationEvent]:
        """
        Integra outputs de retroalimentación para recalibrar el sistema.
        
        Args:
            feedback_output: Output del AdaptiveScoringEngine
            recommendation_output: Output del IntelligentRecommendationEngine
            trigger_type: Tipo de disparador de calibración
            
        Returns:
            Lista de eventos de calibración aplicados
        """
        
        calibration_events = []
        current_params = self.repository.get_current_parameters()
        
        # Aplicar cada estrategia de calibración
        for strategy in self.strategies:
            try:
                # Obtener ajustes de la estrategia
                parameter_updates = strategy.apply_calibration(
                    current_params, 
                    feedback_output, 
                    recommendation_output
                )
                
                if parameter_updates:
                    # Calcular métricas de impacto esperado
                    impact_metrics = self._calculate_impact_metrics(
                        parameter_updates, 
                        recommendation_output.performance_gaps
                    )
                    
                    # Aplicar actualización
                    event = self.repository.update_parameters(
                        parameter_updates,
                        f"{trigger_type}_{strategy.get_strategy_name()}",
                        impact_metrics
                    )
                    
                    calibration_events.append(event)
                    
                    logger.info(f"Applied {strategy.get_strategy_name()} calibration")
            
            except Exception as e:
                logger.error(f"Error applying {strategy.get_strategy_name()}: {e}")
        
        # Almacenar eventos
        self.calibration_events.extend(calibration_events)
        
        logger.info(f"Completed calibration cycle with {len(calibration_events)} updates")
        
        return calibration_events
    
    def get_active_parameters(self) -> CalibrationParameters:
        """Obtiene parámetros activos para el sistema de evaluación"""
        return self.repository.get_current_parameters()
    
    def assess_calibration_effectiveness(
        self, 
        time_window_days: int = 30
    ) -> Dict[str, Any]:
        """Evalúa la efectividad de las calibraciones recientes"""
        
        cutoff_date = datetime.now() - timedelta(days=time_window_days)
        recent_events = [
            event for event in self.calibration_events 
            if event.timestamp > cutoff_date
        ]
        
        if not recent_events:
            return {'status': 'no_recent_calibrations'}
        
        # Analizar impactos
        total_impact = 0.0
        strategy_impacts = {}
        
        for event in recent_events:
            event_impact = sum(event.impact_metrics.values())
            total_impact += event_impact
            
            strategy = event.calibration_source.split('_')[-1]  # Extraer nombre de estrategia
            strategy_impacts[strategy] = strategy_impacts.get(strategy, 0) + event_impact
        
        # Calcular tendencias
        parameter_drift = self._calculate_parameter_drift(recent_events)
        
        return {
            'status': 'calibrated',
            'recent_events_count': len(recent_events),
            'total_impact_score': total_impact,
            'strategy_effectiveness': strategy_impacts,
            'parameter_drift_metrics': parameter_drift,
            'calibration_frequency': len(recent_events) / time_window_days,
            'last_calibration': recent_events[-1].timestamp.isoformat() if recent_events else None
        }
    
    def force_recalibration(
        self, 
        performance_data: Dict[str, Any],
        reason: str = "manual_override"
    ) -> List[CalibrationEvent]:
        """Fuerza una recalibración basada en datos de rendimiento externos"""
        
        # Crear outputs sintéticos para disparar calibración
        synthetic_feedback = FeedbackOutput(
            predicted_scores=performance_data.get('predicted_scores', {}),
            feature_importance=performance_data.get('feature_importance', {}),
            timestamp=datetime.now(),
            model_version="forced_calibration",
            confidence_metrics={}
        )
        
        synthetic_recommendations = RecommendationOutput(
            performance_gaps=performance_data.get('performance_gaps', {}),
            recommendations=[],
            gap_analysis_summary=performance_data.get('gap_analysis', {}),
            calibration_insights={},
            timestamp=datetime.now(),
            engine_version="forced_calibration"
        )
        
        return self.integrate_feedback_outputs(
            synthetic_feedback,
            synthetic_recommendations,
            f"forced_recalibration_{reason}"
        )
    
    def export_calibration_configuration(self, output_path: str) -> None:
        """Exporta configuración actual de calibración"""
        
        config = {
            'current_parameters': asdict(self.repository.get_current_parameters()),
            'calibration_history': [asdict(event) for event in self.calibration_events[-50:]],
            'effectiveness_assessment': self.assess_calibration_effectiveness(),
            'export_timestamp': datetime.now().isoformat(),
            'strategy_names': [strategy.get_strategy_name() for strategy in self.strategies]
        }
        
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"Calibration configuration exported to {output_path}")
    
    def _calculate_impact_metrics(
        self, 
        parameter_updates: Dict[str, Any], 
        performance_gaps: Dict[str, float]
    ) -> Dict[str, float]:
        """Calcula métricas de impacto esperado de los cambios"""
        
        # Estimar impacto basado en magnitud de cambios y brechas
        impact_metrics = {}
        
        for param_name, new_value in parameter_updates.items():
            if param_name == 'criteria_weights':
                # Impacto basado en cambios de pesos
                impact = std(list(new_value.values())) if new_value else 0.0
                impact_metrics['criteria_weight_impact'] = min(1.0, impact * 2)
                
            elif param_name == 'threshold_adjustments':
                # Impacto basado en magnitud de ajustes
                impact = mean([abs(v) for v in new_value.values()]) if new_value else 0.0
                impact_metrics['threshold_impact'] = min(1.0, impact * 5)
                
            elif param_name == 'dimension_importance_distribution':
                # Impacto basado en redistribución
                impact = sum((v - mean(list(new_value.values())))**2 for v in new_value.values()) / len(new_value) if new_value else 0.0
                impact_metrics['dimension_balance_impact'] = min(1.0, impact * 3)
        
        # Impacto general estimado
        total_gap_magnitude = mean([abs(gap) for gap in performance_gaps.values()])
        impact_metrics['expected_gap_reduction'] = min(0.5, total_gap_magnitude * 0.3)
        
        return impact_metrics
    
    def _calculate_parameter_drift(self, events: List[CalibrationEvent]) -> Dict[str, float]:
        """Calcula métricas de deriva de parámetros"""
        
        if len(events) < 2:
            return {'insufficient_data': True}
        
        # Agrupar cambios por tipo de parámetro
        parameter_changes = {}
        
        for event in events:
            for param in event.parameters_changed:
                if param not in parameter_changes:
                    parameter_changes[param] = []
                parameter_changes[param].append(event.timestamp)
        
        # Calcular frecuencias de cambio
        drift_metrics = {}
        
        for param, timestamps in parameter_changes.items():
            if len(timestamps) > 1:
                # Calcular intervalos entre cambios
                intervals = []
                for i in range(1, len(timestamps)):
                    interval = (timestamps[i] - timestamps[i-1]).total_seconds() / 3600  # horas
                    intervals.append(interval)
                
                drift_metrics[f'{param}_change_frequency'] = len(timestamps) / len(events)
                drift_metrics[f'{param}_avg_interval_hours'] = mean(intervals) if intervals else 0
        
        return drift_metrics