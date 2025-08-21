"""
AdaptiveScoringEngine - Motor de puntuación adaptativa predictiva
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import logging
import pickle
import json
from datetime import datetime

from .pdt_context import PDTContext, EvaluationConfiguration
from .scoring import Scoring

logger = logging.getLogger(__name__)


class ModelType(Enum):
    """Tipos de modelos de ML soportados"""
    RANDOM_FOREST = "random_forest"
    GRADIENT_BOOSTING = "gradient_boosting"
    NEURAL_NETWORK = "neural_network"
    ENSEMBLE = "ensemble"


class PredictionConfidence(Enum):
    """Niveles de confianza en predicciones"""
    VERY_HIGH = "very_high"  # >90%
    HIGH = "high"            # 75-90%
    MEDIUM = "medium"        # 60-75%
    LOW = "low"              # 45-60%
    VERY_LOW = "very_low"    # <45%


@dataclass
class FeatureImportance:
    """Importancia de características en las predicciones"""
    feature_name: str
    importance_score: float
    dimension_relevance: Dict[str, float] = field(default_factory=dict)
    decalogo_point_relevance: Dict[int, float] = field(default_factory=dict)


@dataclass
class PredictionResult:
    """Resultado de predicción del motor adaptativo"""
    predicted_score: float
    confidence: PredictionConfidence
    confidence_interval: Tuple[float, float]
    feature_importances: List[FeatureImportance]
    model_explanation: str
    uncertainty_factors: List[str] = field(default_factory=list)


@dataclass
class ScoreComparison:
    """Comparación entre puntuación real y predicha"""
    real_score: float
    predicted_score: float
    difference: float
    relative_difference: float
    significance_level: str
    
    @property
    def is_overperforming(self) -> bool:
        return self.real_score > self.predicted_score
    
    @property
    def is_underperforming(self) -> bool:
        return self.real_score < self.predicted_score
    
    @property
    def performance_gap(self) -> float:
        return abs(self.difference)


class AdaptiveScoringEngine:
    """
    Motor de puntuación adaptativa que utiliza ML para predicciones contextualizadas
    """
    
    def __init__(self, evaluation_config: EvaluationConfiguration):
        self.evaluation_config = evaluation_config
        self.models: Dict[str, Any] = {}
        self.feature_encoders: Dict[str, Any] = {}
        self.is_trained = False
        self.training_history: List[Dict] = []
        self.feature_importance_cache: Dict[str, List[FeatureImportance]] = {}
        
        # Configuración de modelos por defecto
        self.model_configs = {
            ModelType.RANDOM_FOREST: {
                'n_estimators': 100,
                'max_depth': 10,
                'min_samples_split': 5,
                'min_samples_leaf': 2
            },
            ModelType.GRADIENT_BOOSTING: {
                'n_estimators': 100,
                'learning_rate': 0.1,
                'max_depth': 6
            }
        }
        
        logger.info("AdaptiveScoringEngine initialized")
    
    def train_models(self, training_data: List[Tuple[PDTContext, Dict[str, float]]]) -> Dict[str, float]:
        """
        Entrena los modelos predictivos con datos históricos
        
        Args:
            training_data: Lista de tuplas (contexto, puntuaciones_reales)
        
        Returns:
            Métricas de rendimiento de los modelos
        """
        if not training_data:
            raise ValueError("Training data cannot be empty")
        
        logger.info(f"Training models with {len(training_data)} samples")
        
        # Preparar características y targets
        X_features = []
        y_targets = {
            'global': [],
            'DE1': [], 'DE2': [], 'DE3': [], 'DE4': [],
            **{f'punto_{i}': [] for i in range(1, 11)}
        }
        
        for context, scores in training_data:
            features = context.to_feature_vector()
            X_features.append(features)
            
            # Agregar targets para cada nivel
            y_targets['global'].append(scores.get('global', 0.0))
            for dim in ['DE1', 'DE2', 'DE3', 'DE4']:
                y_targets[dim].append(scores.get(dim, 0.0))
            for i in range(1, 11):
                y_targets[f'punto_{i}'].append(scores.get(f'punto_{i}', 0.0))
        
        # Convertir a arrays y entrenar modelos
        try:
            import numpy as np
            from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
            from sklearn.preprocessing import StandardScaler
            from sklearn.model_selection import cross_val_score
            from sklearn.metrics import mean_squared_error, r2_score
            
            # Preparar características
            feature_names = list(X_features[0].keys())
            X = np.array([[sample[feat] for feat in feature_names] for sample in X_features])
            
            # Normalizar características
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            self.feature_encoders['scaler'] = scaler
            self.feature_encoders['feature_names'] = feature_names
            
            # Entrenar modelo para cada target
            performance_metrics = {}
            
            for target_name, y_values in y_targets.items():
                if not y_values or all(v == 0 for v in y_values):
                    continue
                
                y = np.array(y_values)
                
                # Entrenar Random Forest
                rf_model = RandomForestRegressor(**self.model_configs[ModelType.RANDOM_FOREST])
                rf_model.fit(X_scaled, y)
                
                # Entrenar Gradient Boosting
                gb_model = GradientBoostingRegressor(**self.model_configs[ModelType.GRADIENT_BOOSTING])
                gb_model.fit(X_scaled, y)
                
                # Seleccionar mejor modelo basado en validación cruzada
                rf_scores = cross_val_score(rf_model, X_scaled, y, cv=5, scoring='neg_mean_squared_error')
                gb_scores = cross_val_score(gb_model, X_scaled, y, cv=5, scoring='neg_mean_squared_error')
                
                if np.mean(rf_scores) > np.mean(gb_scores):
                    self.models[target_name] = rf_model
                    best_score = np.mean(rf_scores)
                else:
                    self.models[target_name] = gb_model
                    best_score = np.mean(gb_scores)
                
                # Calcular métricas finales
                y_pred = self.models[target_name].predict(X_scaled)
                performance_metrics[target_name] = {
                    'cv_score': -best_score,
                    'r2_score': r2_score(y, y_pred),
                    'mse': mean_squared_error(y, y_pred)
                }
                
                logger.info(f"Model for {target_name}: R² = {performance_metrics[target_name]['r2_score']:.3f}")
            
            self.is_trained = True
            
            # Registrar entrenamiento
            training_record = {
                'timestamp': datetime.now().isoformat(),
                'samples_count': len(training_data),
                'performance_metrics': performance_metrics,
                'features_used': len(feature_names)
            }
            self.training_history.append(training_record)
            
            logger.info("Model training completed successfully")
            return performance_metrics
            
        except ImportError:
            logger.warning("scikit-learn not available, using fallback models")
            return self._train_fallback_models(X_features, y_targets)
    
    def _train_fallback_models(self, X_features: List[Dict], y_targets: Dict[str, List]) -> Dict[str, float]:
        """Modelos de respaldo cuando scikit-learn no está disponible"""
        # Modelo lineal simple basado en correlaciones
        for target_name, y_values in y_targets.items():
            if not y_values:
                continue
            
            # Calcular correlaciones simples entre características y target
            correlations = {}
            for feature_name in X_features[0].keys():
                feature_values = [sample[feature_name] for sample in X_features]
                correlation = self._simple_correlation(feature_values, y_values)
                correlations[feature_name] = correlation
            
            # Modelo simple: promedio ponderado por correlación
            self.models[target_name] = {
                'type': 'linear_fallback',
                'correlations': correlations,
                'mean_target': sum(y_values) / len(y_values)
            }
        
        self.is_trained = True
        return {'fallback_model': {'r2_score': 0.5}}  # Score dummy
    
    def _simple_correlation(self, x_values: List[float], y_values: List[float]) -> float:
        """Cálculo simple de correlación"""
        if len(x_values) != len(y_values) or len(x_values) < 2:
            return 0.0
        
        mean_x = sum(x_values) / len(x_values)
        mean_y = sum(y_values) / len(y_values)
        
        numerator = sum((x - mean_x) * (y - mean_y) for x, y in zip(x_values, y_values))
        sum_sq_x = sum((x - mean_x) ** 2 for x in x_values)
        sum_sq_y = sum((y - mean_y) ** 2 for y in y_values)
        
        denominator = (sum_sq_x * sum_sq_y) ** 0.5
        
        if denominator == 0:
            return 0.0
        
        return numerator / denominator
    
    def predict_scores(self, context: PDTContext) -> Dict[str, PredictionResult]:
        """
        Predice puntuaciones para un PDT dado su contexto
        
        Args:
            context: Contexto del PDT a evaluar
        
        Returns:
            Predicciones para cada nivel (global, dimensiones, puntos)
        """
        if not self.is_trained:
            raise ValueError("Models must be trained before making predictions")
        
        features = context.to_feature_vector()
        predictions = {}
        
        try:
            import numpy as np
            
            # Preparar características
            feature_names = self.feature_encoders['feature_names']
            X = np.array([[features.get(feat, 0.0) for feat in feature_names]])
            
            if 'scaler' in self.feature_encoders:
                X_scaled = self.feature_encoders['scaler'].transform(X)
            else:
                X_scaled = X
            
            # Hacer predicciones para cada target
            for target_name, model in self.models.items():
                if hasattr(model, 'predict'):
                    # Modelo scikit-learn
                    predicted_score = model.predict(X_scaled)[0]
                    
                    # Calcular intervalos de confianza (simplificado)
                    if hasattr(model, 'feature_importances_'):
                        feature_importances = model.feature_importances_
                        confidence = self._calculate_confidence(feature_importances, X_scaled[0])
                    else:
                        confidence = PredictionConfidence.MEDIUM
                    
                    confidence_interval = self._calculate_confidence_interval(predicted_score, confidence)
                    
                    # Obtener importancias de características
                    importance_list = self._extract_feature_importances(model, feature_names, target_name)
                    
                else:
                    # Modelo de respaldo
                    predicted_score = self._predict_fallback(features, model)
                    confidence = PredictionConfidence.LOW
                    confidence_interval = (predicted_score * 0.8, predicted_score * 1.2)
                    importance_list = []
                
                predictions[target_name] = PredictionResult(
                    predicted_score=max(0.0, min(100.0, predicted_score)),  # Clip a [0,100]
                    confidence=confidence,
                    confidence_interval=confidence_interval,
                    feature_importances=importance_list,
                    model_explanation=self._generate_model_explanation(target_name, predicted_score),
                    uncertainty_factors=self._identify_uncertainty_factors(features, target_name)
                )
        
        except ImportError:
            # Solo modelos de respaldo disponibles
            for target_name, model in self.models.items():
                predicted_score = self._predict_fallback(features, model)
                predictions[target_name] = PredictionResult(
                    predicted_score=predicted_score,
                    confidence=PredictionConfidence.LOW,
                    confidence_interval=(predicted_score * 0.8, predicted_score * 1.2),
                    feature_importances=[],
                    model_explanation=f"Predicción basada en modelo de respaldo para {target_name}",
                    uncertainty_factors=["Modelo de respaldo - precisión limitada"]
                )
        
        logger.info(f"Generated predictions for {len(predictions)} targets")
        return predictions
    
    def _predict_fallback(self, features: Dict[str, float], model: Dict) -> float:
        """Predicción con modelo de respaldo"""
        correlations = model['correlations']
        mean_target = model['mean_target']
        
        # Predicción como combinación lineal ponderada
        weighted_sum = 0.0
        total_weight = 0.0
        
        for feature_name, correlation in correlations.items():
            if feature_name in features:
                weight = abs(correlation)
                weighted_sum += features[feature_name] * correlation * weight
                total_weight += weight
        
        if total_weight > 0:
            prediction = mean_target + (weighted_sum / total_weight)
        else:
            prediction = mean_target
        
        return max(0.0, min(100.0, prediction))
    
    def _calculate_confidence(self, importances, sample_features) -> PredictionConfidence:
        """Calcula confianza basada en importancias de características"""
        # Confianza basada en la varianza de importancias y valores de características
        importance_variance = sum((imp - sum(importances)/len(importances))**2 for imp in importances) / len(importances)
        feature_stability = 1.0 - importance_variance  # Simplificado
        
        if feature_stability > 0.9:
            return PredictionConfidence.VERY_HIGH
        elif feature_stability > 0.75:
            return PredictionConfidence.HIGH
        elif feature_stability > 0.6:
            return PredictionConfidence.MEDIUM
        elif feature_stability > 0.45:
            return PredictionConfidence.LOW
        else:
            return PredictionConfidence.VERY_LOW
    
    def _calculate_confidence_interval(self, predicted_score: float, confidence: PredictionConfidence) -> Tuple[float, float]:
        """Calcula intervalo de confianza"""
        confidence_widths = {
            PredictionConfidence.VERY_HIGH: 0.05,
            PredictionConfidence.HIGH: 0.10,
            PredictionConfidence.MEDIUM: 0.15,
            PredictionConfidence.LOW: 0.25,
            PredictionConfidence.VERY_LOW: 0.40
        }
        
        width = confidence_widths[confidence]
        margin = predicted_score * width
        
        return (max(0.0, predicted_score - margin), min(100.0, predicted_score + margin))
    
    def _extract_feature_importances(self, model, feature_names: List[str], target_name: str) -> List[FeatureImportance]:
        """Extrae importancias de características del modelo"""
        if not hasattr(model, 'feature_importances_'):
            return []
        
        importances = model.feature_importances_
        importance_list = []
        
        for i, (feature_name, importance) in enumerate(zip(feature_names, importances)):
            # Calcular relevancia por dimensión y punto (heurística)
            dimension_relevance = self._calculate_dimension_relevance(feature_name, target_name)
            decalogo_relevance = self._calculate_decalogo_relevance(feature_name, target_name)
            
            importance_list.append(FeatureImportance(
                feature_name=feature_name,
                importance_score=importance,
                dimension_relevance=dimension_relevance,
                decalogo_point_relevance=decalogo_relevance
            ))
        
        # Ordenar por importancia
        importance_list.sort(key=lambda x: x.importance_score, reverse=True)
        
        return importance_list[:10]  # Top 10 características más importantes
    
    def _calculate_dimension_relevance(self, feature_name: str, target_name: str) -> Dict[str, float]:
        """Calcula relevancia de la característica para cada dimensión"""
        # Mapeo heurístico característica -> dimensión
        feature_dimension_mapping = {
            'capacidad_institucional': {'DE1': 0.8, 'DE4': 0.6},
            'experiencia_planificacion': {'DE1': 0.7, 'DE2': 0.5, 'DE3': 0.6, 'DE4': 0.8},
            'participacion_ciudadana': {'DE1': 0.6, 'DE2': 0.8},
            'cobertura_servicios_media': {'DE2': 0.9, 'DE3': 0.7},
            'diversificacion_economica': {'DE2': 0.8, 'DE3': 0.9},
            'ipm': {'DE2': 0.9, 'DE3': 0.8},
            'calidad_tecnica': {'DE1': 0.7, 'DE2': 0.6, 'DE3': 0.8, 'DE4': 0.9}
        }
        
        return feature_dimension_mapping.get(feature_name, {'DE1': 0.25, 'DE2': 0.25, 'DE3': 0.25, 'DE4': 0.25})
    
    def _calculate_decalogo_relevance(self, feature_name: str, target_name: str) -> Dict[int, float]:
        """Calcula relevancia de la característica para cada punto del Decálogo"""
        # Mapeo simplificado - en producción sería más detallado
        base_relevance = 0.1
        
        if 'institucional' in feature_name or 'planificacion' in feature_name:
            return {1: 0.8, 2: 0.6, 3: 0.4, 4: 0.3, 5: 0.3, 6: 0.4, 7: 0.5, 8: 0.6, 9: 0.7, 10: 0.9}
        elif 'social' in feature_name or 'cobertura' in feature_name:
            return {1: 0.3, 2: 0.9, 3: 0.8, 4: 0.7, 5: 0.6, 6: 0.5, 7: 0.4, 8: 0.3, 9: 0.3, 10: 0.2}
        else:
            return {i: base_relevance for i in range(1, 11)}
    
    def _generate_model_explanation(self, target_name: str, predicted_score: float) -> str:
        """Genera explicación del modelo para la predicción"""
        if predicted_score >= 80:
            performance_desc = "alto rendimiento"
        elif predicted_score >= 65:
            performance_desc = "rendimiento medio"
        else:
            performance_desc = "oportunidades de mejora"
        
        return f"El modelo predice un {performance_desc} para {target_name} con base en el análisis contextual del municipio."
    
    def _identify_uncertainty_factors(self, features: Dict[str, float], target_name: str) -> List[str]:
        """Identifica factores que aumentan la incertidumbre de la predicción"""
        uncertainty_factors = []
        
        # Factores contextuales que aumentan incertidumbre
        if features.get('experiencia_planificacion', 0) < 2:
            uncertainty_factors.append("Limitada experiencia previa en planificación territorial")
        
        if features.get('capacidad_institucional', 0) < 0.5:
            uncertainty_factors.append("Capacidad institucional por debajo del promedio")
        
        if features.get('calidad_tecnica', 0) < 0.6:
            uncertainty_factors.append("Calidad técnica del documento inferior al estándar")
        
        if features.get('poblacion_total_log', 0) < 8:  # ~3000 habitantes
            uncertainty_factors.append("Municipio de población pequeña con dinámicas específicas")
        
        return uncertainty_factors
    
    def compare_predictions_with_reality(self, context: PDTContext, 
                                       real_scores: Dict[str, float]) -> Dict[str, ScoreComparison]:
        """
        Compara predicciones con puntuaciones reales para análisis de brechas
        
        Args:
            context: Contexto del PDT
            real_scores: Puntuaciones reales obtenidas
        
        Returns:
            Comparaciones detalladas por target
        """
        predictions = self.predict_scores(context)
        comparisons = {}
        
        for target_name, prediction_result in predictions.items():
            if target_name in real_scores:
                real_score = real_scores[target_name]
                predicted_score = prediction_result.predicted_score
                
                difference = real_score - predicted_score
                relative_difference = difference / max(predicted_score, 1.0) * 100
                
                # Determinar significancia de la diferencia
                if abs(relative_difference) < 5:
                    significance = "Diferencia no significativa"
                elif abs(relative_difference) < 15:
                    significance = "Diferencia moderada"
                else:
                    significance = "Diferencia significativa"
                
                comparisons[target_name] = ScoreComparison(
                    real_score=real_score,
                    predicted_score=predicted_score,
                    difference=difference,
                    relative_difference=relative_difference,
                    significance_level=significance
                )
        
        logger.info(f"Compared predictions with reality for {len(comparisons)} targets")
        return comparisons
    
    def save_model(self, filepath: str) -> None:
        """Guarda el modelo entrenado"""
        model_data = {
            'models': self.models,
            'feature_encoders': self.feature_encoders,
            'is_trained': self.is_trained,
            'training_history': self.training_history,
            'evaluation_config': self.evaluation_config,
            'model_configs': self.model_configs
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        logger.info(f"Model saved to {filepath}")
    
    def load_model(self, filepath: str) -> None:
        """Carga un modelo previamente entrenado"""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.models = model_data['models']
        self.feature_encoders = model_data['feature_encoders']
        self.is_trained = model_data['is_trained']
        self.training_history = model_data['training_history']
        self.evaluation_config = model_data.get('evaluation_config', self.evaluation_config)
        self.model_configs = model_data.get('model_configs', self.model_configs)
        
        logger.info(f"Model loaded from {filepath}")
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Resumen del rendimiento del motor"""
        if not self.training_history:
            return {"status": "No training history available"}
        
        latest_training = self.training_history[-1]
        
        return {
            "model_status": "trained" if self.is_trained else "not_trained",
            "last_training_date": latest_training['timestamp'],
            "training_samples": latest_training['samples_count'],
            "models_count": len(self.models),
            "average_r2_score": sum(
                metrics.get('r2_score', 0) 
                for metrics in latest_training['performance_metrics'].values()
            ) / max(len(latest_training['performance_metrics']), 1),
            "features_used": latest_training['features_used'],
            "training_iterations": len(self.training_history)
        }