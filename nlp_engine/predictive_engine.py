from typing import Dict, List, Optional, Any, Tuple
import logging
import numpy as np
import pandas as pd
from datetime import datetime
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib

from models.predictive_features import DocumentFeatures, MunicipalContext, PredictiveModel, FeatureImportance
from models.advanced_scoring import (
    PredictiveScoring, IntelligentRecommendations, IntelligentRecommendation,
    AdaptiveScoring, PredictionConfidence, RecommendationType
)
from models.scoring import Scoring

logger = logging.getLogger(__name__)


class FeaturePreprocessor:
    """Preprocesses features for machine learning models."""
    
    def __init__(self):
        """Initialize the preprocessor."""
        self.scalers = {}
        self.encoders = {}
        self.feature_names = []
        
    def fit_transform(self, document_features: List[DocumentFeatures],
                     municipal_contexts: List[MunicipalContext]) -> np.ndarray:
        """Fit preprocessors and transform features."""
        # Convert features to dataframe
        feature_df = self._features_to_dataframe(document_features, municipal_contexts)
        
        # Store feature names
        self.feature_names = feature_df.columns.tolist()
        
        # Preprocess numerical features
        numerical_cols = feature_df.select_dtypes(include=[np.number]).columns
        categorical_cols = feature_df.select_dtypes(exclude=[np.number]).columns
        
        # Scale numerical features
        for col in numerical_cols:
            scaler = StandardScaler()
            feature_df[col] = scaler.fit_transform(feature_df[[col]])
            self.scalers[col] = scaler
        
        # Encode categorical features
        for col in categorical_cols:
            encoder = LabelEncoder()
            feature_df[col] = encoder.fit_transform(feature_df[col].astype(str))
            self.encoders[col] = encoder
        
        return feature_df.values
    
    def transform(self, document_features: List[DocumentFeatures],
                  municipal_contexts: List[MunicipalContext]) -> np.ndarray:
        """Transform features using fitted preprocessors."""
        # Convert features to dataframe
        feature_df = self._features_to_dataframe(document_features, municipal_contexts)
        
        # Apply transformations
        numerical_cols = feature_df.select_dtypes(include=[np.number]).columns
        categorical_cols = feature_df.select_dtypes(exclude=[np.number]).columns
        
        # Scale numerical features
        for col in numerical_cols:
            if col in self.scalers:
                feature_df[col] = self.scalers[col].transform(feature_df[[col]])
        
        # Encode categorical features
        for col in categorical_cols:
            if col in self.encoders:
                try:
                    feature_df[col] = self.encoders[col].transform(feature_df[col].astype(str))
                except ValueError:
                    # Handle unknown categories
                    feature_df[col] = 0
        
        return feature_df.values
    
    def _features_to_dataframe(self, document_features: List[DocumentFeatures],
                              municipal_contexts: List[MunicipalContext]) -> pd.DataFrame:
        """Convert features to pandas DataFrame."""
        data = []
        
        for doc_feat, mun_ctx in zip(document_features, municipal_contexts):
            # Document features
            row = {
                'total_length': doc_feat.total_length,
                'word_count': doc_feat.word_count,
                'avg_sentence_length': doc_feat.avg_sentence_length,
                'lexical_diversity': doc_feat.lexical_diversity,
                'readability_score': doc_feat.readability_score,
                'technical_term_density': doc_feat.technical_term_density,
                'structural_score': doc_feat.structural_score,
                'evidence_density': doc_feat.evidence_density,
                'indicator_richness': doc_feat.indicator_richness,
                'budget_detail_level': doc_feat.budget_detail_level,
                'content_entropy': doc_feat.content_entropy,
                'planning_horizon_years': doc_feat.planning_horizon_years,
                'temporal_specificity': doc_feat.temporal_specificity,
                
                # Municipal context features
                'total_population': mun_ctx.total_population,
                'population_density': mun_ctx.population_density,
                'municipal_category': mun_ctx.municipal_category.value,
                'total_area_km2': mun_ctx.total_area_km2,
                'border_type': mun_ctx.border_type.value,
                'conflict_status': mun_ctx.conflict_status.value,
                'poverty_index': mun_ctx.poverty_index or 0,
                'development_index': mun_ctx.development_index or 0,
                'planning_office_exists': int(mun_ctx.planning_office_exists),
                'previous_plan_experience': int(mun_ctx.previous_plan_experience),
                'budget_per_capita': mun_ctx.budget_per_capita or 0,
            }
            
            data.append(row)
        
        return pd.DataFrame(data)


class PredictiveModelEngine:
    """
    Advanced predictive modeling engine for PDT evaluation.
    Implements multiple ML algorithms for score prediction and refinement.
    """
    
    def __init__(self):
        """Initialize the predictive engine."""
        self.models = {}
        self.preprocessor = FeaturePreprocessor()
        self.trained_models = {}
        self.model_performance = {}
        
    def train_models(self, training_data: List[Dict[str, Any]]) -> Dict[str, PredictiveModel]:
        """
        Train predictive models on historical data.
        
        Args:
            training_data: List of training samples with features and targets
            
        Returns:
            Dictionary of trained models
        """
        logger.info(f"Training predictive models on {len(training_data)} samples")
        
        # Prepare training data
        X, y, feature_names = self._prepare_training_data(training_data)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Train multiple models
        models_config = {
            'random_forest': RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                random_state=42
            ),
            'gradient_boosting': GradientBoostingRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=42
            )
        }
        
        trained_models = {}
        
        for model_name, model in models_config.items():
            logger.info(f"Training {model_name}")
            
            # Train model
            model.fit(X_train, y_train)
            
            # Evaluate model
            y_pred = model.predict(X_test)
            
            # Calculate performance metrics
            performance = {
                'mae': mean_absolute_error(y_test, y_pred),
                'rmse': np.sqrt(mean_squared_error(y_test, y_pred)),
                'r2': r2_score(y_test, y_pred),
                'accuracy': 1 - mean_absolute_error(y_test, y_pred)  # Simple accuracy approximation
            }
            
            # Cross-validation scores
            cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='r2')
            
            # Feature importance
            if hasattr(model, 'feature_importances_'):
                feature_importance = [
                    FeatureImportance(
                        feature_name=feature_names[i],
                        importance_score=importance,
                        feature_type=self._get_feature_type(feature_names[i]),
                        category=self._get_feature_category(feature_names[i])
                    )
                    for i, importance in enumerate(model.feature_importances_)
                ]
            else:
                feature_importance = []
            
            # Create PredictiveModel instance
            predictive_model = PredictiveModel(
                model_id=f"pdt_scorer_{model_name}",
                model_type=model_name,
                version="1.0",
                training_date=datetime.now(),
                training_samples=len(X_train),
                validation_samples=len(X_test),
                accuracy=min(1.0, performance['accuracy']),
                precision=min(1.0, performance['r2']),  # Using R² as proxy
                recall=min(1.0, performance['r2']),
                f1_score=min(1.0, performance['r2']),
                mae=performance['mae'],
                rmse=performance['rmse'],
                r2_score=performance['r2'],
                feature_importance=feature_importance,
                hyperparameters={str(k): str(v) for k, v in model.get_params().items()},
                feature_selection=feature_names,
                target_variable="final_score",
                evaluation_criteria=["completeness", "coherence", "evidence_quality"],
                cross_validation_scores=cv_scores.tolist()
            )
            
            # Store trained model
            self.trained_models[model_name] = model
            self.model_performance[model_name] = performance
            trained_models[model_name] = predictive_model
            
            logger.info(f"{model_name} - R²: {performance['r2']:.3f}, MAE: {performance['mae']:.3f}")
        
        # Save best model
        best_model_name = max(self.model_performance.keys(), 
                            key=lambda x: self.model_performance[x]['r2'])
        self.best_model = best_model_name
        
        logger.info(f"Training completed. Best model: {best_model_name}")
        return trained_models
    
    def predict_score(self, document_features: DocumentFeatures,
                     municipal_context: MunicipalContext,
                     model_name: Optional[str] = None) -> PredictiveScoring:
        """
        Generate predictive scoring for a PDT.
        
        Args:
            document_features: Extracted document features
            municipal_context: Municipal context data
            model_name: Specific model to use (optional)
            
        Returns:
            PredictiveScoring: Predictive results
        """
        # Use best model if not specified
        if model_name is None:
            model_name = getattr(self, 'best_model', 'random_forest')
        
        if model_name not in self.trained_models:
            raise ValueError(f"Model {model_name} not trained")
        
        logger.info(f"Generating prediction using {model_name}")
        
        # Prepare features
        X = self.preprocessor.transform([document_features], [municipal_context])
        
        # Generate prediction
        model = self.trained_models[model_name]
        predicted_score = float(model.predict(X)[0])
        predicted_score = max(0.0, min(1.0, predicted_score))  # Ensure valid range
        
        # Calculate confidence based on model performance and feature consistency
        confidence_score = self._calculate_confidence(
            document_features, municipal_context, predicted_score, model_name
        )
        
        # Map confidence score to level
        prediction_confidence = self._map_confidence_level(confidence_score)
        
        # Calculate feature contributions (for tree-based models)
        feature_contributions = self._calculate_feature_contributions(
            X, model, self.preprocessor.feature_names
        )
        
        # Identify top contributing features
        top_positive = sorted(
            [(k, v) for k, v in feature_contributions.items() if v > 0],
            key=lambda x: x[1], reverse=True
        )[:5]
        
        top_negative = sorted(
            [(k, v) for k, v in feature_contributions.items() if v < 0],
            key=lambda x: abs(x[1]), reverse=True
        )[:5]
        
        # Create dummy base scoring for gap calculation
        base_score = 0.5  # This would come from traditional scoring in real implementation
        
        return PredictiveScoring(
            base_scoring=Scoring(
                evidence_id="temp",
                scoring_method="weighted_sum",
                confidence_level="medium",
                completeness_metrics={
                    'information_coverage': 0.7,
                    'required_elements_present': 8,
                    'total_required_elements': 10,
                    'completeness_percentage': 80.0
                },
                coherence_metrics={
                    'logical_consistency': 0.8,
                    'semantic_coherence': 0.7,
                    'structural_coherence': 0.6,
                    'temporal_coherence': 0.7,
                    'overall_coherence': 0.7
                },
                final_score=base_score,
                quality_score=0.75,
                reliability_score=0.8
            ),
            predicted_score=predicted_score,
            prediction_confidence=prediction_confidence,
            confidence_score=confidence_score,
            feature_contributions=feature_contributions,
            top_positive_features=[f[0] for f in top_positive],
            top_negative_features=[f[0] for f in top_negative],
            model_used=model_name,
            model_version="1.0",
            prediction_gap=predicted_score - base_score,
            gap_significance=abs(predicted_score - base_score),
            gap_direction=self._get_gap_direction(predicted_score, base_score)
        )
    
    def generate_recommendations(self, 
                               predictive_scoring: PredictiveScoring,
                               document_features: DocumentFeatures,
                               municipal_context: MunicipalContext) -> IntelligentRecommendations:
        """
        Generate intelligent recommendations based on predictive analysis.
        
        Args:
            predictive_scoring: Predictive scoring results
            document_features: Document features
            municipal_context: Municipal context
            
        Returns:
            IntelligentRecommendations: Generated recommendations
        """
        logger.info("Generating intelligent recommendations")
        
        recommendations = []
        
        # Analyze gaps and generate recommendations
        feature_contributions = predictive_scoring.feature_contributions
        
        # Structural recommendations
        if document_features.structural_score < 0.7:
            recommendations.append(
                IntelligentRecommendation(
                    recommendation_id="struct_001",
                    recommendation_type=RecommendationType.STRUCTURAL,
                    title="Mejorar completitud estructural del documento",
                    description="El documento presenta deficiencias en varias secciones obligatorias que afectan significativamente la evaluación.",
                    rationale=f"Score estructural actual: {document_features.structural_score:.2f}. Secciones faltantes: {len(document_features.missing_sections)}",
                    priority_score=0.85,
                    expected_impact=0.15,
                    confidence=PredictionConfidence.HIGH,
                    implementation_difficulty=0.3,
                    estimated_effort_hours=40,
                    required_expertise=["Planificación territorial", "Redacción técnica"],
                    supporting_features=["structural_score", "section_completeness"],
                    actionable_steps=[
                        "Revisar secciones obligatorias del PDT",
                        "Completar secciones faltantes identificadas",
                        "Verificar coherencia entre secciones",
                        "Validar estructura con normativa vigente"
                    ],
                    target_sections=document_features.missing_sections
                )
            )
        
        # Evidence recommendations
        if document_features.evidence_density < 5.0:  # Less than 5 evidence per 1000 words
            recommendations.append(
                IntelligentRecommendation(
                    recommendation_id="evid_001",
                    recommendation_type=RecommendationType.EVIDENCE,
                    title="Fortalecer respaldo evidencial del plan",
                    description="El documento requiere mayor evidencia que respalde las afirmaciones y propuestas planteadas.",
                    rationale=f"Densidad de evidencia actual: {document_features.evidence_density:.1f} por 1000 palabras",
                    priority_score=0.75,
                    expected_impact=0.12,
                    confidence=PredictionConfidence.HIGH,
                    implementation_difficulty=0.5,
                    estimated_effort_hours=60,
                    required_expertise=["Investigación", "Análisis de datos", "Documentación"],
                    supporting_features=["evidence_density", "citation_count"],
                    actionable_steps=[
                        "Incorporar más referencias a fuentes oficiales",
                        "Agregar datos estadísticos que respalden el diagnóstico",
                        "Incluir estudios previos relevantes",
                        "Referenciar experiencias exitosas de otros municipios"
                    ],
                    target_sections=["diagnostico", "estrategias", "programas"]
                )
            )
        
        # Indicator recommendations
        if document_features.indicator_richness < 0.5:
            recommendations.append(
                IntelligentRecommendation(
                    recommendation_id="ind_001",
                    recommendation_type=RecommendationType.INDICATORS,
                    title="Enriquecer sistema de indicadores",
                    description="El plan necesita un sistema de indicadores más robusto para el seguimiento y evaluación.",
                    rationale=f"Riqueza de indicadores actual: {document_features.indicator_richness:.2f}",
                    priority_score=0.80,
                    expected_impact=0.18,
                    confidence=PredictionConfidence.HIGH,
                    implementation_difficulty=0.6,
                    estimated_effort_hours=80,
                    required_expertise=["Estadística", "Monitoreo y evaluación", "Indicadores sociales"],
                    supporting_features=["indicator_richness", "quantitative_indicators"],
                    actionable_steps=[
                        "Definir indicadores cuantitativos específicos",
                        "Establecer líneas base para cada indicador",
                        "Definir metas claras y medibles",
                        "Especificar fuentes de información para cada indicador"
                    ],
                    target_sections=["objetivos", "programas", "seguimiento"]
                )
            )
        
        # Budget recommendations
        if document_features.budget_detail_level < 0.6:
            recommendations.append(
                IntelligentRecommendation(
                    recommendation_id="budg_001",
                    recommendation_type=RecommendationType.BUDGET,
                    title="Detallar información presupuestal",
                    description="El componente presupuestal requiere mayor nivel de detalle y especificidad.",
                    rationale=f"Nivel de detalle presupuestal: {document_features.budget_detail_level:.2f}",
                    priority_score=0.70,
                    expected_impact=0.10,
                    confidence=PredictionConfidence.MEDIUM,
                    implementation_difficulty=0.7,
                    estimated_effort_hours=120,
                    required_expertise=["Finanzas públicas", "Presupuesto municipal", "Costos"],
                    supporting_features=["budget_detail_level", "financing_sources_count"],
                    actionable_steps=[
                        "Desagregar costos por programa y proyecto",
                        "Especificar fuentes de financiación detalladas",
                        "Incluir cronograma de ejecución presupuestal",
                        "Validar costos con precios de mercado actuales"
                    ],
                    target_sections=["presupuesto", "proyectos", "programas"]
                )
            )
        
        # Context-specific recommendations
        if municipal_context.conflict_status != "ninguno":
            recommendations.append(
                IntelligentRecommendation(
                    recommendation_id="ctx_001",
                    recommendation_type=RecommendationType.CONTENT,
                    title="Incorporar enfoque de construcción de paz",
                    description="Dado el contexto de conflicto del municipio, es importante integrar estrategias de construcción de paz.",
                    rationale=f"Municipio con estatus de conflicto: {municipal_context.conflict_status}",
                    priority_score=0.90,
                    expected_impact=0.20,
                    confidence=PredictionConfidence.HIGH,
                    implementation_difficulty=0.4,
                    estimated_effort_hours=50,
                    required_expertise=["Construcción de paz", "Desarrollo territorial", "Participación social"],
                    supporting_features=["conflict_status"],
                    actionable_steps=[
                        "Incluir programas de reconciliación y convivencia",
                        "Incorporar enfoque diferencial en estrategias",
                        "Definir mecanismos de participación inclusiva",
                        "Establecer alianzas con organizaciones de paz"
                    ],
                    target_sections=["diagnostico", "estrategias", "participacion"]
                )
            )
        
        # Sort recommendations by priority
        recommendations.sort(key=lambda x: x.priority_score, reverse=True)
        
        # Create prioritized list
        prioritized_recommendations = [r.recommendation_id for r in recommendations]
        
        # Generate quick wins and roadmap
        quick_wins = [r.recommendation_id for r in recommendations 
                     if r.implementation_difficulty <= 0.3 and r.expected_impact >= 0.1]
        
        medium_term = [r.recommendation_id for r in recommendations
                      if 0.3 < r.implementation_difficulty <= 0.6]
        
        long_term = [r.recommendation_id for r in recommendations
                    if r.implementation_difficulty > 0.6]
        
        # Generate overall assessment
        overall_score = predictive_scoring.predicted_score
        if overall_score >= 0.8:
            assessment = "Plan de excelente calidad con pocos ajustes necesarios"
        elif overall_score >= 0.6:
            assessment = "Plan de buena calidad que requiere mejoras específicas"
        elif overall_score >= 0.4:
            assessment = "Plan con potencial que necesita fortalecimiento significativo"
        else:
            assessment = "Plan con deficiencias importantes que requiere reestructuración"
        
        return IntelligentRecommendations(
            pdt_id="current_pdt",
            recommendations=recommendations,
            prioritized_recommendations=prioritized_recommendations,
            overall_assessment=assessment,
            key_strengths=predictive_scoring.top_positive_features[:3],
            critical_gaps=predictive_scoring.top_negative_features[:3],
            performance_percentile=None,  # Would calculate based on historical data
            similar_municipalities=[],   # Would find based on context similarity
            quick_wins=quick_wins,
            medium_term_goals=medium_term,
            long_term_aspirations=long_term
        )
    
    def _prepare_training_data(self, training_data: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray, List[str]]:
        """Prepare training data for ML models."""
        document_features = [item['document_features'] for item in training_data]
        municipal_contexts = [item['municipal_context'] for item in training_data]
        targets = [item['target_score'] for item in training_data]
        
        # Fit and transform features
        X = self.preprocessor.fit_transform(document_features, municipal_contexts)
        y = np.array(targets)
        
        return X, y, self.preprocessor.feature_names
    
    def _get_feature_type(self, feature_name: str) -> str:
        """Categorize feature by type."""
        document_features = [
            'total_length', 'word_count', 'avg_sentence_length', 'lexical_diversity',
            'readability_score', 'technical_term_density', 'structural_score',
            'evidence_density', 'indicator_richness', 'budget_detail_level',
            'content_entropy', 'planning_horizon_years', 'temporal_specificity'
        ]
        
        if feature_name in document_features:
            return "document"
        else:
            return "municipal"
    
    def _get_feature_category(self, feature_name: str) -> str:
        """Categorize feature by category."""
        categories = {
            'textual': ['total_length', 'word_count', 'avg_sentence_length'],
            'complexity': ['lexical_diversity', 'readability_score', 'technical_term_density'],
            'structure': ['structural_score'],
            'evidence': ['evidence_density'],
            'indicators': ['indicator_richness'],
            'budget': ['budget_detail_level'],
            'content': ['content_entropy'],
            'temporal': ['planning_horizon_years', 'temporal_specificity'],
            'demographic': ['total_population', 'population_density'],
            'administrative': ['municipal_category'],
            'geographic': ['total_area_km2', 'border_type'],
            'socioeconomic': ['poverty_index', 'development_index'],
            'institutional': ['planning_office_exists', 'previous_plan_experience']
        }
        
        for category, features in categories.items():
            if feature_name in features:
                return category
        
        return "other"
    
    def _calculate_confidence(self, document_features: DocumentFeatures,
                            municipal_context: MunicipalContext,
                            predicted_score: float, model_name: str) -> float:
        """Calculate prediction confidence score."""
        # Base confidence on model performance
        model_performance = self.model_performance.get(model_name, {})
        base_confidence = model_performance.get('r2', 0.5)
        
        # Adjust based on feature quality
        feature_quality_factors = [
            document_features.structural_score,
            min(1.0, document_features.evidence_density / 10),  # Normalize evidence density
            document_features.indicator_richness,
            document_features.temporal_specificity
        ]
        
        avg_feature_quality = np.mean(feature_quality_factors)
        
        # Combine base confidence with feature quality
        confidence_score = (base_confidence * 0.7) + (avg_feature_quality * 0.3)
        
        return max(0.0, min(1.0, confidence_score))
    
    def _map_confidence_level(self, confidence_score: float) -> PredictionConfidence:
        """Map numerical confidence to categorical level."""
        if confidence_score >= 0.85:
            return PredictionConfidence.VERY_HIGH
        elif confidence_score >= 0.7:
            return PredictionConfidence.HIGH
        elif confidence_score >= 0.5:
            return PredictionConfidence.MEDIUM
        elif confidence_score >= 0.3:
            return PredictionConfidence.LOW
        else:
            return PredictionConfidence.VERY_LOW
    
    def _calculate_feature_contributions(self, X: np.ndarray, model: Any,
                                       feature_names: List[str]) -> Dict[str, float]:
        """Calculate feature contributions to prediction."""
        contributions = {}
        
        if hasattr(model, 'feature_importances_'):
            # For tree-based models, use feature importance
            for i, importance in enumerate(model.feature_importances_):
                if i < len(feature_names):
                    contributions[feature_names[i]] = float(importance)
        
        return contributions
    
    def _get_gap_direction(self, predicted: float, actual: float) -> str:
        """Determine the direction of prediction gap."""
        gap = predicted - actual
        if gap > 0.05:
            return "over_prediction"
        elif gap < -0.05:
            return "under_prediction"
        else:
            return "minimal"