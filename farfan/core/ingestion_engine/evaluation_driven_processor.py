"""
Procesador Dirigido por Evaluación (EvaluationDrivenProcessor)
Integra AdaptiveScoringEngine e IntelligentRecommendationEngine en el flujo principal
"""

import logging
import time
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

from .models import (
    DocumentPackage, PDTContext, AdaptiveScoringResults, IntelligentRecommendations
)
from .adaptive_scoring_engine import AdaptiveScoringEngine
from .intelligent_recommendation_engine import IntelligentRecommendationEngine

logger = logging.getLogger(__name__)


class EvaluationDrivenProcessor:
    """
    Procesador principal que implementa el flujo integral de evaluación:
    
    1. Evaluación Inicial (Cálculo Ponderado Fundamental)
    2. Determinación de Satisfacibilidad (Lógica Conjuntiva)  
    3. Refinamiento Adaptativo (AdaptiveScoringEngine)
    4. Generación de Recomendaciones Inteligentes (IntelligentRecommendationEngine)
    """
    
    def __init__(self, 
                 models_path: str = "models/adaptive_scoring",
                 recommendations_path: str = "data/recommendations"):
        
        # Inicializar motores interdependientes
        self.adaptive_scoring_engine = AdaptiveScoringEngine(models_path)
        self.intelligent_recommendation_engine = IntelligentRecommendationEngine(recommendations_path)
        
        # Configuración de ponderaciones (Fase 1)
        self.question_weights = self._initialize_question_weights()
        self.dimension_weights = {'DE1': 0.30, 'DE2': 0.25, 'DE3': 0.25, 'DE4': 0.20}
        self.decalogo_weights = {
            'P1': 0.12, 'P2': 0.11, 'P3': 0.10, 'P4': 0.09, 'P5': 0.08,
            'P6': 0.10, 'P7': 0.09, 'P8': 0.11, 'P9': 0.10, 'P10': 0.10
        }
        
        # Configuración de umbrales (Fase 2)
        self.satisfaction_thresholds = self._initialize_satisfaction_thresholds()
        
        # Métricas de procesamiento
        self.processing_metrics = {
            'total_processed': 0,
            'avg_processing_time': 0.0,
            'success_rate': 0.0
        }
    
    def process_pdt_evaluation(self, 
                              document_package: DocumentPackage,
                              pdt_context: PDTContext,
                              evaluation_questions: List[Dict[str, Any]]) -> DocumentPackage:
        """
        Procesa evaluación integral de PDT con los dos motores interdependientes
        """
        start_time = time.time()
        logger.info(f"Starting evaluation-driven processing for {pdt_context.municipality_name}")
        
        try:
            # Fase 1: Evaluación Inicial (Cálculo Ponderado Fundamental)
            logger.info("Phase 1: Initial weighted evaluation")
            initial_scores = self._calculate_initial_weighted_scores(evaluation_questions)
            
            # Fase 2: Determinación de Satisfacibilidad (Lógica Conjuntiva)
            logger.info("Phase 2: Satisfaction determination")
            satisfaction_status = self._determine_satisfaction_status(initial_scores)
            
            # Fase 3: Refinamiento Adaptativo (AdaptiveScoringEngine)
            logger.info("Phase 3: Adaptive scoring refinement")
            adaptive_results = self.adaptive_scoring_engine.predict_scores(
                pdt_context, document_package, initial_scores
            )
            
            # Fase 4: Generación de Recomendaciones Inteligentes (IntelligentRecommendationEngine)
            logger.info("Phase 4: Intelligent recommendations generation")
            intelligent_recommendations = self.intelligent_recommendation_engine.generate_recommendations(
                adaptive_results, pdt_context
            )
            
            # Integrar resultados en DocumentPackage
            document_package.adaptive_scoring_results = adaptive_results
            document_package.intelligent_recommendations = intelligent_recommendations
            document_package.pdt_context = pdt_context
            
            # Actualizar metadatos del header
            document_package.header.update({
                'evaluation_method': 'adaptive_scoring_with_recommendations',
                'initial_scores': initial_scores,
                'satisfaction_status': satisfaction_status,
                'processing_timestamp': datetime.now().isoformat(),
                'processing_time_seconds': time.time() - start_time,
                'adaptive_confidence': adaptive_results.model_confidence,
                'total_recommendations': intelligent_recommendations.total_recommendations,
                'high_priority_recommendations': intelligent_recommendations.high_priority_count
            })
            
            # Actualizar métricas
            self._update_processing_metrics(time.time() - start_time, True)
            
            logger.info(f"Evaluation-driven processing completed in {time.time() - start_time:.2f}s")
            logger.info(f"Generated {intelligent_recommendations.total_recommendations} recommendations "
                       f"({intelligent_recommendations.high_priority_count} high priority)")
            
            return document_package
            
        except Exception as e:
            logger.error(f"Evaluation-driven processing failed: {str(e)}")
            self._update_processing_metrics(time.time() - start_time, False)
            
            # Crear resultados fallback mínimos
            document_package.header.update({
                'evaluation_method': 'fallback',
                'error': str(e),
                'processing_timestamp': datetime.now().isoformat()
            })
            
            return document_package
    
    def _calculate_initial_weighted_scores(self, 
                                         evaluation_questions: List[Dict[str, Any]]) -> Dict[str, float]:
        """
        Fase 1: Implementa el cálculo jerárquico secuencial
        """
        scores = {
            'question_scores': {},
            'dimension_DE1': 0.0, 'dimension_DE2': 0.0, 'dimension_DE3': 0.0, 'dimension_DE4': 0.0,
            'decalogo_P1': 0.0, 'decalogo_P2': 0.0, 'decalogo_P3': 0.0, 'decalogo_P4': 0.0, 'decalogo_P5': 0.0,
            'decalogo_P6': 0.0, 'decalogo_P7': 0.0, 'decalogo_P8': 0.0, 'decalogo_P9': 0.0, 'decalogo_P10': 0.0,
            'global_score': 0.0
        }
        
        # Paso 1: Puntuación base por pregunta × factor de peso específico
        dimension_accumulator = {dim: {'total_weighted': 0.0, 'total_weight': 0.0} 
                               for dim in self.dimension_weights.keys()}
        decalogo_accumulator = {point: {'total_weighted': 0.0, 'total_weight': 0.0}
                              for point in self.decalogo_weights.keys()}
        
        for question in evaluation_questions:
            question_id = question.get('id', '')
            raw_score = float(question.get('score', 0.0))  # Puntuación base
            
            # Obtener peso específico de la pregunta
            weight_config = self.question_weights.get(question_id, {})
            question_weight = weight_config.get('weight', 1.0)
            
            # Multiplicar por factor de peso específico
            weighted_score = raw_score * question_weight
            scores['question_scores'][question_id] = weighted_score
            
            # Paso 2: Agregación por dimensión (DE1-DE4)
            dimension_mapping = weight_config.get('dimension', None)
            if dimension_mapping and dimension_mapping in dimension_accumulator:
                dimension_accumulator[dimension_mapping]['total_weighted'] += weighted_score
                dimension_accumulator[dimension_mapping]['total_weight'] += question_weight
            
            # Agregación por punto del Decálogo
            decalogo_mapping = weight_config.get('decalogo_point', None)
            if decalogo_mapping and decalogo_mapping in decalogo_accumulator:
                decalogo_accumulator[decalogo_mapping]['total_weighted'] += weighted_score
                decalogo_accumulator[decalogo_mapping]['total_weight'] += question_weight
        
        # Paso 3: Agregación ponderada por dimensión
        for dim_id, accumulator in dimension_accumulator.items():
            if accumulator['total_weight'] > 0:
                dimension_score = accumulator['total_weighted'] / accumulator['total_weight']
                scores[f'dimension_{dim_id}'] = min(1.0, max(0.0, dimension_score))
        
        # Paso 4: Agregación ponderada por punto del Decálogo
        for point_id, accumulator in decalogo_accumulator.items():
            if accumulator['total_weight'] > 0:
                point_score = accumulator['total_weighted'] / accumulator['total_weight']
                scores[f'decalogo_{point_id}'] = min(1.0, max(0.0, point_score))
        
        # Paso 5: Sumatoria ponderada global del PDT
        # Global por dimensiones
        global_by_dimensions = sum(
            scores[f'dimension_{dim_id}'] * weight 
            for dim_id, weight in self.dimension_weights.items()
        )
        
        # Global por puntos del Decálogo
        global_by_decalogo = sum(
            scores[f'decalogo_{point_id}'] * weight
            for point_id, weight in self.decalogo_weights.items()
        )
        
        # Promedio ponderado de ambos enfoques
        scores['global_score'] = (global_by_dimensions + global_by_decalogo) / 2.0
        
        logger.debug(f"Initial weighted scores calculated. Global: {scores['global_score']:.3f}")
        
        return scores
    
    def _determine_satisfaction_status(self, 
                                     initial_scores: Dict[str, float]) -> Dict[str, str]:
        """
        Fase 2: Implementa lógica conjuntiva para determinar satisfacibilidad
        """
        satisfaction_status = {}
        
        # Evaluación por dimensión
        for dim_id in self.dimension_weights.keys():
            score = initial_scores.get(f'dimension_{dim_id}', 0.0)
            thresholds = self.satisfaction_thresholds['dimensions'][dim_id]
            
            # Lógica conjuntiva: debe cumplir umbrales cuantitativos Y cualitativos
            if score >= thresholds['cumple_threshold']:
                # Verificar condiciones cualitativas adicionales
                qualitative_check = self._check_qualitative_conditions(dim_id, score)
                if qualitative_check:
                    satisfaction_status[f'dimension_{dim_id}'] = 'CUMPLE'
                else:
                    satisfaction_status[f'dimension_{dim_id}'] = 'CUMPLE_PARCIAL'
            elif score >= thresholds['cumple_parcial_threshold']:
                satisfaction_status[f'dimension_{dim_id}'] = 'CUMPLE_PARCIAL'
            else:
                satisfaction_status[f'dimension_{dim_id}'] = 'NO_CUMPLE'
        
        # Evaluación por punto del Decálogo
        for point_id in self.decalogo_weights.keys():
            score = initial_scores.get(f'decalogo_{point_id}', 0.0)
            thresholds = self.satisfaction_thresholds['decalogo'][point_id]
            
            if score >= thresholds['cumple_threshold']:
                qualitative_check = self._check_qualitative_conditions(point_id, score)
                if qualitative_check:
                    satisfaction_status[f'decalogo_{point_id}'] = 'CUMPLE'
                else:
                    satisfaction_status[f'decalogo_{point_id}'] = 'CUMPLE_PARCIAL'
            elif score >= thresholds['cumple_parcial_threshold']:
                satisfaction_status[f'decalogo_{point_id}'] = 'CUMPLE_PARCIAL'
            else:
                satisfaction_status[f'decalogo_{point_id}'] = 'NO_CUMPLE'
        
        # Evaluación global (lógica conjuntiva estricta)
        global_score = initial_scores.get('global_score', 0.0)
        dimension_compliance = [status for key, status in satisfaction_status.items() 
                              if key.startswith('dimension_')]
        decalogo_compliance = [status for key, status in satisfaction_status.items()
                             if key.startswith('decalogo_')]
        
        # Para CUMPLE global: todas las dimensiones deben ser CUMPLE o CUMPLE_PARCIAL
        # y al menos 80% de puntos del Decálogo deben ser CUMPLE
        cumple_dimensions = sum(1 for status in dimension_compliance if status in ['CUMPLE', 'CUMPLE_PARCIAL'])
        cumple_decalogo = sum(1 for status in decalogo_compliance if status == 'CUMPLE')
        
        if (cumple_dimensions == len(dimension_compliance) and 
            cumple_decalogo >= 0.8 * len(decalogo_compliance) and
            global_score >= 0.70):
            satisfaction_status['global'] = 'CUMPLE'
        elif (cumple_dimensions >= 0.75 * len(dimension_compliance) and
              cumple_decalogo >= 0.60 * len(decalogo_compliance) and
              global_score >= 0.50):
            satisfaction_status['global'] = 'CUMPLE_PARCIAL'
        else:
            satisfaction_status['global'] = 'NO_CUMPLE'
        
        logger.debug(f"Satisfaction determination completed. Global status: {satisfaction_status['global']}")
        
        return satisfaction_status
    
    def _check_qualitative_conditions(self, element_id: str, score: float) -> bool:
        """
        Verifica condiciones cualitativas adicionales para determinación de satisfacibilidad
        """
        # Implementar lógica cualitativa específica por elemento
        # Por ahora, una implementación simplificada basada en score
        
        # Condiciones más estrictas para elementos críticos
        critical_elements = ['DE1', 'DE3', 'P1', 'P10']
        
        if element_id in critical_elements:
            return score >= 0.80  # Umbral más alto para elementos críticos
        else:
            return score >= 0.70  # Umbral estándar
    
    def _initialize_question_weights(self) -> Dict[str, Dict[str, Any]]:
        """
        Inicializa pesos específicos por pregunta y mapeos a dimensiones/Decálogo
        """
        # Esta sería una configuración cargada desde base de datos o archivo
        return {
            'Q001': {'weight': 1.2, 'dimension': 'DE1', 'decalogo_point': 'P1'},
            'Q002': {'weight': 1.0, 'dimension': 'DE1', 'decalogo_point': 'P2'},
            'Q003': {'weight': 1.1, 'dimension': 'DE2', 'decalogo_point': 'P3'},
            'Q004': {'weight': 0.9, 'dimension': 'DE2', 'decalogo_point': 'P4'},
            'Q005': {'weight': 1.3, 'dimension': 'DE3', 'decalogo_point': 'P5'},
            # ... más configuraciones de ejemplo
            'Q006': {'weight': 1.1, 'dimension': 'DE3', 'decalogo_point': 'P6'},
            'Q007': {'weight': 1.0, 'dimension': 'DE4', 'decalogo_point': 'P7'},
            'Q008': {'weight': 1.2, 'dimension': 'DE4', 'decalogo_point': 'P8'},
            'Q009': {'weight': 1.1, 'dimension': 'DE1', 'decalogo_point': 'P9'},
            'Q010': {'weight': 1.3, 'dimension': 'DE2', 'decalogo_point': 'P10'}
        }
    
    def _initialize_satisfaction_thresholds(self) -> Dict[str, Dict[str, Dict[str, float]]]:
        """
        Inicializa umbrales de satisfacibilidad por dimensión y punto del Decálogo
        """
        return {
            'dimensions': {
                'DE1': {'cumple_threshold': 0.75, 'cumple_parcial_threshold': 0.50},
                'DE2': {'cumple_threshold': 0.70, 'cumple_parcial_threshold': 0.45},
                'DE3': {'cumple_threshold': 0.80, 'cumple_parcial_threshold': 0.55},
                'DE4': {'cumple_threshold': 0.65, 'cumple_parcial_threshold': 0.40}
            },
            'decalogo': {
                'P1': {'cumple_threshold': 0.75, 'cumple_parcial_threshold': 0.50},
                'P2': {'cumple_threshold': 0.70, 'cumple_parcial_threshold': 0.45},
                'P3': {'cumple_threshold': 0.72, 'cumple_parcial_threshold': 0.47},
                'P4': {'cumple_threshold': 0.68, 'cumple_parcial_threshold': 0.43},
                'P5': {'cumple_threshold': 0.73, 'cumple_parcial_threshold': 0.48},
                'P6': {'cumple_threshold': 0.71, 'cumple_parcial_threshold': 0.46},
                'P7': {'cumple_threshold': 0.74, 'cumple_parcial_threshold': 0.49},
                'P8': {'cumple_threshold': 0.69, 'cumple_parcial_threshold': 0.44},
                'P9': {'cumple_threshold': 0.76, 'cumple_parcial_threshold': 0.51},
                'P10': {'cumple_threshold': 0.67, 'cumple_parcial_threshold': 0.42}
            }
        }
    
    def _update_processing_metrics(self, processing_time: float, success: bool) -> None:
        """Actualiza métricas de procesamiento"""
        self.processing_metrics['total_processed'] += 1
        
        # Actualizar tiempo promedio de procesamiento
        total = self.processing_metrics['total_processed']
        current_avg = self.processing_metrics['avg_processing_time']
        self.processing_metrics['avg_processing_time'] = (
            (current_avg * (total - 1) + processing_time) / total
        )
        
        # Actualizar tasa de éxito
        if success:
            success_count = self.processing_metrics['success_rate'] * (total - 1) + 1
        else:
            success_count = self.processing_metrics['success_rate'] * (total - 1)
        
        self.processing_metrics['success_rate'] = success_count / total
    
    def get_system_status(self) -> Dict[str, Any]:
        """
        Devuelve el estado integral del sistema de evaluación dirigida
        """
        return {
            'evaluation_driven_processor': {
                'processing_metrics': self.processing_metrics,
                'total_questions_configured': len(self.question_weights),
                'active': True
            },
            'adaptive_scoring_engine': self.adaptive_scoring_engine.get_model_status(),
            'intelligent_recommendation_engine': {
                'templates_loaded': len(self.intelligent_recommendation_engine.recommendation_templates),
                'active': True
            },
            'integration_status': {
                'interdependent_engines_active': True,
                'data_flow_compatible': True,
                'version': '2.0.0'
            }
        }
    
    def train_adaptive_models(self, training_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Delega entrenamiento de modelos al AdaptiveScoringEngine
        """
        logger.info("Initiating adaptive model training")
        return self.adaptive_scoring_engine.train_models(training_data)