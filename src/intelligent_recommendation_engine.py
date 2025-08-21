"""
Motor de Recomendaciones Inteligente para análisis de PDT.
Genera outputs estructurados para retroalimentación y calibración continua.
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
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
from enum import Enum

logger = logging.getLogger(__name__)


class RecommendationType(Enum):
    """Tipos de recomendaciones del sistema"""
    STRUCTURAL_IMPROVEMENT = "structural_improvement"
    CONTENT_ENHANCEMENT = "content_enhancement"
    EVIDENCE_STRENGTHENING = "evidence_strengthening"
    METHODOLOGICAL_ADJUSTMENT = "methodological_adjustment"
    COHERENCE_CORRECTION = "coherence_correction"


@dataclass
class Recommendation:
    """Estructura de una recomendación individual"""
    target_area: str
    recommendation_text: str
    confidence_score: float
    recommendation_type: RecommendationType
    priority_level: int  # 1=alta, 2=media, 3=baja
    implementation_effort: str  # bajo, medio, alto
    expected_impact: float  # 0.0-1.0


@dataclass
class RecommendationOutput:
    """Output estructurado para retroalimentación del sistema"""
    performance_gaps: Dict[str, float]
    recommendations: List[Recommendation]
    gap_analysis_summary: Dict[str, Any]
    calibration_insights: Dict[str, Any]
    timestamp: datetime
    engine_version: str


class IntelligentRecommendationEngine:
    """
    Motor de Recomendaciones Inteligente que genera outputs de retroalimentación
    para recalibración continua del sistema analítico.
    
    Integrado con PDTScoringController para análisis contextual profundo.
    """
    
    def __init__(self, engine_version: str = "1.0"):
        self.engine_version = engine_version
        self.recommendation_templates = self._initialize_recommendation_templates()
        self.gap_analysis_rules = self._initialize_gap_analysis_rules()
        self.calibration_patterns = {}
        self.recommendation_history = []
        
        # Integración con controlador autoritativo
        try:
            from .pdt_scoring_controller import PDTScoringController
            self.scoring_controller = PDTScoringController()
            logger.info("IntelligentRecommendationEngine integrated with PDTScoringController")
        except ImportError:
            logger.warning("PDTScoringController not available, using standalone mode")
            self.scoring_controller = None
        
    def generate_recommendation_output(
        self, 
        predicted_scores: Dict[str, float],
        actual_scores: Dict[str, float],
        pdt_analysis_context: Dict[str, Any]
    ) -> RecommendationOutput:
        """
        Genera output estructurado de recomendaciones para retroalimentación.
        
        Integrado con PDTScoringController para análisis contextual autoritativo.
        
        Args:
            predicted_scores: Puntuaciones predichas por AdaptiveScoringEngine
            actual_scores: Puntuaciones reales obtenidas
            pdt_analysis_context: Contexto del análisis PDT
            
        Returns:
            RecommendationOutput con performance_gaps y recommendations
        """
        
        # Enriquecer contexto con información autoritativa si está disponible
        enriched_context = self._enrich_context_with_authoritative_data(pdt_analysis_context)
        
        # Calcular brechas de rendimiento
        performance_gaps = self._calculate_performance_gaps(predicted_scores, actual_scores)
        
        # Generar recomendaciones con contexto enriquecido
        recommendations = self._generate_recommendations(
            performance_gaps, 
            enriched_context,
            predicted_scores,
            actual_scores
        )
        
        # Generar análisis de brechas con información autoritativa
        gap_analysis_summary = self._analyze_gap_patterns(performance_gaps, enriched_context)
        
        # Generar insights de calibración con contexto detallado
        calibration_insights = self._generate_calibration_insights(
            performance_gaps, 
            enriched_context
        )
        
        # Crear output estructurado
        recommendation_output = RecommendationOutput(
            performance_gaps=performance_gaps,
            recommendations=recommendations,
            gap_analysis_summary=gap_analysis_summary,
            calibration_insights=calibration_insights,
            timestamp=datetime.now(),
            engine_version=self.engine_version
        )
        
        # Almacenar para aprendizaje futuro
        self._store_recommendation_data(recommendation_output, enriched_context)
        
        logger.info(f"Generated {len(recommendations)} recommendations for {len(performance_gaps)} gaps")
        
        return recommendation_output
    
    def _calculate_performance_gaps(
        self, 
        predicted_scores: Dict[str, float], 
        actual_scores: Dict[str, float]
    ) -> Dict[str, float]:
        """
        Calcula brechas de rendimiento entre puntuaciones predichas y reales.
        Brecha positiva = sobrepredicción, brecha negativa = subpredicción
        """
        
        performance_gaps = {}
        
        for scope, predicted in predicted_scores.items():
            actual = actual_scores.get(scope, 0.5)  # Valor por defecto si no hay actual
            gap = predicted - actual  # Diferencia predicha - real
            performance_gaps[scope] = gap
        
        logger.debug(f"Calculated gaps for {len(performance_gaps)} scopes")
        
        return performance_gaps
    
    def _generate_recommendations(
        self,
        performance_gaps: Dict[str, float],
        context: Dict[str, Any],
        predicted_scores: Dict[str, float],
        actual_scores: Dict[str, float]
    ) -> List[Recommendation]:
        """Genera recomendaciones basadas en análisis de brechas"""
        
        recommendations = []
        
        # Analizar cada ámbito con brecha significativa
        for scope, gap in performance_gaps.items():
            if abs(gap) >= 0.1:  # Umbral de significancia
                scope_recommendations = self._generate_scope_recommendations(
                    scope, gap, context, predicted_scores[scope], actual_scores.get(scope, 0.5)
                )
                recommendations.extend(scope_recommendations)
        
        # Generar recomendaciones sistémicas
        systemic_recommendations = self._generate_systemic_recommendations(
            performance_gaps, context
        )
        recommendations.extend(systemic_recommendations)
        
        # Filtrar y priorizar
        recommendations = self._prioritize_recommendations(recommendations)
        
        return recommendations
    
    def _generate_scope_recommendations(
        self,
        scope: str,
        gap: float,
        context: Dict[str, Any],
        predicted: float,
        actual: float
    ) -> List[Recommendation]:
        """Genera recomendaciones específicas para un ámbito"""
        
        recommendations = []
        
        if gap > 0:  # Sobrepredicción - modelo muy optimista
            recommendations.extend(
                self._handle_overprediction(scope, gap, context, predicted, actual)
            )
        else:  # Subpredicción - modelo muy pesimista  
            recommendations.extend(
                self._handle_underprediction(scope, gap, context, predicted, actual)
            )
        
        return recommendations
    
    def _handle_overprediction(
        self, 
        scope: str, 
        gap: float, 
        context: Dict[str, Any],
        predicted: float,
        actual: float
    ) -> List[Recommendation]:
        """Maneja casos de sobrepredicción (modelo muy optimista)"""
        
        recommendations = []
        gap_magnitude = abs(gap)
        
        if scope == "global":
            if gap_magnitude > 0.3:
                recommendations.append(Recommendation(
                    target_area="global",
                    recommendation_text="Incrementar el peso de factores restrictivos en la evaluación global. El modelo subestima limitaciones sistemáticas.",
                    confidence_score=0.85,
                    recommendation_type=RecommendationType.METHODOLOGICAL_ADJUSTMENT,
                    priority_level=1,
                    implementation_effort="medio",
                    expected_impact=0.7
                ))
            
        elif scope.startswith("dimension:"):
            dimension = scope.split(":")[1]
            
            if dimension == "DE1" and gap_magnitude > 0.2:
                recommendations.append(Recommendation(
                    target_area="dimension:DE1",
                    recommendation_text="Ajustar criterios de coherencia lógica - el modelo sobrestima la calidad de las cadenas productos-resultados-impactos.",
                    confidence_score=0.80,
                    recommendation_type=RecommendationType.COHERENCE_CORRECTION,
                    priority_level=1,
                    implementation_effort="medio",
                    expected_impact=0.6
                ))
            
            elif dimension == "DE2" and gap_magnitude > 0.2:
                recommendations.append(Recommendation(
                    target_area="dimension:DE2",
                    recommendation_text="Incrementar exigencia en cobertura temática - el modelo es demasiado permisivo con gaps en la cadena de valor.",
                    confidence_score=0.78,
                    recommendation_type=RecommendationType.CONTENT_ENHANCEMENT,
                    priority_level=2,
                    implementation_effort="bajo",
                    expected_impact=0.5
                ))
                
            elif dimension == "DE3" and gap_magnitude > 0.25:
                recommendations.append(Recommendation(
                    target_area="dimension:DE3",
                    recommendation_text="Reforzar validación de evidencia - el modelo sobrestima la calidad de fuentes y referencias.",
                    confidence_score=0.82,
                    recommendation_type=RecommendationType.EVIDENCE_STRENGTHENING,
                    priority_level=1,
                    implementation_effort="alto",
                    expected_impact=0.8
                ))
            
            elif dimension == "DE4" and gap_magnitude > 0.2:
                recommendations.append(Recommendation(
                    target_area="dimension:DE4",
                    recommendation_text="Ajustar evaluación de capacidad institucional - el modelo sobrestima factores de viabilidad.",
                    confidence_score=0.75,
                    recommendation_type=RecommendationType.STRUCTURAL_IMPROVEMENT,
                    priority_level=2,
                    implementation_effort="medio",
                    expected_impact=0.6
                ))
        
        elif scope.startswith("punto_decalogo:"):
            punto_num = scope.split(":")[1]
            recommendations.append(Recommendation(
                target_area=scope,
                recommendation_text=f"Recalibrar umbrales para punto {punto_num} del decálogo - criterios muy laxos generan sobreestimación.",
                confidence_score=0.70,
                recommendation_type=RecommendationType.METHODOLOGICAL_ADJUSTMENT,
                priority_level=3,
                implementation_effort="bajo",
                expected_impact=0.4
            ))
        
        return recommendations
    
    def _handle_underprediction(
        self, 
        scope: str, 
        gap: float, 
        context: Dict[str, Any],
        predicted: float,
        actual: float
    ) -> List[Recommendation]:
        """Maneja casos de subpredicción (modelo muy pesimista)"""
        
        recommendations = []
        gap_magnitude = abs(gap)
        
        if scope == "global":
            if gap_magnitude > 0.3:
                recommendations.append(Recommendation(
                    target_area="global",
                    recommendation_text="Reducir peso de factores restrictivos en evaluación global. El modelo es excesivamente conservador.",
                    confidence_score=0.83,
                    recommendation_type=RecommendationType.METHODOLOGICAL_ADJUSTMENT,
                    priority_level=1,
                    implementation_effort="medio",
                    expected_impact=0.7
                ))
        
        elif scope.startswith("dimension:"):
            dimension = scope.split(":")[1]
            
            if dimension == "DE1" and gap_magnitude > 0.2:
                recommendations.append(Recommendation(
                    target_area="dimension:DE1",
                    recommendation_text="Flexibilizar criterios de coherencia lógica - el modelo subestima la validez de enfoques alternativos.",
                    confidence_score=0.77,
                    recommendation_type=RecommendationType.COHERENCE_CORRECTION,
                    priority_level=2,
                    implementation_effort="bajo",
                    expected_impact=0.5
                ))
            
            elif dimension == "DE2" and gap_magnitude > 0.2:
                recommendations.append(Recommendation(
                    target_area="dimension:DE2", 
                    recommendation_text="Reconocer cobertura implícita en cadena de valor - el modelo requiere menciones demasiado explícitas.",
                    confidence_score=0.79,
                    recommendation_type=RecommendationType.CONTENT_ENHANCEMENT,
                    priority_level=2,
                    implementation_effort="medio",
                    expected_impact=0.6
                ))
                
            elif dimension == "DE3" and gap_magnitude > 0.25:
                recommendations.append(Recommendation(
                    target_area="dimension:DE3",
                    recommendation_text="Valorar evidencia contextual - el modelo descarta fuentes válidas por criterios técnicos excesivos.",
                    confidence_score=0.81,
                    recommendation_type=RecommendationType.EVIDENCE_STRENGTHENING,
                    priority_level=1,
                    implementation_effort="alto",
                    expected_impact=0.8
                ))
            
            elif dimension == "DE4" and gap_magnitude > 0.2:
                recommendations.append(Recommendation(
                    target_area="dimension:DE4",
                    recommendation_text="Reconocer capacidades institucionales emergentes - el modelo subestima potencial adaptativo.",
                    confidence_score=0.74,
                    recommendation_type=RecommendationType.STRUCTURAL_IMPROVEMENT,
                    priority_level=2,
                    implementation_effort="medio",
                    expected_impact=0.5
                ))
        
        elif scope.startswith("punto_decalogo:"):
            punto_num = scope.split(":")[1]
            recommendations.append(Recommendation(
                target_area=scope,
                recommendation_text=f"Flexibilizar umbrales para punto {punto_num} del decálogo - criterios excesivamente restrictivos.",
                confidence_score=0.68,
                recommendation_type=RecommendationType.METHODOLOGICAL_ADJUSTMENT,
                priority_level=3,
                implementation_effort="bajo",
                expected_impact=0.3
            ))
        
        return recommendations
    
    def _generate_systemic_recommendations(
        self,
        performance_gaps: Dict[str, float],
        context: Dict[str, Any]
    ) -> List[Recommendation]:
        """Genera recomendaciones sistémicas basadas en patrones globales"""
        
        recommendations = []
        
        # Analizar patrones de brechas
        positive_gaps = {k: v for k, v in performance_gaps.items() if v > 0.15}
        negative_gaps = {k: v for k, v in performance_gaps.items() if v < -0.15}
        
        # Bias sistemático hacia sobrepredicción
        if len(positive_gaps) > len(negative_gaps) * 2:
            recommendations.append(Recommendation(
                target_area="systemic",
                recommendation_text="El sistema presenta sesgo optimista sistemático. Implementar factor de corrección conservador en todas las dimensiones.",
                confidence_score=0.88,
                recommendation_type=RecommendationType.METHODOLOGICAL_ADJUSTMENT,
                priority_level=1,
                implementation_effort="alto",
                expected_impact=0.9
            ))
        
        # Bias sistemático hacia subpredicción
        elif len(negative_gaps) > len(positive_gaps) * 2:
            recommendations.append(Recommendation(
                target_area="systemic",
                recommendation_text="El sistema presenta sesgo pesimista sistemático. Reducir factores restrictivos globales y incrementar reconocimiento de calidad implícita.",
                confidence_score=0.86,
                recommendation_type=RecommendationType.METHODOLOGICAL_ADJUSTMENT,
                priority_level=1,
                implementation_effort="alto",
                expected_impact=0.9
            ))
        
        # Inconsistencia entre dimensiones
        dimension_gaps = {k: v for k, v in performance_gaps.items() if k.startswith("dimension:")}
        if dimension_gaps and std(list(dimension_gaps.values())) > 0.25:
            recommendations.append(Recommendation(
                target_area="inter_dimensional",
                recommendation_text="Alta inconsistencia entre evaluaciones dimensionales. Armonizar criterios y balancear pesos relativos entre DE1-DE4.",
                confidence_score=0.82,
                recommendation_type=RecommendationType.COHERENCE_CORRECTION,
                priority_level=1,
                implementation_effort="alto",
                expected_impact=0.8
            ))
        
        # Problemas específicos del decálogo
        decalogo_gaps = {k: v for k, v in performance_gaps.items() if k.startswith("punto_decalogo:")}
        if len([g for g in decalogo_gaps.values() if abs(g) > 0.2]) > 5:
            recommendations.append(Recommendation(
                target_area="decalogo_system",
                recommendation_text="Múltiples puntos del decálogo requieren recalibración. Revisar sistemáticamente umbrales y criterios de suficiencia.",
                confidence_score=0.79,
                recommendation_type=RecommendationType.STRUCTURAL_IMPROVEMENT,
                priority_level=2,
                implementation_effort="medio",
                expected_impact=0.7
            ))
        
        return recommendations
    
    def _prioritize_recommendations(self, recommendations: List[Recommendation]) -> List[Recommendation]:
        """Prioriza y filtra recomendaciones por relevancia e impacto"""
        
        # Filtrar por confianza mínima
        filtered_recommendations = [
            r for r in recommendations 
            if r.confidence_score >= 0.65
        ]
        
        # Ordenar por prioridad y luego por impacto esperado
        sorted_recommendations = sorted(
            filtered_recommendations,
            key=lambda r: (r.priority_level, -r.expected_impact)
        )
        
        # Mantener máximo 15 recomendaciones más relevantes
        return sorted_recommendations[:15]
    
    def _analyze_gap_patterns(
        self, 
        performance_gaps: Dict[str, float], 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analiza patrones en las brechas de rendimiento"""
        
        gaps_values = list(performance_gaps.values())
        
        analysis = {
            "total_gaps_analyzed": len(performance_gaps),
            "significant_gaps": len([g for g in gaps_values if abs(g) > 0.15]),
            "overprediction_bias": len([g for g in gaps_values if g > 0.1]) / len(gaps_values) if gaps_values else 0,
            "underprediction_bias": len([g for g in gaps_values if g < -0.1]) / len(gaps_values) if gaps_values else 0,
            "average_gap_magnitude": mean([abs(g) for g in gaps_values]) if gaps_values else 0,
            "max_gap_scope": max(performance_gaps.items(), key=lambda x: abs(x[1]))[0] if gaps_values else None,
            "gap_variance": sum((g - mean(gaps_values))**2 for g in gaps_values) / len(gaps_values) if gaps_values else 0,
            "systematic_bias_indicator": "optimistic" if mean(gaps_values) > 0.1 else "pessimistic" if mean(gaps_values) < -0.1 else "balanced"
        }
        
        # Agregar contexto específico
        if context.get('document_type') == 'pdt_municipal':
            analysis['municipal_context_factor'] = True
            
        return analysis
    
    def _generate_calibration_insights(
        self, 
        performance_gaps: Dict[str, float], 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Genera insights para calibración del sistema"""
        
        insights = {
            "calibration_priority": self._determine_calibration_priority(performance_gaps),
            "adjustment_recommendations": self._generate_adjustment_recommendations(performance_gaps),
            "feature_weight_suggestions": self._suggest_feature_weight_adjustments(performance_gaps, context),
            "threshold_modifications": self._suggest_threshold_modifications(performance_gaps),
            "model_performance_indicators": {
                "accuracy_trend": self._calculate_accuracy_trend(performance_gaps),
                "stability_metric": self._calculate_stability_metric(performance_gaps),
                "bias_correction_needed": abs(mean(list(performance_gaps.values()))) > 0.1
            }
        }
        
        return insights
    
    def _determine_calibration_priority(self, performance_gaps: Dict[str, float]) -> str:
        """Determina la prioridad de calibración basada en magnitud de brechas"""
        
        max_gap = max([abs(g) for g in performance_gaps.values()]) if performance_gaps else 0
        avg_gap = mean([abs(g) for g in performance_gaps.values()]) if performance_gaps else 0
        
        if max_gap > 0.4 or avg_gap > 0.2:
            return "urgent"
        elif max_gap > 0.25 or avg_gap > 0.15:
            return "high"
        elif max_gap > 0.15 or avg_gap > 0.1:
            return "medium"
        else:
            return "low"
    
    def _generate_adjustment_recommendations(self, performance_gaps: Dict[str, float]) -> Dict[str, str]:
        """Genera recomendaciones específicas de ajuste"""
        
        adjustments = {}
        
        global_gap = performance_gaps.get('global', 0)
        if abs(global_gap) > 0.2:
            if global_gap > 0:
                adjustments['global_scoring'] = "decrease_optimism"
            else:
                adjustments['global_scoring'] = "increase_optimism"
        
        # Ajustes dimensionales
        for scope, gap in performance_gaps.items():
            if scope.startswith('dimension:') and abs(gap) > 0.15:
                dimension = scope.split(':')[1]
                if gap > 0:
                    adjustments[f'dimension_{dimension}'] = "tighten_criteria"
                else:
                    adjustments[f'dimension_{dimension}'] = "loosen_criteria"
        
        return adjustments
    
    def _suggest_feature_weight_adjustments(
        self, 
        performance_gaps: Dict[str, float], 
        context: Dict[str, Any]
    ) -> Dict[str, Dict[str, float]]:
        """Sugiere ajustes en los pesos de características"""
        
        suggestions = {}
        
        # Si hay sobrepredicción en DE1, reducir peso de indicadores optimistas
        if performance_gaps.get('dimension:DE1', 0) > 0.2:
            suggestions['dimension_DE1'] = {
                'productos_coverage': -0.05,
                'meta_alignment': -0.03,
                'evidence_quality': 0.08
            }
        
        # Si hay subpredicción en DE3, incrementar peso de evidencia
        if performance_gaps.get('dimension:DE3', 0) < -0.2:
            suggestions['dimension_DE3'] = {
                'evidence_quality': 0.1,
                'citation_completeness': 0.05,
                'document_length': -0.05
            }
        
        return suggestions
    
    def _suggest_threshold_modifications(self, performance_gaps: Dict[str, float]) -> Dict[str, Dict[str, float]]:
        """Sugiere modificaciones de umbrales"""
        
        modifications = {}
        
        for scope, gap in performance_gaps.items():
            if abs(gap) > 0.15:
                if gap > 0:  # Sobrepredicción - incrementar umbrales
                    modifications[scope] = {
                        'minimum_threshold': 0.05,
                        'excellence_threshold': 0.1
                    }
                else:  # Subpredicción - reducir umbrales
                    modifications[scope] = {
                        'minimum_threshold': -0.05,
                        'excellence_threshold': -0.05
                    }
        
        return modifications
    
    def _calculate_accuracy_trend(self, performance_gaps: Dict[str, float]) -> str:
        """Calcula tendencia de precisión"""
        
        avg_gap = mean([abs(g) for g in performance_gaps.values()]) if performance_gaps else 0
        
        if avg_gap < 0.1:
            return "excellent"
        elif avg_gap < 0.15:
            return "good"
        elif avg_gap < 0.25:
            return "acceptable"
        else:
            return "needs_improvement"
    
    def _calculate_stability_metric(self, performance_gaps: Dict[str, float]) -> float:
        """Calcula métrica de estabilidad del modelo"""
        
        if not performance_gaps:
            return 1.0
        
        gaps_list = list(performance_gaps.values())
        gap_mean = mean(gaps_list) 
        gap_variance = sum((g - gap_mean)**2 for g in gaps_list) / len(gaps_list) if gaps_list else 0
        
        # Invertir varianza para obtener estabilidad (menos varianza = más estabilidad)
        stability = max(0.0, min(1.0, 1.0 - (gap_variance * 2)))
        
        return stability
    
    def _store_recommendation_data(
        self, 
        recommendation_output: RecommendationOutput, 
        context: Dict[str, Any]
    ) -> None:
        """Almacena datos de recomendaciones para aprendizaje futuro"""
        
        record = {
            'timestamp': recommendation_output.timestamp.isoformat(),
            'performance_gaps': recommendation_output.performance_gaps,
            'recommendation_count': len(recommendation_output.recommendations),
            'gap_analysis': recommendation_output.gap_analysis_summary,
            'context': context,
            'engine_version': recommendation_output.engine_version
        }
        
        self.recommendation_history.append(record)
        
        # Mantener solo los últimos 500 registros
        if len(self.recommendation_history) > 500:
            self.recommendation_history = self.recommendation_history[-500:]
    
    def _initialize_recommendation_templates(self) -> Dict[str, Dict]:
        """Inicializa plantillas de recomendaciones"""
        return {
            'overprediction': {
                'global': "Incrementar restricciones en evaluación global",
                'dimensional': "Ajustar criterios específicos de la dimensión",
                'decalogo': "Recalibrar umbrales del punto del decálogo"
            },
            'underprediction': {
                'global': "Reducir restricciones en evaluación global", 
                'dimensional': "Flexibilizar criterios específicos de la dimensión",
                'decalogo': "Flexibilizar umbrales del punto del decálogo"
            }
        }
    
    def _initialize_gap_analysis_rules(self) -> Dict[str, Any]:
        """Inicializa reglas de análisis de brechas"""
        return {
            'significant_gap_threshold': 0.15,
            'systematic_bias_threshold': 0.1,
            'high_variance_threshold': 0.25,
            'urgent_calibration_threshold': 0.4
        }
    
    def get_recommendation_summary(self) -> Dict[str, Any]:
        """Obtiene resumen del historial de recomendaciones"""
        
        if not self.recommendation_history:
            return {'status': 'no_recommendation_data'}
        
        recent_records = self.recommendation_history[-50:]  # Últimos 50 registros
        
        return {
            'status': 'active',
            'total_recommendations_generated': sum([r['recommendation_count'] for r in recent_records]),
            'average_gaps_per_analysis': mean([len(r['performance_gaps']) for r in recent_records]),
            'most_frequent_gap_area': self._find_most_frequent_gap_area(recent_records),
            'calibration_trend': self._assess_calibration_trend(recent_records),
            'engine_version': self.engine_version,
            'last_analysis': recent_records[-1]['timestamp'] if recent_records else None
        }
    
    def _find_most_frequent_gap_area(self, records: List[Dict]) -> str:
        """Encuentra el área con brechas más frecuentes"""
        
        gap_counts = {}
        
        for record in records:
            for scope, gap in record['performance_gaps'].items():
                if abs(gap) > 0.15:  # Solo brechas significativas
                    gap_counts[scope] = gap_counts.get(scope, 0) + 1
        
        if not gap_counts:
            return "none"
        
        return max(gap_counts.items(), key=lambda x: x[1])[0]
    
    def _assess_calibration_trend(self, records: List[Dict]) -> str:
        """Evalúa la tendencia de calibración"""
        
        if len(records) < 10:
            return "insufficient_data"
        
        # Calcular precisión promedio en ventanas temporales
        first_half = records[:len(records)//2]
        second_half = records[len(records)//2:]
        
        first_avg_gaps = mean([
            mean([abs(g) for g in r['performance_gaps'].values()]) 
            for r in first_half
        ])
        
        second_avg_gaps = mean([
            mean([abs(g) for g in r['performance_gaps'].values()]) 
            for r in second_half
        ])
        
        if second_avg_gaps < first_avg_gaps * 0.9:
            return "improving"
        elif second_avg_gaps > first_avg_gaps * 1.1:
            return "degrading"
        else:
            return "stable"
    
    def _enrich_context_with_authoritative_data(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Enriquece el contexto con datos del controlador autoritativo"""
        
        enriched_context = context.copy()
        
        if not self.scoring_controller:
            return enriched_context
        
        try:
            # Si hay respuestas PDT en el contexto, obtener análisis detallado
            if 'pdt_responses' in context:
                responses = context['pdt_responses']
                matriz_causal = context.get('matriz_causal_data', {})
                
                # Obtener cálculo autoritativo completo
                scoring_result = self.scoring_controller.calculate_all_scores(
                    responses, matriz_causal
                )
                
                # Añadir información detallada al contexto
                enriched_context.update({
                    'authoritative_scoring': {
                        'dimension_scores': scoring_result.dimension_scores,
                        'aggregated_score': scoring_result.aggregated_score,
                        'calculation_details': scoring_result.calculation_details,
                        'validation_status': scoring_result.validation_status
                    },
                    'scoring_context': self.scoring_controller.get_recommendation_context(scoring_result),
                    'formal_procedures': self.scoring_controller.get_scoring_authority_for_engines()
                })
                
                logger.debug("Context enriched with authoritative scoring data")
                
        except Exception as e:
            logger.warning(f"Failed to enrich context with authoritative data: {e}")
        
        return enriched_context