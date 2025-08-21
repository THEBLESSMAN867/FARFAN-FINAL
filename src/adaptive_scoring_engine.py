"""
Motor de Puntuación Adaptativo para análisis de PDT.
Produce outputs estructurados que alimentan la calibración continua del sistema.
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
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

def random_normal(mu=0, sigma=1):
    """Simple random normal approximation"""
    import random
    return random.gauss(mu, sigma)

def random_uniform(a=0, b=1):
    """Random uniform distribution"""
    import random
    return random.uniform(a, b)
from enum import Enum

logger = logging.getLogger(__name__)


class AnalysisScope(Enum):
    """Ámbitos de análisis para puntuaciones PDT"""
    GLOBAL = "global"
    DIMENSION_DE1 = "dimension:DE1"
    DIMENSION_DE2 = "dimension:DE2"  
    DIMENSION_DE3 = "dimension:DE3"
    DIMENSION_DE4 = "dimension:DE4"
    PUNTO_DECALOGO_1 = "punto_decalogo:1"
    PUNTO_DECALOGO_2 = "punto_decalogo:2"
    PUNTO_DECALOGO_3 = "punto_decalogo:3"
    PUNTO_DECALOGO_4 = "punto_decalogo:4"
    PUNTO_DECALOGO_5 = "punto_decalogo:5"
    PUNTO_DECALOGO_6 = "punto_decalogo:6"
    PUNTO_DECALOGO_7 = "punto_decalogo:7"
    PUNTO_DECALOGO_8 = "punto_decalogo:8"
    PUNTO_DECALOGO_9 = "punto_decalogo:9"
    PUNTO_DECALOGO_10 = "punto_decalogo:10"
    PUNTO_DECALOGO_11 = "punto_decalogo:11"


@dataclass
class FeedbackOutput:
    """Output estructurado para retroalimentación del sistema"""
    predicted_scores: Dict[str, float]
    feature_importance: Dict[str, float]
    timestamp: datetime
    model_version: str
    confidence_metrics: Dict[str, float]


class AdaptiveScoringEngine:
    """
    Motor de Puntuación Adaptativo que genera outputs de retroalimentación
    para recalibración continua del sistema analítico.
    
    Integrado con PDTScoringController como autoridad central de scoring.
    """
    
    def __init__(self, model_version: str = "1.0"):
        self.model_version = model_version
        self.feature_extractors = self._initialize_feature_extractors()
        self.scoring_models = self._initialize_scoring_models()
        self.calibration_history = []
        
        # Integración con controlador autoritativo
        try:
            from .pdt_scoring_controller import PDTScoringController
            self.scoring_controller = PDTScoringController()
            logger.info("AdaptiveScoringEngine integrated with PDTScoringController")
        except ImportError:
            logger.warning("PDTScoringController not available, using standalone mode")
            self.scoring_controller = None
        
    def generate_feedback_output(
        self, 
        pdt_analysis_result: Dict[str, Any],
        actual_scores: Optional[Dict[str, float]] = None
    ) -> FeedbackOutput:
        """
        Genera output estructurado para retroalimentación del sistema.
        
        Integrado con PDTScoringController como autoridad de cálculo.
        
        Args:
            pdt_analysis_result: Resultado del análisis PDT
            actual_scores: Puntuaciones reales para entrenamiento
            
        Returns:
            FeedbackOutput con predicted_scores y feature_importance
        """
        
        # Si hay controlador autoritativo y datos de respuestas, usar cálculo formal
        if self.scoring_controller and 'pdt_responses' in pdt_analysis_result:
            try:
                authoritative_scores = self._get_authoritative_scores(pdt_analysis_result)
                if authoritative_scores:
                    logger.info("Using authoritative scoring calculations")
                    predicted_scores = authoritative_scores
                else:
                    # Fallback a predicción adaptativa
                    predicted_scores = self._generate_adaptive_predictions(pdt_analysis_result)
            except Exception as e:
                logger.warning(f"Authoritative scoring failed: {e}, using adaptive predictions")
                predicted_scores = self._generate_adaptive_predictions(pdt_analysis_result)
        else:
            # Usar predicciones adaptativas
            predicted_scores = self._generate_adaptive_predictions(pdt_analysis_result)
        
        # Extraer características para importancia
        features = self._extract_features(pdt_analysis_result)
        
        # Generar métricas de confianza
        confidence_metrics = self._generate_confidence_metrics(predicted_scores, features)
        
        # Calcular importancia de características
        feature_importance = self._calculate_feature_importance(features, predicted_scores)
        
        # Crear output estructurado
        feedback_output = FeedbackOutput(
            predicted_scores=predicted_scores,
            feature_importance=feature_importance,
            timestamp=datetime.now(),
            model_version=self.model_version,
            confidence_metrics=confidence_metrics
        )
        
        # Almacenar para calibración futura
        if actual_scores:
            self._store_calibration_data(feedback_output, actual_scores)
        
        logger.info(f"Generated feedback output with {len(predicted_scores)} predictions")
        
        return feedback_output
    
    def _extract_features(self, pdt_analysis_result: Dict[str, Any]) -> Dict[str, float]:
        """Extrae características documentales y contextuales del PDT"""
        
        features = {}
        
        # Características documentales básicas
        if 'document_structure' in pdt_analysis_result:
            structure = pdt_analysis_result['document_structure']
            features['document_length'] = structure.get('total_words', 0) / 10000  # Normalizado
            features['section_count'] = structure.get('section_count', 0) / 50   # Normalizado
            features['table_density'] = structure.get('table_count', 0) / structure.get('page_count', 1)
            features['figure_density'] = structure.get('figure_count', 0) / structure.get('page_count', 1)
        
        # Características semánticas
        if 'semantic_analysis' in pdt_analysis_result:
            semantic = pdt_analysis_result['semantic_analysis']
            features['semantic_coherence'] = semantic.get('coherence_score', 0.5)
            features['concept_density'] = semantic.get('concept_count', 0) / 100  # Normalizado
            features['technical_vocabulary_ratio'] = semantic.get('technical_terms', 0) / semantic.get('total_terms', 1)
        
        # Características de contenido específico PDT
        if 'pdt_specific_content' in pdt_analysis_result:
            pdt_content = pdt_analysis_result['pdt_specific_content']
            features['productos_coverage'] = pdt_content.get('productos_mentioned', 0) / 10
            features['resultados_coverage'] = pdt_content.get('resultados_mentioned', 0) / 10
            features['impactos_coverage'] = pdt_content.get('impactos_mentioned', 0) / 10
            features['baseline_presence'] = float(pdt_content.get('has_baseline', False))
            features['meta_alignment'] = pdt_content.get('meta_alignment_score', 0.5)
        
        # Características de evidencia
        if 'evidence_analysis' in pdt_analysis_result:
            evidence = pdt_analysis_result['evidence_analysis']
            features['evidence_quantity'] = min(evidence.get('evidence_count', 0) / 20, 1.0)
            features['evidence_quality'] = evidence.get('average_quality', 0.5)
            features['citation_completeness'] = evidence.get('citation_ratio', 0.0)
        
        # Características contextuales
        if 'contextual_factors' in pdt_analysis_result:
            context = pdt_analysis_result['contextual_factors']
            features['territorial_scope'] = self._encode_territorial_scope(context.get('territorial_level'))
            features['sector_complexity'] = self._encode_sector_complexity(context.get('sector'))
            features['institutional_capacity'] = context.get('capacity_indicator', 0.5)
        
        logger.debug(f"Extracted {len(features)} features from PDT analysis")
        
        return features
    
    def _predict_scope_score(self, features: Dict[str, float], scope: AnalysisScope) -> Tuple[float, float]:
        """
        Predice puntuación para un ámbito específico con nivel de confianza.
        
        Returns:
            Tuple[score, confidence]
        """
        
        # Obtener modelo específico del ámbito
        model_params = self.scoring_models.get(scope.value, self.scoring_models['default'])
        
        # Calcular puntuación base usando características relevantes
        relevant_features = self._get_relevant_features(features, scope)
        
        base_score = 0.0
        total_weight = 0.0
        
        for feature_name, feature_value in relevant_features.items():
            weight = model_params['weights'].get(feature_name, 0.1)
            base_score += feature_value * weight
            total_weight += weight
        
        # Normalizar puntuación
        if total_weight > 0:
            normalized_score = base_score / total_weight
        else:
            normalized_score = 0.5
        
        # Aplicar transformaciones específicas del ámbito
        final_score = self._apply_scope_transformations(normalized_score, scope, features)
        
        # Calcular confianza basada en completitud de características
        confidence = self._calculate_prediction_confidence(relevant_features, scope)
        
        # Asegurar rango [0, 1]
        final_score = max(0.0, min(1.0, final_score))
        
        return final_score, confidence
    
    def _calculate_feature_importance(
        self, 
        features: Dict[str, float], 
        predicted_scores: Dict[str, float]
    ) -> Dict[str, float]:
        """
        Calcula la importancia relativa de cada característica.
        Utiliza análisis de sensibilidad para determinar impacto en predicciones.
        """
        
        importance_scores = {}
        
        for feature_name, base_value in features.items():
            # Calcular sensibilidad perturbando cada característica
            perturbation = 0.1  # 10% de perturbación
            
            # Crear versión perturbada de las características
            perturbed_features = features.copy()
            perturbed_features[feature_name] = base_value * (1 + perturbation)
            
            # Recalcular predicciones con características perturbadas
            total_impact = 0.0
            
            for scope in AnalysisScope:
                original_score = predicted_scores[scope.value]
                perturbed_score, _ = self._predict_scope_score(perturbed_features, scope)
                impact = abs(perturbed_score - original_score)
                total_impact += impact
            
            # Normalizar impacto
            importance_scores[feature_name] = total_impact / len(AnalysisScope)
        
        # Normalizar importancias para que sumen 1.0
        total_importance = sum(importance_scores.values())
        if total_importance > 0:
            importance_scores = {
                k: v / total_importance 
                for k, v in importance_scores.items()
            }
        
        logger.debug(f"Calculated importance for {len(importance_scores)} features")
        
        return importance_scores
    
    def _get_authoritative_scores(self, pdt_analysis_result: Dict[str, Any]) -> Optional[Dict[str, float]]:
        """Obtiene puntuaciones usando el controlador autoritativo"""
        
        if not self.scoring_controller:
            return None
            
        try:
            responses = pdt_analysis_result.get('pdt_responses', {})
            matriz_causal = pdt_analysis_result.get('matriz_causal_data', {})
            
            # Ejecutar cálculo autoritativo
            scoring_result = self.scoring_controller.calculate_all_scores(
                responses, matriz_causal
            )
            
            # Convertir a formato compatible
            converted_scores = self.scoring_controller.convert_to_adaptive_scoring_format(
                scoring_result
            )
            
            logger.info("Successfully obtained authoritative scores")
            return converted_scores
            
        except Exception as e:
            logger.error(f"Authoritative scoring calculation failed: {e}")
            return None
    
    def _generate_adaptive_predictions(self, pdt_analysis_result: Dict[str, Any]) -> Dict[str, float]:
        """Genera predicciones usando el método adaptativo original"""
        
        # Extraer características del análisis
        features = self._extract_features(pdt_analysis_result)
        
        # Generar predicciones para todos los ámbitos
        predicted_scores = {}
        
        for scope in AnalysisScope:
            score, _ = self._predict_scope_score(features, scope)
            predicted_scores[scope.value] = score
            
        return predicted_scores
    
    def _generate_confidence_metrics(
        self, 
        predicted_scores: Dict[str, float], 
        features: Dict[str, float]
    ) -> Dict[str, float]:
        """Genera métricas de confianza para las predicciones"""
        
        confidence_metrics = {}
        
        for scope_name in predicted_scores.keys():
            # Convertir string a AnalysisScope si es posible
            try:
                scope = next(s for s in AnalysisScope if s.value == scope_name)
                relevant_features = self._get_relevant_features(features, scope)
                confidence = self._calculate_prediction_confidence(relevant_features, scope)
            except StopIteration:
                # Para scopes no reconocidos, usar confianza base
                confidence = 0.7
            
            confidence_metrics[scope_name] = confidence
        
        return confidence_metrics
    
    def _get_relevant_features(self, features: Dict[str, float], scope: AnalysisScope) -> Dict[str, float]:
        """Selecciona características relevantes para un ámbito específico"""
        
        scope_feature_map = {
            AnalysisScope.GLOBAL: features,
            AnalysisScope.DIMENSION_DE1: {
                k: v for k, v in features.items() 
                if any(term in k for term in ['productos', 'resultados', 'coherence', 'alignment'])
            },
            AnalysisScope.DIMENSION_DE2: {
                k: v for k, v in features.items()
                if any(term in k for term in ['coverage', 'semantic', 'concept'])
            },
            AnalysisScope.DIMENSION_DE3: {
                k: v for k, v in features.items()
                if any(term in k for term in ['evidence', 'quality', 'citation'])
            },
            AnalysisScope.DIMENSION_DE4: {
                k: v for k, v in features.items()
                if any(term in k for term in ['institutional', 'territorial', 'capacity'])
            }
        }
        
        # Para puntos del decálogo, usar características generales con pesos específicos
        if scope.value.startswith('punto_decalogo'):
            return features
        
        return scope_feature_map.get(scope, features)
    
    def _apply_scope_transformations(
        self, 
        base_score: float, 
        scope: AnalysisScope, 
        features: Dict[str, float]
    ) -> float:
        """Aplica transformaciones específicas del ámbito a la puntuación"""
        
        if scope == AnalysisScope.GLOBAL:
            # Puntuación global es promedio ponderado de dimensiones
            return base_score * 0.9 + 0.05  # Ligero bias optimista
        
        elif scope.value.startswith('dimension:'):
            # Dimensiones tienen penalizaciones por falta de evidencia
            evidence_penalty = 1.0 - features.get('evidence_quality', 0.5) * 0.2
            return base_score * evidence_penalty
        
        elif scope.value.startswith('punto_decalogo:'):
            # Puntos del decálogo son más estrictos
            return base_score * 0.8 + 0.1
        
        return base_score
    
    def _calculate_prediction_confidence(
        self, 
        features: Dict[str, float], 
        scope: AnalysisScope
    ) -> float:
        """Calcula nivel de confianza en la predicción"""
        
        # Confianza basada en completitud de características
        expected_features = self._get_expected_features_for_scope(scope)
        available_features = set(features.keys())
        
        completeness = len(available_features.intersection(expected_features)) / len(expected_features)
        
        # Confianza basada en calidad de características
        feature_quality = mean([
            1.0 if 0 <= v <= 1 else 0.5  # Características normalizadas tienen mayor confianza
            for v in features.values()
        ])
        
        # Combinar factores
        confidence = (completeness * 0.6 + feature_quality * 0.4)
        
        return max(0.1, min(0.95, confidence))  # Rango [0.1, 0.95]
    
    def _get_expected_features_for_scope(self, scope: AnalysisScope) -> set:
        """Obtiene conjunto de características esperadas para un ámbito"""
        
        base_features = {'document_length', 'section_count', 'semantic_coherence'}
        
        scope_specific = {
            AnalysisScope.DIMENSION_DE1: {'productos_coverage', 'resultados_coverage', 'meta_alignment'},
            AnalysisScope.DIMENSION_DE2: {'concept_density', 'technical_vocabulary_ratio'},
            AnalysisScope.DIMENSION_DE3: {'evidence_quantity', 'evidence_quality', 'citation_completeness'},
            AnalysisScope.DIMENSION_DE4: {'territorial_scope', 'institutional_capacity'}
        }
        
        return base_features.union(scope_specific.get(scope, set()))
    
    def _encode_territorial_scope(self, territorial_level: Optional[str]) -> float:
        """Codifica nivel territorial como valor numérico"""
        encoding_map = {
            'nacional': 1.0,
            'departamental': 0.8,
            'municipal': 0.6,
            'local': 0.4,
            None: 0.5
        }
        return encoding_map.get(territorial_level, 0.5)
    
    def _encode_sector_complexity(self, sector: Optional[str]) -> float:
        """Codifica complejidad sectorial como valor numérico"""
        complexity_map = {
            'salud': 0.9,
            'educacion': 0.8,
            'infraestructura': 0.7,
            'seguridad': 0.8,
            'desarrollo_economico': 0.9,
            'ambiente': 0.7,
            None: 0.5
        }
        return complexity_map.get(sector, 0.5)
    
    def _store_calibration_data(
        self, 
        feedback_output: FeedbackOutput, 
        actual_scores: Dict[str, float]
    ) -> None:
        """Almacena datos para calibración futura del modelo"""
        
        calibration_record = {
            'timestamp': feedback_output.timestamp.isoformat(),
            'predicted_scores': feedback_output.predicted_scores,
            'actual_scores': actual_scores,
            'feature_importance': feedback_output.feature_importance,
            'model_version': feedback_output.model_version
        }
        
        self.calibration_history.append(calibration_record)
        
        # Mantener solo los últimos 1000 registros
        if len(self.calibration_history) > 1000:
            self.calibration_history = self.calibration_history[-1000:]
    
    def _initialize_feature_extractors(self) -> Dict[str, Any]:
        """Inicializa extractores de características"""
        return {
            'document_structure': True,
            'semantic_analysis': True,
            'pdt_content': True,
            'evidence_analysis': True,
            'contextual_factors': True
        }
    
    def _initialize_scoring_models(self) -> Dict[str, Dict]:
        """Inicializa parámetros de modelos de puntuación"""
        
        default_weights = {
            'document_length': 0.1,
            'section_count': 0.1,
            'semantic_coherence': 0.15,
            'productos_coverage': 0.2,
            'resultados_coverage': 0.2,
            'evidence_quality': 0.15,
            'institutional_capacity': 0.1
        }
        
        return {
            'default': {'weights': default_weights},
            'global': {'weights': default_weights},
            'dimension:DE1': {
                'weights': {**default_weights, 'productos_coverage': 0.3, 'meta_alignment': 0.2}
            },
            'dimension:DE2': {
                'weights': {**default_weights, 'semantic_coherence': 0.25, 'concept_density': 0.2}
            },
            'dimension:DE3': {
                'weights': {**default_weights, 'evidence_quality': 0.25, 'citation_completeness': 0.2}
            },
            'dimension:DE4': {
                'weights': {**default_weights, 'institutional_capacity': 0.25, 'territorial_scope': 0.2}
            }
        }
    
    def get_calibration_summary(self) -> Dict[str, Any]:
        """Obtiene resumen de calibración del modelo"""
        
        if not self.calibration_history:
            return {'status': 'no_calibration_data'}
        
        # Calcular métricas de precisión
        recent_records = self.calibration_history[-100:]  # Últimos 100 registros
        
        total_error = 0.0
        total_predictions = 0
        
        for record in recent_records:
            for scope, predicted in record['predicted_scores'].items():
                actual = record['actual_scores'].get(scope, 0.5)
                total_error += abs(predicted - actual)
                total_predictions += 1
        
        average_error = total_error / total_predictions if total_predictions > 0 else 0.0
        
        return {
            'status': 'calibrated',
            'calibration_records': len(self.calibration_history),
            'average_prediction_error': average_error,
            'model_version': self.model_version,
            'last_calibration': self.calibration_history[-1]['timestamp'] if self.calibration_history else None
        }