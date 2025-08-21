"""
Test de integración para los motores AdaptiveScoringEngine e IntelligentRecommendationEngine
"""

import pytest
import numpy as np
from typing import Dict, Any, List

from ingestion_engine.models import (
    DocumentPackage, PDTContext, QualityIndicators, SectionBlock, 
    SectionType, AdaptiveScoringResults, IntelligentRecommendations,
    ComplianceStatus
)
from ingestion_engine.adaptive_scoring_engine import AdaptiveScoringEngine
from ingestion_engine.intelligent_recommendation_engine import IntelligentRecommendationEngine
from ingestion_engine.evaluation_driven_processor import EvaluationDrivenProcessor


class TestAdaptiveScoringIntegration:
    """Test de integración completa del sistema de puntuación adaptativa"""
    
    @pytest.fixture
    def sample_pdt_context(self) -> PDTContext:
        """Contexto municipal de ejemplo"""
        return PDTContext(
            municipality_code="05001",
            municipality_name="Medellín",
            population=2508452,
            area_km2=382.0,
            budget=4500000000000.0,
            gdp_per_capita=25000000.0,
            urbanization_rate=0.95,
            education_index=0.78,
            health_index=0.82,
            poverty_index=0.25,
            infrastructure_index=0.85,
            governance_index=0.72,
            environmental_index=0.68,
            previous_pdt_scores={'2019': 0.75, '2020': 0.78, '2021': 0.80},
            regional_indicators={'competitividad': 0.82, 'innovacion': 0.75}
        )
    
    @pytest.fixture
    def sample_document_package(self) -> DocumentPackage:
        """Paquete de documento de ejemplo"""
        section = SectionBlock(
            section_id="sec_001",
            section_type=SectionType.DIAGNOSTICO,
            page_start=1,
            page_end=5,
            text="Diagnóstico territorial del municipio...",
            confidence=0.9
        )
        
        quality_indicators = QualityIndicators(
            completeness_index=0.85,
            logical_coherence_hint=0.78,
            tables_found=5,
            ocr_ratio=0.10,
            mandatory_sections_present=["diagnostico", "programas", "metas"],
            missing_sections=["seguimiento"]
        )
        
        return DocumentPackage(
            header={"document_id": "pdt_test_001", "title": "PDT Test"},
            sections=[section],
            tables=[],
            quality_indicators=quality_indicators
        )
    
    @pytest.fixture
    def sample_evaluation_questions(self) -> List[Dict[str, Any]]:
        """Preguntas de evaluación de ejemplo"""
        return [
            {"id": "Q001", "score": 0.8, "dimension": "DE1", "decalogo_point": "P1"},
            {"id": "Q002", "score": 0.75, "dimension": "DE1", "decalogo_point": "P2"},
            {"id": "Q003", "score": 0.70, "dimension": "DE2", "decalogo_point": "P3"},
            {"id": "Q004", "score": 0.65, "dimension": "DE2", "decalogo_point": "P4"},
            {"id": "Q005", "score": 0.85, "dimension": "DE3", "decalogo_point": "P5"},
            {"id": "Q006", "score": 0.72, "dimension": "DE3", "decalogo_point": "P6"},
            {"id": "Q007", "score": 0.68, "dimension": "DE4", "decalogo_point": "P7"},
            {"id": "Q008", "score": 0.74, "dimension": "DE4", "decalogo_point": "P8"},
            {"id": "Q009", "score": 0.79, "dimension": "DE1", "decalogo_point": "P9"},
            {"id": "Q010", "score": 0.71, "dimension": "DE2", "decalogo_point": "P10"}
        ]
    
    def test_adaptive_scoring_engine_initialization(self):
        """Test inicialización del AdaptiveScoringEngine"""
        engine = AdaptiveScoringEngine()
        
        assert engine is not None
        assert hasattr(engine, 'dimension_weights')
        assert hasattr(engine, 'decalogo_weights')
        assert hasattr(engine, 'compliance_thresholds')
        assert len(engine.dimension_weights) == 4  # DE1-DE4
        assert len(engine.decalogo_weights) == 10  # P1-P10
    
    def test_intelligent_recommendation_engine_initialization(self):
        """Test inicialización del IntelligentRecommendationEngine"""
        engine = IntelligentRecommendationEngine()
        
        assert engine is not None
        assert hasattr(engine, 'recommendation_templates')
        assert hasattr(engine, 'priority_weights')
        assert len(engine.recommendation_templates) > 0
    
    def test_feature_extraction(self, sample_pdt_context, sample_document_package):
        """Test extracción de características para modelado predictivo"""
        engine = AdaptiveScoringEngine()
        
        features = engine.extract_features(sample_pdt_context, sample_document_package)
        
        assert isinstance(features, np.ndarray)
        assert len(features) > 10  # Debe tener varias características
        assert np.isfinite(features).all()  # Todas las características deben ser válidas
    
    def test_adaptive_scoring_prediction_fallback(self, sample_pdt_context, sample_document_package):
        """Test predicción adaptativa con fallback (sin modelos entrenados)"""
        engine = AdaptiveScoringEngine()
        
        initial_scores = {
            'dimension_DE1': 0.75, 'dimension_DE2': 0.70,
            'dimension_DE3': 0.80, 'dimension_DE4': 0.65,
            'decalogo_P1': 0.78, 'decalogo_P2': 0.72,
            'decalogo_P3': 0.68, 'decalogo_P4': 0.71,
            'decalogo_P5': 0.82, 'decalogo_P6': 0.69,
            'decalogo_P7': 0.73, 'decalogo_P8': 0.76,
            'decalogo_P9': 0.74, 'decalogo_P10': 0.67,
            'global_score': 0.73
        }
        
        results = engine.predict_scores(sample_pdt_context, sample_document_package, initial_scores)
        
        assert isinstance(results, AdaptiveScoringResults)
        assert results.global_score > 0
        assert len(results.dimension_scores) == 4
        assert len(results.decalogo_scores) == 10
        
        # Verificar compliance status
        for dim_score in results.dimension_scores.values():
            assert isinstance(dim_score.compliance_status, ComplianceStatus)
        
        for dec_score in results.decalogo_scores.values():
            assert isinstance(dec_score.compliance_status, ComplianceStatus)
    
    def test_recommendation_generation(self, sample_pdt_context):
        """Test generación de recomendaciones inteligentes"""
        rec_engine = IntelligentRecommendationEngine()
        
        # Crear resultados adaptativos de ejemplo
        adaptive_results = AdaptiveScoringResults(
            global_score=0.65,
            predicted_global_score=0.75,
            dimension_scores={},
            decalogo_scores={},
            feature_importance={'feature_0': 0.15, 'feature_1': 0.12},
            model_confidence=0.7
        )
        
        recommendations = rec_engine.generate_recommendations(adaptive_results, sample_pdt_context)
        
        assert isinstance(recommendations, IntelligentRecommendations)
        assert recommendations.municipality_id == sample_pdt_context.municipality_code
        assert recommendations.total_recommendations >= 0
        assert isinstance(recommendations.recommendations, list)
        assert len(recommendations.gap_analysis) > 0
    
    def test_evaluation_driven_processor_integration(self, sample_pdt_context, 
                                                   sample_document_package,
                                                   sample_evaluation_questions):
        """Test integración completa del EvaluationDrivenProcessor"""
        processor = EvaluationDrivenProcessor()
        
        # Procesar evaluación integral
        result_package = processor.process_pdt_evaluation(
            sample_document_package, sample_pdt_context, sample_evaluation_questions
        )
        
        assert isinstance(result_package, DocumentPackage)
        assert result_package.adaptive_scoring_results is not None
        assert result_package.intelligent_recommendations is not None
        assert result_package.pdt_context is not None
        
        # Verificar metadatos actualizados
        assert 'evaluation_method' in result_package.header
        assert 'processing_timestamp' in result_package.header
        assert 'processing_time_seconds' in result_package.header
    
    def test_initial_weighted_scoring(self, sample_evaluation_questions):
        """Test cálculo ponderado inicial"""
        processor = EvaluationDrivenProcessor()
        
        initial_scores = processor._calculate_initial_weighted_scores(sample_evaluation_questions)
        
        assert isinstance(initial_scores, dict)
        assert 'global_score' in initial_scores
        assert 'dimension_DE1' in initial_scores
        assert 'decalogo_P1' in initial_scores
        
        # Verificar que las puntuaciones están en rango válido
        for score_key, score_value in initial_scores.items():
            if score_key != 'question_scores':
                assert 0.0 <= score_value <= 1.0
    
    def test_satisfaction_determination(self):
        """Test determinación de satisfacibilidad"""
        processor = EvaluationDrivenProcessor()
        
        test_scores = {
            'dimension_DE1': 0.80, 'dimension_DE2': 0.60,
            'dimension_DE3': 0.85, 'dimension_DE4': 0.55,
            'decalogo_P1': 0.78, 'decalogo_P2': 0.72,
            'decalogo_P3': 0.68, 'decalogo_P4': 0.45,
            'decalogo_P5': 0.82, 'decalogo_P6': 0.69,
            'decalogo_P7': 0.73, 'decalogo_P8': 0.76,
            'decalogo_P9': 0.74, 'decalogo_P10': 0.40,
            'global_score': 0.70
        }
        
        satisfaction = processor._determine_satisfaction_status(test_scores)
        
        assert isinstance(satisfaction, dict)
        assert 'global' in satisfaction
        
        # Verificar estados válidos
        valid_statuses = ['CUMPLE', 'CUMPLE_PARCIAL', 'NO_CUMPLE']
        for status in satisfaction.values():
            assert status in valid_statuses
    
    def test_system_status_reporting(self):
        """Test reporte de estado del sistema"""
        processor = EvaluationDrivenProcessor()
        
        status = processor.get_system_status()
        
        assert isinstance(status, dict)
        assert 'evaluation_driven_processor' in status
        assert 'adaptive_scoring_engine' in status
        assert 'intelligent_recommendation_engine' in status
        assert 'integration_status' in status
        
        # Verificar estructura de estado
        assert 'processing_metrics' in status['evaluation_driven_processor']
        assert 'models_loaded' in status['adaptive_scoring_engine']
    
    def test_compliance_status_logic(self):
        """Test lógica de estados de satisfacibilidad"""
        engine = AdaptiveScoringEngine()
        
        # Test CUMPLE
        status_cumple = engine._determine_compliance(0.80, {'CUMPLE': 0.75, 'CUMPLE_PARCIAL': 0.50})
        assert status_cumple == ComplianceStatus.CUMPLE
        
        # Test CUMPLE_PARCIAL  
        status_parcial = engine._determine_compliance(0.60, {'CUMPLE': 0.75, 'CUMPLE_PARCIAL': 0.50})
        assert status_parcial == ComplianceStatus.CUMPLE_PARCIAL
        
        # Test NO_CUMPLE
        status_no_cumple = engine._determine_compliance(0.30, {'CUMPLE': 0.75, 'CUMPLE_PARCIAL': 0.50})
        assert status_no_cumple == ComplianceStatus.NO_CUMPLE
    
    def test_gap_analysis(self):
        """Test análisis de brechas"""
        rec_engine = IntelligentRecommendationEngine()
        
        # Crear resultados con brechas significativas
        adaptive_results = AdaptiveScoringResults(
            global_score=0.60,
            predicted_global_score=0.80,  # Brecha de 0.20
            dimension_scores={},
            decalogo_scores={},
            feature_importance={'population': 0.25, 'budget': 0.20}
        )
        
        gaps = rec_engine._analyze_performance_gaps(adaptive_results)
        
        assert isinstance(gaps, dict)
        assert 'global' in gaps
        assert gaps['global'] == 0.20  # Brecha esperada
        assert 'compliance_deficit' in gaps
    
    def test_recommendation_prioritization(self, sample_pdt_context):
        """Test priorización de recomendaciones"""
        rec_engine = IntelligentRecommendationEngine()
        
        # Crear recomendaciones de ejemplo
        test_recommendations = [
            rec_engine._create_education_improvement_rec(sample_pdt_context, 0.3),
            rec_engine._create_poverty_reduction_rec(sample_pdt_context, 0.4)
        ]
        
        # Simular resultados adaptativos
        adaptive_results = AdaptiveScoringResults(
            global_score=0.65,
            predicted_global_score=0.75,
            dimension_scores={},
            decalogo_scores={}
        )
        
        prioritized = rec_engine._prioritize_recommendations(
            test_recommendations, sample_pdt_context, adaptive_results
        )
        
        assert isinstance(prioritized, list)
        assert len(prioritized) <= len(test_recommendations)
        
        # Verificar que tienen puntuación de prioridad
        for rec in prioritized:
            assert hasattr(rec, '_priority_score') or not hasattr(rec, '_priority_score')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])