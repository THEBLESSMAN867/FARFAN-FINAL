"""
Motor de Puntuación Adaptativa (AdaptiveScoringEngine)
Implementa modelado predictivo basado en datos históricos y contexto municipal
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import pickle
import json
from pathlib import Path

try:
    from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
    from sklearn.model_selection import train_test_split, cross_val_score
    from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
    from sklearn.preprocessing import StandardScaler, RobustScaler
    from sklearn.feature_selection import SelectKBest, f_regression
    SKLEARN_AVAILABLE = True
except ImportError:
    logging.warning("scikit-learn not available. AdaptiveScoringEngine will use fallback implementations.")
    SKLEARN_AVAILABLE = False

from .models import (
    PDTContext, AdaptiveScoringResults, DimensionScore, DecalogoPointScore,
    ComplianceStatus, DocumentPackage
)

logger = logging.getLogger(__name__)


class AdaptiveScoringEngine:
    """
    Motor de Puntuación Adaptativa que predice puntuaciones basándose en:
    - Contexto municipal granular (PDTContext) 
    - Datos históricos de evaluaciones
    - Características documentales extraídas
    """
    
    def __init__(self, models_path: str = "models/adaptive_scoring"):
        self.models_path = Path(models_path)
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        # Inicializar modelos predictivos
        self.dimension_models = {}
        self.decalogo_models = {}
        self.global_model = None
        
        # Preprocesadores
        self.feature_scaler = StandardScaler() if SKLEARN_AVAILABLE else None
        self.feature_selector = None
        
        # Configuración de modelos
        self.model_config = {
            'n_estimators': 100,
            'max_depth': 10,
            'min_samples_split': 5,
            'min_samples_leaf': 2,
            'random_state': 42
        }
        
        # Métricas de importancia
        self.feature_importance = {}
        self.model_performance = {}
        
        # Umbrales de satisfacibilidad
        self.compliance_thresholds = {
            'DE1': {'CUMPLE': 0.75, 'CUMPLE_PARCIAL': 0.50},
            'DE2': {'CUMPLE': 0.70, 'CUMPLE_PARCIAL': 0.45},
            'DE3': {'CUMPLE': 0.80, 'CUMPLE_PARCIAL': 0.55},
            'DE4': {'CUMPLE': 0.65, 'CUMPLE_PARCIAL': 0.40},
            'DECALOGO': {
                'P1': {'CUMPLE': 0.75, 'CUMPLE_PARCIAL': 0.50},
                'P2': {'CUMPLE': 0.70, 'CUMPLE_PARCIAL': 0.45},
                'P3': {'CUMPLE': 0.72, 'CUMPLE_PARCIAL': 0.47},
                'P4': {'CUMPLE': 0.68, 'CUMPLE_PARCIAL': 0.43},
                'P5': {'CUMPLE': 0.73, 'CUMPLE_PARCIAL': 0.48},
                'P6': {'CUMPLE': 0.71, 'CUMPLE_PARCIAL': 0.46},
                'P7': {'CUMPLE': 0.74, 'CUMPLE_PARCIAL': 0.49},
                'P8': {'CUMPLE': 0.69, 'CUMPLE_PARCIAL': 0.44},
                'P9': {'CUMPLE': 0.76, 'CUMPLE_PARCIAL': 0.51},
                'P10': {'CUMPLE': 0.67, 'CUMPLE_PARCIAL': 0.42}
            }
        }
        
        # Ponderaciones jerárquicas
        self.dimension_weights = {'DE1': 0.30, 'DE2': 0.25, 'DE3': 0.25, 'DE4': 0.20}
        self.decalogo_weights = {
            'P1': 0.12, 'P2': 0.11, 'P3': 0.10, 'P4': 0.09, 'P5': 0.08,
            'P6': 0.10, 'P7': 0.09, 'P8': 0.11, 'P9': 0.10, 'P10': 0.10
        }
        
        self.load_models()
    
    def extract_features(self, pdt_context: PDTContext, 
                        document_package: DocumentPackage) -> np.ndarray:
        """
        Extrae características granulares para el modelado predictivo
        """
        features = []
        
        # Características contextuales municipales
        features.extend([
            pdt_context.population,
            pdt_context.area_km2,
            np.log1p(pdt_context.budget) if pdt_context.budget > 0 else 0,
            pdt_context.gdp_per_capita,
            pdt_context.urbanization_rate,
            pdt_context.education_index,
            pdt_context.health_index,
            pdt_context.poverty_index,
            pdt_context.infrastructure_index,
            pdt_context.governance_index,
            pdt_context.environmental_index
        ])
        
        # Características documentales
        qi = document_package.quality_indicators
        features.extend([
            qi.completeness_index,
            qi.logical_coherence_hint,
            qi.tables_found,
            qi.ocr_ratio,
            len(qi.mandatory_sections_present),
            len(qi.missing_sections),
            len(document_package.sections),
            len(document_package.tables)
        ])
        
        # Características históricas (si disponibles)
        if pdt_context.previous_pdt_scores:
            prev_scores = list(pdt_context.previous_pdt_scores.values())
            features.extend([
                np.mean(prev_scores) if prev_scores else 0.0,
                np.std(prev_scores) if len(prev_scores) > 1 else 0.0,
                max(prev_scores) if prev_scores else 0.0,
                min(prev_scores) if prev_scores else 0.0
            ])
        else:
            features.extend([0.0, 0.0, 0.0, 0.0])
        
        # Características regionales
        if pdt_context.regional_indicators:
            regional_values = list(pdt_context.regional_indicators.values())
            features.extend([
                np.mean(regional_values) if regional_values else 0.0,
                len(regional_values)
            ])
        else:
            features.extend([0.0, 0])
        
        return np.array(features, dtype=np.float32)
    
    def train_models(self, training_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Entrena modelos predictivos usando datos históricos
        """
        if not SKLEARN_AVAILABLE:
            logger.warning("Cannot train models without scikit-learn")
            return {'status': 'failed', 'reason': 'scikit-learn not available'}
        
        logger.info(f"Training adaptive scoring models with {len(training_data)} samples")
        
        try:
            # Preparar datos
            X_features = []
            y_dimensions = {dim: [] for dim in self.dimension_weights.keys()}
            y_decalogo = {point: [] for point in self.decalogo_weights.keys()}
            y_global = []
            
            for sample in training_data:
                # Extraer características usando modelos Pydantic
                try:
                    context = PDTContext(**sample['pdt_context'])
                    
                    # Handle DocumentPackage creation with proper validation
                    package_data = sample['document_package']
                    if 'quality_indicators' not in package_data:
                        from .models import QualityIndicators
                        package_data['quality_indicators'] = QualityIndicators(
                            completeness_index=0.5,
                            logical_coherence_hint=0.5,
                            tables_found=0,
                            ocr_ratio=0.0
                        )
                    
                    package = DocumentPackage(**package_data)
                    features = self.extract_features(context, package)
                    X_features.append(features)
                except Exception as e:
                    logger.warning(f"Skipping invalid training sample: {str(e)}")
                    continue
                
                # Extraer etiquetas objetivo
                scores = sample['scores']
                for dim in self.dimension_weights.keys():
                    y_dimensions[dim].append(scores.get(f'dimension_{dim}', 0.0))
                
                for point in self.decalogo_weights.keys():
                    y_decalogo[point].append(scores.get(f'decalogo_{point}', 0.0))
                
                y_global.append(scores.get('global_score', 0.0))
            
            X = np.array(X_features)
            
            # Normalización de características
            X_scaled = self.feature_scaler.fit_transform(X)
            
            # Selección de características
            self.feature_selector = SelectKBest(f_regression, k=min(15, X.shape[1]))
            X_selected = self.feature_selector.fit_transform(X_scaled, y_global)
            
            training_results = {}
            
            # Entrenar modelos por dimensión
            for dim, scores in y_dimensions.items():
                if len(set(scores)) > 1:  # Verificar variabilidad
                    model = RandomForestRegressor(**self.model_config)
                    model.fit(X_selected, scores)
                    
                    # Validación cruzada
                    cv_scores = cross_val_score(model, X_selected, scores, cv=5, scoring='r2')
                    
                    self.dimension_models[dim] = model
                    self.model_performance[f'dimension_{dim}'] = {
                        'r2_mean': np.mean(cv_scores),
                        'r2_std': np.std(cv_scores),
                        'feature_importance': model.feature_importances_.tolist()
                    }
                    
                    training_results[f'dimension_{dim}'] = {
                        'r2_score': np.mean(cv_scores),
                        'samples': len(scores)
                    }
            
            # Entrenar modelos por punto del Decálogo
            for point, scores in y_decalogo.items():
                if len(set(scores)) > 1:
                    model = GradientBoostingRegressor(**self.model_config)
                    model.fit(X_selected, scores)
                    
                    cv_scores = cross_val_score(model, X_selected, scores, cv=5, scoring='r2')
                    
                    self.decalogo_models[point] = model
                    self.model_performance[f'decalogo_{point}'] = {
                        'r2_mean': np.mean(cv_scores),
                        'r2_std': np.std(cv_scores),
                        'feature_importance': model.feature_importances_.tolist()
                    }
                    
                    training_results[f'decalogo_{point}'] = {
                        'r2_score': np.mean(cv_scores),
                        'samples': len(scores)
                    }
            
            # Entrenar modelo global
            if len(set(y_global)) > 1:
                self.global_model = RandomForestRegressor(**self.model_config)
                self.global_model.fit(X_selected, y_global)
                
                cv_scores = cross_val_score(self.global_model, X_selected, y_global, cv=5, scoring='r2')
                self.model_performance['global'] = {
                    'r2_mean': np.mean(cv_scores),
                    'r2_std': np.std(cv_scores),
                    'feature_importance': self.global_model.feature_importances_.tolist()
                }
                
                training_results['global'] = {
                    'r2_score': np.mean(cv_scores),
                    'samples': len(y_global)
                }
            
            # Calcular importancia de características
            self._calculate_feature_importance()
            
            # Guardar modelos
            self.save_models()
            
            logger.info(f"Training completed successfully. Models trained: {len(training_results)}")
            
            return {
                'status': 'success',
                'models_trained': len(training_results),
                'performance_summary': training_results,
                'feature_importance': self.feature_importance
            }
            
        except Exception as e:
            logger.error(f"Training failed: {str(e)}")
            return {'status': 'failed', 'reason': str(e)}
    
    def predict_scores(self, pdt_context: PDTContext, 
                      document_package: DocumentPackage,
                      initial_scores: Dict[str, float]) -> AdaptiveScoringResults:
        """
        Genera predicciones adaptativas basadas en contexto y datos históricos
        """
        logger.info(f"Generating adaptive predictions for municipality {pdt_context.municipality_name}")
        
        try:
            # Extraer características
            features = self.extract_features(pdt_context, document_package)
            
            if self.feature_scaler and self.feature_selector:
                features_scaled = self.feature_scaler.transform(features.reshape(1, -1))
                features_selected = self.feature_selector.transform(features_scaled)
            else:
                features_selected = features.reshape(1, -1)
            
            # Predicciones por dimensión
            dimension_scores = {}
            for dim_id in self.dimension_weights.keys():
                raw_score = initial_scores.get(f'dimension_{dim_id}', 0.0)
                
                if dim_id in self.dimension_models and SKLEARN_AVAILABLE:
                    predicted_score = self.dimension_models[dim_id].predict(features_selected)[0]
                    predicted_score = np.clip(predicted_score, 0.0, 1.0)
                else:
                    predicted_score = raw_score  # Fallback
                
                # Calcular puntuación ponderada
                weighted_score = raw_score * self.dimension_weights[dim_id]
                
                # Determinar estado de satisfacibilidad
                compliance_status = self._determine_compliance(
                    predicted_score, self.compliance_thresholds[dim_id]
                )
                
                dimension_scores[dim_id] = DimensionScore(
                    dimension_id=dim_id,
                    raw_score=raw_score,
                    weighted_score=weighted_score,
                    predicted_score=predicted_score,
                    compliance_status=compliance_status,
                    contributing_questions={},  # Se poblaría con datos reales
                    quality_metrics={},
                    confidence_level=self.model_performance.get(f'dimension_{dim_id}', {}).get('r2_mean', 1.0)
                )
            
            # Predicciones por punto del Decálogo
            decalogo_scores = {}
            for point_id in self.decalogo_weights.keys():
                raw_score = initial_scores.get(f'decalogo_{point_id}', 0.0)
                
                if point_id in self.decalogo_models and SKLEARN_AVAILABLE:
                    predicted_score = self.decalogo_models[point_id].predict(features_selected)[0]
                    predicted_score = np.clip(predicted_score, 0.0, 1.0)
                else:
                    predicted_score = raw_score
                
                weighted_score = raw_score * self.decalogo_weights[point_id]
                
                compliance_status = self._determine_compliance(
                    predicted_score, self.compliance_thresholds['DECALOGO'][point_id]
                )
                
                decalogo_scores[point_id] = DecalogoPointScore(
                    point_id=point_id,
                    raw_score=raw_score,
                    weighted_score=weighted_score,
                    predicted_score=predicted_score,
                    compliance_status=compliance_status,
                    dimension_contributions={},
                    thresholds=self.compliance_thresholds['DECALOGO'][point_id],
                    confidence_level=self.model_performance.get(f'decalogo_{point_id}', {}).get('r2_mean', 1.0)
                )
            
            # Predicción global
            global_raw = sum(dim.weighted_score for dim in dimension_scores.values())
            
            if self.global_model and SKLEARN_AVAILABLE:
                global_predicted = self.global_model.predict(features_selected)[0]
                global_predicted = np.clip(global_predicted, 0.0, 1.0)
            else:
                global_predicted = global_raw
            
            # Calcular confianza del modelo
            model_confidence = self._calculate_model_confidence(features_selected)
            
            # Métricas de calidad de predicción
            prediction_quality = {
                'feature_coverage': np.sum(features != 0) / len(features),
                'historical_data_available': len(pdt_context.previous_pdt_scores) > 0,
                'context_completeness': self._assess_context_completeness(pdt_context),
                'model_agreement': self._calculate_model_agreement(dimension_scores, decalogo_scores)
            }
            
            results = AdaptiveScoringResults(
                global_score=global_raw,
                predicted_global_score=global_predicted,
                dimension_scores=dimension_scores,
                decalogo_scores=decalogo_scores,
                feature_importance=self.feature_importance,
                model_confidence=model_confidence,
                prediction_quality_metrics=prediction_quality
            )
            
            logger.info(f"Adaptive scoring completed. Global score: {global_raw:.3f} → {global_predicted:.3f}")
            
            return results
            
        except Exception as e:
            logger.error(f"Prediction failed: {str(e)}")
            # Devolver resultados fallback
            return self._create_fallback_results(initial_scores)
    
    def _determine_compliance(self, score: float, thresholds: Dict[str, float]) -> ComplianceStatus:
        """Determina el estado de satisfacibilidad basado en umbrales"""
        if score >= thresholds['CUMPLE']:
            return ComplianceStatus.CUMPLE
        elif score >= thresholds['CUMPLE_PARCIAL']:
            return ComplianceStatus.CUMPLE_PARCIAL
        else:
            return ComplianceStatus.NO_CUMPLE
    
    def _calculate_feature_importance(self) -> None:
        """Calcula la importancia agregada de características"""
        if not SKLEARN_AVAILABLE:
            return
        
        importance_scores = {}
        model_count = 0
        
        # Agregar importancias de todos los modelos
        for model_name, model in {**self.dimension_models, **self.decalogo_models}.items():
            if hasattr(model, 'feature_importances_'):
                importances = model.feature_importances_
                for i, importance in enumerate(importances):
                    feature_name = f'feature_{i}'
                    if feature_name not in importance_scores:
                        importance_scores[feature_name] = 0.0
                    importance_scores[feature_name] += importance
                model_count += 1
        
        # Incluir modelo global
        if self.global_model and hasattr(self.global_model, 'feature_importances_'):
            importances = self.global_model.feature_importances_
            for i, importance in enumerate(importances):
                feature_name = f'feature_{i}'
                if feature_name not in importance_scores:
                    importance_scores[feature_name] = 0.0
                importance_scores[feature_name] += importance
            model_count += 1
        
        # Promediar importancias
        if model_count > 0:
            for feature_name in importance_scores:
                importance_scores[feature_name] /= model_count
        
        self.feature_importance = importance_scores
    
    def _calculate_model_confidence(self, features: np.ndarray) -> float:
        """Calcula la confianza agregada del modelo"""
        if not self.model_performance:
            return 0.5
        
        r2_scores = [perf.get('r2_mean', 0) for perf in self.model_performance.values()]
        return float(np.mean([max(0, score) for score in r2_scores]))
    
    def _assess_context_completeness(self, context: PDTContext) -> float:
        """Evalúa la completitud del contexto municipal"""
        total_fields = 0
        complete_fields = 0
        
        for field_name, field_value in asdict(context).items():
            if not field_name.startswith('_'):
                total_fields += 1
                if field_value is not None and field_value != 0:
                    complete_fields += 1
        
        return complete_fields / total_fields if total_fields > 0 else 0.0
    
    def _calculate_model_agreement(self, dim_scores: Dict, dec_scores: Dict) -> float:
        """Calcula el acuerdo entre predicciones de diferentes modelos"""
        all_predictions = []
        
        for score_obj in dim_scores.values():
            if hasattr(score_obj, 'predicted_score'):
                all_predictions.append(score_obj.predicted_score)
        
        for score_obj in dec_scores.values():
            if hasattr(score_obj, 'predicted_score'):
                all_predictions.append(score_obj.predicted_score)
        
        if len(all_predictions) < 2:
            return 1.0
        
        return 1.0 - (np.std(all_predictions) / np.mean(all_predictions)) if np.mean(all_predictions) > 0 else 0.0
    
    def _create_fallback_results(self, initial_scores: Dict[str, float]) -> AdaptiveScoringResults:
        """Crea resultados fallback cuando falla la predicción"""
        dimension_scores = {}
        for dim_id in self.dimension_weights.keys():
            score = initial_scores.get(f'dimension_{dim_id}', 0.0)
            dimension_scores[dim_id] = DimensionScore(
                dimension_id=dim_id,
                raw_score=score,
                weighted_score=score * self.dimension_weights[dim_id],
                predicted_score=score,
                compliance_status=ComplianceStatus.NO_CUMPLE,
                confidence_level=0.5
            )
        
        decalogo_scores = {}
        for point_id in self.decalogo_weights.keys():
            score = initial_scores.get(f'decalogo_{point_id}', 0.0)
            decalogo_scores[point_id] = DecalogoPointScore(
                point_id=point_id,
                raw_score=score,
                weighted_score=score * self.decalogo_weights[point_id],
                predicted_score=score,
                compliance_status=ComplianceStatus.NO_CUMPLE,
                confidence_level=0.5
            )
        
        return AdaptiveScoringResults(
            global_score=sum(initial_scores.values()) / len(initial_scores) if initial_scores else 0.0,
            predicted_global_score=0.0,
            dimension_scores=dimension_scores,
            decalogo_scores=decalogo_scores,
            model_confidence=0.0,
            analysis_timestamp=datetime.now()
        )
    
    def save_models(self) -> bool:
        """Guarda modelos entrenados en disco"""
        try:
            # Guardar modelos de dimensiones
            for dim, model in self.dimension_models.items():
                model_path = self.models_path / f"dimension_{dim}_model.pkl"
                with open(model_path, 'wb') as f:
                    pickle.dump(model, f)
            
            # Guardar modelos del Decálogo
            for point, model in self.decalogo_models.items():
                model_path = self.models_path / f"decalogo_{point}_model.pkl"
                with open(model_path, 'wb') as f:
                    pickle.dump(model, f)
            
            # Guardar modelo global
            if self.global_model:
                with open(self.models_path / "global_model.pkl", 'wb') as f:
                    pickle.dump(self.global_model, f)
            
            # Guardar preprocesadores
            if self.feature_scaler:
                with open(self.models_path / "feature_scaler.pkl", 'wb') as f:
                    pickle.dump(self.feature_scaler, f)
            
            if self.feature_selector:
                with open(self.models_path / "feature_selector.pkl", 'wb') as f:
                    pickle.dump(self.feature_selector, f)
            
            # Guardar metadatos
            metadata = {
                'feature_importance': self.feature_importance,
                'model_performance': self.model_performance,
                'compliance_thresholds': self.compliance_thresholds,
                'dimension_weights': self.dimension_weights,
                'decalogo_weights': self.decalogo_weights,
                'model_config': self.model_config,
                'saved_at': datetime.now().isoformat()
            }
            
            with open(self.models_path / "metadata.json", 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Models saved to {self.models_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save models: {str(e)}")
            return False
    
    def load_models(self) -> bool:
        """Carga modelos desde disco"""
        try:
            metadata_path = self.models_path / "metadata.json"
            if not metadata_path.exists():
                logger.info("No existing models found. Using default configuration.")
                return False
            
            # Cargar metadatos
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            
            self.feature_importance = metadata.get('feature_importance', {})
            self.model_performance = metadata.get('model_performance', {})
            
            # Cargar modelos de dimensiones
            for dim in self.dimension_weights.keys():
                model_path = self.models_path / f"dimension_{dim}_model.pkl"
                if model_path.exists():
                    with open(model_path, 'rb') as f:
                        self.dimension_models[dim] = pickle.load(f)
            
            # Cargar modelos del Decálogo
            for point in self.decalogo_weights.keys():
                model_path = self.models_path / f"decalogo_{point}_model.pkl"
                if model_path.exists():
                    with open(model_path, 'rb') as f:
                        self.decalogo_models[point] = pickle.load(f)
            
            # Cargar modelo global
            global_path = self.models_path / "global_model.pkl"
            if global_path.exists():
                with open(global_path, 'rb') as f:
                    self.global_model = pickle.load(f)
            
            # Cargar preprocesadores
            scaler_path = self.models_path / "feature_scaler.pkl"
            if scaler_path.exists() and SKLEARN_AVAILABLE:
                with open(scaler_path, 'rb') as f:
                    self.feature_scaler = pickle.load(f)
            
            selector_path = self.models_path / "feature_selector.pkl"
            if selector_path.exists() and SKLEARN_AVAILABLE:
                with open(selector_path, 'rb') as f:
                    self.feature_selector = pickle.load(f)
            
            logger.info(f"Models loaded from {self.models_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load models: {str(e)}")
            return False
    
    def get_model_status(self) -> Dict[str, Any]:
        """Devuelve el estado actual de los modelos"""
        return {
            'models_loaded': {
                'dimension_models': len(self.dimension_models),
                'decalogo_models': len(self.decalogo_models),
                'global_model': self.global_model is not None
            },
            'performance_metrics': self.model_performance,
            'feature_importance': self.feature_importance,
            'sklearn_available': SKLEARN_AVAILABLE,
            'models_path': str(self.models_path)
        }