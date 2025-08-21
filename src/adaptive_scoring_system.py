from typing import Dict, List, Optional, Any, Tuple
import logging
from datetime import datetime
import numpy as np

from models.scoring import Scoring
from models.predictive_features import DocumentFeatures, MunicipalContext
from models.advanced_scoring import (
    AdaptiveScoring, PredictiveScoring, IntelligentRecommendations, 
    PredictionConfidence
)
from ingestion_engine.feature_extractor import DocumentFeatureExtractor, MunicipalContextExtractor
from nlp_engine.predictive_engine import PredictiveModelEngine
from src.pdt_evaluation_system import PDTEvaluationSystem


logger = logging.getLogger(__name__)


class AdaptiveScoringSystem:
    """
    Sistema de puntuación adaptativa que combina métodos tradicionales 
    con análisis predictivo avanzado para la evaluación de PDTs.
    """
    
    def __init__(self):
        """Inicializar el sistema de puntuación adaptativa."""
        self.traditional_evaluator = PDTEvaluationSystem()
        self.document_feature_extractor = DocumentFeatureExtractor()
        self.municipal_context_extractor = MunicipalContextExtractor()
        self.predictive_engine = PredictiveModelEngine()
        
        self.is_trained = False
        self.model_performance_history = []
        
        logger.info("Sistema de puntuación adaptativa inicializado")
    
    def train_predictive_models(self, training_data: List[Dict[str, Any]]) -> bool:
        """
        Entrenar los modelos predictivos con datos históricos.
        
        Args:
            training_data: Datos de entrenamiento con PDTs evaluados históricos
            
        Returns:
            bool: True si el entrenamiento fue exitoso
        """
        logger.info(f"Iniciando entrenamiento con {len(training_data)} muestras")
        
        try:
            # Preparar datos de entrenamiento con características extraídas
            processed_training_data = []
            
            for sample in training_data:
                # Extraer características del documento
                doc_features = self.document_feature_extractor.extract_features(
                    sample['document_text'],
                    sample['document_structure'],
                    sample.get('metadata', {})
                )
                
                # Extraer contexto municipal
                municipal_context = self.municipal_context_extractor.extract_context(
                    sample['municipal_data']
                )
                
                processed_sample = {
                    'document_features': doc_features,
                    'municipal_context': municipal_context,
                    'target_score': sample['final_score']
                }
                processed_training_data.append(processed_sample)
            
            # Entrenar modelos
            trained_models = self.predictive_engine.train_models(processed_training_data)
            
            self.is_trained = True
            logger.info(f"Entrenamiento completado. {len(trained_models)} modelos entrenados")
            
            return True
            
        except Exception as e:
            logger.error(f"Error en entrenamiento: {str(e)}")
            return False
    
    def evaluate_pdt_comprehensive(self, 
                                 document_text: str,
                                 document_structure: Dict[str, Any],
                                 municipal_data: Dict[str, Any],
                                 metadata: Optional[Dict[str, Any]] = None) -> AdaptiveScoring:
        """
        Realizar evaluación comprehensive de un PDT combinando métodos tradicionales y predictivos.
        
        Args:
            document_text: Texto completo del documento
            document_structure: Estructura parseada del documento
            municipal_data: Datos del contexto municipal
            metadata: Metadatos adicionales del documento
            
        Returns:
            AdaptiveScoring: Resultados de la evaluación adaptativa
        """
        start_time = datetime.now()
        logger.info("Iniciando evaluación comprehensive adaptativa")
        
        # 1. Evaluación tradicional
        logger.info("Ejecutando evaluación tradicional")
        traditional_results = self.traditional_evaluator.evaluate_comprehensive(
            document_text, document_structure, metadata or {}
        )
        
        # Convertir a objeto Scoring (simplificado para el ejemplo)
        traditional_scoring = Scoring(
            evidence_id="pdt_evaluation",
            scoring_method="hybrid",
            confidence_level="high",
            completeness_metrics={
                'information_coverage': traditional_results.get('completeness_score', 0.7),
                'required_elements_present': 8,
                'total_required_elements': 10,
                'completeness_percentage': traditional_results.get('completeness_score', 0.7) * 100
            },
            coherence_metrics={
                'logical_consistency': traditional_results.get('coherence_score', 0.7),
                'semantic_coherence': traditional_results.get('semantic_score', 0.7),
                'structural_coherence': traditional_results.get('structural_score', 0.7),
                'temporal_coherence': traditional_results.get('temporal_coherence', 0.7),
                'overall_coherence': traditional_results.get('coherence_score', 0.7)
            },
            final_score=traditional_results.get('final_score', 0.7),
            quality_score=traditional_results.get('quality_score', 0.7),
            reliability_score=traditional_results.get('reliability_score', 0.8)
        )
        
        # 2. Extracción de características
        logger.info("Extrayendo características del documento y contexto municipal")
        document_features = self.document_feature_extractor.extract_features(
            document_text, document_structure, metadata or {}
        )
        
        municipal_context = self.municipal_context_extractor.extract_context(
            municipal_data
        )
        
        # 3. Análisis predictivo (si los modelos están entrenados)
        if self.is_trained:
            logger.info("Generando puntuación predictiva")
            predictive_scoring = self.predictive_engine.predict_score(
                document_features, municipal_context
            )
            
            # Generar recomendaciones inteligentes
            logger.info("Generando recomendaciones inteligentes")
            intelligent_recommendations = self.predictive_engine.generate_recommendations(
                predictive_scoring, document_features, municipal_context
            )
        else:
            logger.warning("Modelos predictivos no entrenados, usando valores por defecto")
            # Crear scoring predictivo por defecto
            predictive_scoring = PredictiveScoring(
                base_scoring=traditional_scoring,
                predicted_score=traditional_scoring.final_score,
                prediction_confidence=PredictionConfidence.MEDIUM,
                confidence_score=0.6,
                feature_contributions={},
                top_positive_features=[],
                top_negative_features=[],
                model_used="default",
                model_version="1.0",
                prediction_gap=0.0,
                gap_significance=0.0,
                gap_direction="minimal"
            )
            
            # Crear recomendaciones básicas
            intelligent_recommendations = self._generate_basic_recommendations(
                document_features, municipal_context
            )
        
        # 4. Refinamiento adaptativo de la puntuación
        logger.info("Aplicando refinamiento adaptativo")
        refined_score = self._calculate_refined_score(
            traditional_scoring, predictive_scoring, document_features, municipal_context
        )
        
        refinement_factor = refined_score / traditional_scoring.final_score if traditional_scoring.final_score > 0 else 1.0
        
        # Calcular intervalo de confianza
        confidence_interval = self._calculate_confidence_interval(
            refined_score, predictive_scoring.confidence_score
        )
        
        # 5. Crear resultado final
        processing_time = (datetime.now() - start_time).total_seconds()
        
        adaptive_scoring = AdaptiveScoring(
            document_features=document_features,
            municipal_context=municipal_context,
            traditional_scoring=traditional_scoring,
            predictive_models_used=[predictive_scoring.model_used] if self.is_trained else [],
            predictive_scoring=predictive_scoring,
            refinement_factor=refinement_factor,
            refined_score=refined_score,
            confidence_interval=confidence_interval,
            intelligent_recommendations=intelligent_recommendations,
            evaluator_version="2.0",
            processing_time_seconds=processing_time
        )
        
        logger.info(f"Evaluación adaptativa completada en {processing_time:.2f}s. "
                   f"Score refinado: {refined_score:.3f}")
        
        return adaptive_scoring
    
    def _calculate_refined_score(self, 
                               traditional: Scoring,
                               predictive: PredictiveScoring,
                               doc_features: DocumentFeatures,
                               context: MunicipalContext) -> float:
        """Calcular puntuación refinada combinando métodos tradicionales y predictivos."""
        
        base_score = traditional.final_score
        
        if not self.is_trained:
            return base_score
        
        predicted_score = predictive.predicted_score
        confidence = predictive.confidence_score
        
        # Peso del ajuste basado en la confianza de la predicción
        adjustment_weight = confidence * 0.3  # Máximo 30% de ajuste
        
        # Calcular ajuste
        adjustment = (predicted_score - base_score) * adjustment_weight
        
        # Aplicar ajuste con límites de seguridad
        refined_score = base_score + adjustment
        refined_score = max(0.0, min(1.0, refined_score))
        
        # Aplicar ajustes contextuales adicionales
        if context.conflict_status != "ninguno":
            # Municipios en conflicto pueden tener evaluaciones más estrictas
            refined_score *= 0.95
        
        if context.municipal_category in ["sexta", "quinta"]:
            # Municipios pequeños pueden tener más flexibilidad
            if refined_score < 0.6:
                refined_score += 0.05
        
        return max(0.0, min(1.0, refined_score))
    
    def _calculate_confidence_interval(self, score: float, confidence: float) -> Tuple[float, float]:
        """Calcular intervalo de confianza para la puntuación refinada."""
        margin = (1 - confidence) * 0.1  # Margen basado en confianza
        
        lower_bound = max(0.0, score - margin)
        upper_bound = min(1.0, score + margin)
        
        return (lower_bound, upper_bound)
    
    def _generate_basic_recommendations(self,
                                     doc_features: DocumentFeatures,
                                     context: MunicipalContext) -> IntelligentRecommendations:
        """Generar recomendaciones básicas cuando no hay modelos predictivos."""
        from models.advanced_scoring import IntelligentRecommendation, RecommendationType
        
        recommendations = []
        
        # Recomendación estructural básica
        if doc_features.structural_score < 0.8:
            recommendations.append(
                IntelligentRecommendation(
                    recommendation_id="basic_001",
                    recommendation_type=RecommendationType.STRUCTURAL,
                    title="Mejorar estructura del documento",
                    description="El documento requiere mejoras en su estructura general",
                    rationale="Análisis estructural básico",
                    priority_score=0.7,
                    expected_impact=0.1,
                    confidence=PredictionConfidence.MEDIUM,
                    implementation_difficulty=0.4,
                    actionable_steps=["Revisar secciones obligatorias", "Completar información faltante"],
                    target_sections=doc_features.missing_sections[:3]
                )
            )
        
        return IntelligentRecommendations(
            pdt_id="current",
            recommendations=recommendations,
            prioritized_recommendations=[r.recommendation_id for r in recommendations],
            overall_assessment="Evaluación realizada con métodos tradicionales",
            key_strengths=["Estructura básica presente"],
            critical_gaps=doc_features.missing_sections[:3],
            quick_wins=[r.recommendation_id for r in recommendations if r.implementation_difficulty < 0.5]
        )
    
    def update_model_with_feedback(self, 
                                 evaluation_result: AdaptiveScoring,
                                 actual_outcome: float,
                                 feedback_notes: Optional[str] = None) -> bool:
        """
        Actualizar modelos predictivos con retroalimentación del mundo real.
        
        Args:
            evaluation_result: Resultado de evaluación previa
            actual_outcome: Resultado real observado
            feedback_notes: Notas adicionales de retroalimentación
            
        Returns:
            bool: True si la actualización fue exitosa
        """
        try:
            # Crear entrada de retroalimentación
            feedback_entry = {
                'predicted_score': evaluation_result.predictive_scoring.predicted_score,
                'actual_outcome': actual_outcome,
                'prediction_error': abs(evaluation_result.predictive_scoring.predicted_score - actual_outcome),
                'confidence_level': evaluation_result.predictive_scoring.confidence_score,
                'document_features': evaluation_result.document_features,
                'municipal_context': evaluation_result.municipal_context,
                'feedback_date': datetime.now(),
                'notes': feedback_notes
            }
            
            # Almacenar para futuro reentrenamiento
            self.model_performance_history.append(feedback_entry)
            
            logger.info(f"Retroalimentación registrada. Error de predicción: {feedback_entry['prediction_error']:.3f}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error al procesar retroalimentación: {str(e)}")
            return False
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Obtener resumen de rendimiento del sistema adaptativo."""
        if not self.model_performance_history:
            return {"status": "no_feedback_available"}
        
        errors = [entry['prediction_error'] for entry in self.model_performance_history]
        confidence_levels = [entry['confidence_level'] for entry in self.model_performance_history]
        
        return {
            "total_evaluations": len(self.model_performance_history),
            "average_prediction_error": np.mean(errors),
            "error_std": np.std(errors),
            "average_confidence": np.mean(confidence_levels),
            "last_update": self.model_performance_history[-1]['feedback_date'].isoformat(),
            "model_accuracy": 1 - np.mean(errors),  # Simple accuracy metric
            "is_trained": self.is_trained
        }
    
    def retrain_with_accumulated_feedback(self) -> bool:
        """Reentrenar modelos con retroalimentación acumulada."""
        if len(self.model_performance_history) < 10:  # Mínimo de muestras
            logger.warning("Insuficientes muestras para reentrenamiento")
            return False
        
        try:
            # Convertir retroalimentación a formato de entrenamiento
            training_data = []
            for entry in self.model_performance_history:
                training_sample = {
                    'document_features': entry['document_features'],
                    'municipal_context': entry['municipal_context'],
                    'target_score': entry['actual_outcome']
                }
                training_data.append(training_sample)
            
            # Reentrenar modelos
            success = self.predictive_engine.train_models(training_data)
            
            if success:
                logger.info("Reentrenamiento exitoso con retroalimentación acumulada")
            
            return success
            
        except Exception as e:
            logger.error(f"Error en reentrenamiento: {str(e)}")
            return False