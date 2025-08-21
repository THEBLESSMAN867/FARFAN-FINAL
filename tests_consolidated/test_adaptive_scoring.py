import unittest
import numpy as np
from datetime import datetime
from unittest.mock import Mock, patch

from src.adaptive_scoring_system import AdaptiveScoringSystem
from models.predictive_features import DocumentFeatures, MunicipalContext, MunicipalCategory, ConflictStatus, BorderType
from models.advanced_scoring import AdaptiveScoring, PredictiveScoring, PredictionConfidence
from models.scoring import Scoring


class TestAdaptiveScoringSystem(unittest.TestCase):
    """Test cases for the adaptive scoring system."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.adaptive_system = AdaptiveScoringSystem()
        
        # Sample document features
        self.sample_doc_features = DocumentFeatures(
            total_length=5000,
            word_count=800,
            paragraph_count=25,
            section_count=8,
            avg_sentence_length=15.5,
            lexical_diversity=0.65,
            readability_score=68.5,
            technical_term_density=0.12,
            section_completeness={'diagnostico': 0.8, 'vision': 0.9, 'objetivos': 0.7},
            missing_sections=['participacion'],
            structural_score=0.75,
            evidence_per_section={'diagnostico': 3, 'estrategias': 2},
            citation_count=5,
            reference_count=8,
            evidence_density=6.5,
            quantitative_indicators=12,
            qualitative_indicators=8,
            baseline_indicators=10,
            target_indicators=15,
            indicator_richness=0.72,
            budget_items_count=25,
            budget_detail_level=0.68,
            cost_per_objective={'obj1': 1000000, 'obj2': 1500000},
            financing_sources_count=4,
            dimension_balance={'social': 0.3, 'economica': 0.25, 'ambiental': 0.2, 'institucional': 0.25},
            thematic_coverage={'governance': 0.2, 'infrastructure': 0.3},
            content_entropy=1.85,
            planning_horizon_years=4,
            milestone_count=12,
            temporal_specificity=0.58
        )
        
        # Sample municipal context
        self.sample_municipal_context = MunicipalContext(
            total_population=25000,
            urban_population=15000,
            rural_population=10000,
            population_density=45.5,
            municipal_category=MunicipalCategory.QUINTA,
            department="Antioquia",
            region="Andina",
            total_area_km2=550.0,
            altitude_masl=1200,
            border_type=BorderType.INTERNO,
            conflict_status=ConflictStatus.LOW_CONFLICT,
            security_index=7.2,
            poverty_index=35.2,
            unsatisfied_basic_needs=28.5,
            development_index=0.65,
            mayor_education_level="profesional",
            planning_office_exists=True,
            previous_plan_experience=True,
            technical_staff_count=5,
            main_economic_activities=['agricultura', 'ganaderia', 'comercio'],
            budget_per_capita=200000.0,
            fiscal_performance=72.0
        )
    
    def test_adaptive_system_initialization(self):
        """Test adaptive system initialization."""
        self.assertIsInstance(self.adaptive_system, AdaptiveScoringSystem)
        self.assertFalse(self.adaptive_system.is_trained)
        self.assertEqual(len(self.adaptive_system.model_performance_history), 0)
    
    def test_document_features_validation(self):
        """Test document features model validation."""
        # Test valid features
        self.assertEqual(self.sample_doc_features.total_length, 5000)
        self.assertEqual(self.sample_doc_features.word_count, 800)
        self.assertAlmostEqual(self.sample_doc_features.structural_score, 0.75)
        
        # Test score ranges
        self.assertGreaterEqual(self.sample_doc_features.lexical_diversity, 0.0)
        self.assertLessEqual(self.sample_doc_features.lexical_diversity, 1.0)
        self.assertGreaterEqual(self.sample_doc_features.indicator_richness, 0.0)
        self.assertLessEqual(self.sample_doc_features.indicator_richness, 1.0)
    
    def test_municipal_context_validation(self):
        """Test municipal context model validation."""
        self.assertEqual(self.sample_municipal_context.total_population, 25000)
        self.assertEqual(self.sample_municipal_context.municipal_category, MunicipalCategory.QUINTA)
        self.assertEqual(self.sample_municipal_context.conflict_status, ConflictStatus.LOW_CONFLICT)
        self.assertTrue(self.sample_municipal_context.planning_office_exists)
    
    @patch('src.adaptive_scoring_system.PDTEvaluationSystem')
    @patch('ingestion_engine.feature_extractor.DocumentFeatureExtractor')
    @patch('ingestion_engine.feature_extractor.MunicipalContextExtractor')
    @patch('nlp_engine.predictive_engine.PredictiveModelEngine')
    def test_comprehensive_evaluation_untrained(self, mock_pred_engine, mock_mun_extractor, 
                                              mock_doc_extractor, mock_traditional_evaluator):
        """Test comprehensive evaluation without trained models."""
        # Setup mocks
        mock_traditional_evaluator.return_value.evaluate_comprehensive.return_value = {
            'final_score': 0.75,
            'completeness_score': 0.7,
            'coherence_score': 0.8,
            'quality_score': 0.75,
            'reliability_score': 0.8
        }
        
        mock_doc_extractor.return_value.extract_features.return_value = self.sample_doc_features
        mock_mun_extractor.return_value.extract_context.return_value = self.sample_municipal_context
        
        # Test data
        document_text = "Sample PDT document text..."
        document_structure = {'sections': {'diagnostico': 'content'}}
        municipal_data = {'name': 'Test Municipality', 'population': 25000}
        
        # Execute evaluation
        result = self.adaptive_system.evaluate_pdt_comprehensive(
            document_text, document_structure, municipal_data
        )
        
        # Assertions
        self.assertIsInstance(result, AdaptiveScoring)
        self.assertEqual(result.document_features, self.sample_doc_features)
        self.assertEqual(result.municipal_context, self.sample_municipal_context)
        self.assertGreater(result.processing_time_seconds, 0)
        self.assertIsNotNone(result.intelligent_recommendations)
    
    def test_training_data_preparation(self):
        """Test training data preparation."""
        training_data = [
            {
                'document_text': 'Sample document 1',
                'document_structure': {'sections': {'diagnostico': 'content1'}},
                'municipal_data': {'name': 'Municipality 1', 'population': 20000},
                'metadata': {},
                'final_score': 0.7
            },
            {
                'document_text': 'Sample document 2',
                'document_structure': {'sections': {'diagnostico': 'content2'}},
                'municipal_data': {'name': 'Municipality 2', 'population': 30000},
                'metadata': {},
                'final_score': 0.8
            }
        ]
        
        with patch.object(self.adaptive_system.document_feature_extractor, 'extract_features') as mock_doc_extract:
            with patch.object(self.adaptive_system.municipal_context_extractor, 'extract_context') as mock_mun_extract:
                with patch.object(self.adaptive_system.predictive_engine, 'train_models') as mock_train:
                    
                    mock_doc_extract.return_value = self.sample_doc_features
                    mock_mun_extract.return_value = self.sample_municipal_context
                    mock_train.return_value = {'random_forest': Mock()}
                    
                    # Execute training
                    success = self.adaptive_system.train_predictive_models(training_data)
                    
                    # Assertions
                    self.assertTrue(success)
                    self.assertTrue(self.adaptive_system.is_trained)
                    mock_train.assert_called_once()
    
    def test_feedback_processing(self):
        """Test feedback processing and model updating."""
        # Create mock evaluation result
        mock_predictive_scoring = PredictiveScoring(
            base_scoring=Scoring(
                evidence_id="test",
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
                final_score=0.75,
                quality_score=0.75,
                reliability_score=0.8
            ),
            predicted_score=0.78,
            prediction_confidence=PredictionConfidence.HIGH,
            confidence_score=0.85,
            feature_contributions={'structural_score': 0.3, 'evidence_density': 0.2},
            top_positive_features=['structural_score'],
            top_negative_features=['temporal_specificity'],
            model_used='random_forest',
            model_version='1.0',
            prediction_gap=0.03,
            gap_significance=0.03,
            gap_direction='over_prediction'
        )
        
        mock_evaluation_result = Mock()
        mock_evaluation_result.predictive_scoring = mock_predictive_scoring
        mock_evaluation_result.document_features = self.sample_doc_features
        mock_evaluation_result.municipal_context = self.sample_municipal_context
        
        # Process feedback
        actual_outcome = 0.82
        success = self.adaptive_system.update_model_with_feedback(
            mock_evaluation_result,
            actual_outcome,
            "Test feedback notes"
        )
        
        # Assertions
        self.assertTrue(success)
        self.assertEqual(len(self.adaptive_system.model_performance_history), 1)
        
        feedback_entry = self.adaptive_system.model_performance_history[0]
        self.assertEqual(feedback_entry['predicted_score'], 0.78)
        self.assertEqual(feedback_entry['actual_outcome'], 0.82)
        self.assertAlmostEqual(feedback_entry['prediction_error'], 0.04, places=2)
    
    def test_performance_summary(self):
        """Test performance summary generation."""
        # Add some mock feedback entries
        self.adaptive_system.model_performance_history = [
            {
                'predicted_score': 0.7,
                'actual_outcome': 0.75,
                'prediction_error': 0.05,
                'confidence_level': 0.8,
                'feedback_date': datetime.now()
            },
            {
                'predicted_score': 0.8,
                'actual_outcome': 0.78,
                'prediction_error': 0.02,
                'confidence_level': 0.85,
                'feedback_date': datetime.now()
            }
        ]
        
        performance = self.adaptive_system.get_performance_summary()
        
        # Assertions
        self.assertEqual(performance['total_evaluations'], 2)
        self.assertAlmostEqual(performance['average_prediction_error'], 0.035, places=3)
        self.assertAlmostEqual(performance['average_confidence'], 0.825, places=3)
        self.assertAlmostEqual(performance['model_accuracy'], 0.965, places=3)
        self.assertFalse(performance['is_trained'])
    
    def test_confidence_interval_calculation(self):
        """Test confidence interval calculation."""
        # Test with high confidence
        score = 0.75
        confidence = 0.9
        lower, upper = self.adaptive_system._calculate_confidence_interval(score, confidence)
        
        self.assertLessEqual(lower, score)
        self.assertGreaterEqual(upper, score)
        self.assertGreaterEqual(lower, 0.0)
        self.assertLessEqual(upper, 1.0)
        
        # Test with low confidence (wider interval)
        confidence_low = 0.3
        lower_low, upper_low = self.adaptive_system._calculate_confidence_interval(score, confidence_low)
        
        # Low confidence should result in wider interval
        self.assertLessEqual(lower_low, lower)
        self.assertGreaterEqual(upper_low, upper)
    
    def test_refined_score_calculation(self):
        """Test refined score calculation logic."""
        # Mock traditional scoring
        traditional = Mock()
        traditional.final_score = 0.7
        
        # Mock predictive scoring  
        predictive = Mock()
        predictive.predicted_score = 0.8
        predictive.confidence_score = 0.85
        
        # Test with untrained system
        refined = self.adaptive_system._calculate_refined_score(
            traditional, predictive, self.sample_doc_features, self.sample_municipal_context
        )
        self.assertEqual(refined, 0.7)  # Should return base score when untrained
        
        # Test with trained system
        self.adaptive_system.is_trained = True
        refined_trained = self.adaptive_system._calculate_refined_score(
            traditional, predictive, self.sample_doc_features, self.sample_municipal_context
        )
        
        # Should be between traditional and predicted, closer to traditional due to adjustment weight
        self.assertGreater(refined_trained, 0.7)
        self.assertLess(refined_trained, 0.8)
    
    def test_contextual_adjustments(self):
        """Test contextual adjustments for specific municipal characteristics."""
        # Test conflict adjustment
        conflict_context = MunicipalContext(
            total_population=25000,
            urban_population=15000,
            rural_population=10000,
            population_density=45.5,
            municipal_category=MunicipalCategory.QUINTA,
            department="Test",
            region="Test",
            total_area_km2=550.0,
            border_type=BorderType.INTERNO,
            conflict_status=ConflictStatus.HIGH_CONFLICT  # High conflict status
        )
        
        traditional = Mock()
        traditional.final_score = 0.8
        
        predictive = Mock()
        predictive.predicted_score = 0.8
        predictive.confidence_score = 0.9
        
        self.adaptive_system.is_trained = True
        refined = self.adaptive_system._calculate_refined_score(
            traditional, predictive, self.sample_doc_features, conflict_context
        )
        
        # Should be slightly reduced due to conflict status
        self.assertLess(refined, 0.8)
    
    def test_basic_recommendations_generation(self):
        """Test basic recommendations generation for untrained system."""
        recommendations = self.adaptive_system._generate_basic_recommendations(
            self.sample_doc_features, self.sample_municipal_context
        )
        
        self.assertIsNotNone(recommendations)
        self.assertGreaterEqual(len(recommendations.recommendations), 0)
        self.assertIsNotNone(recommendations.overall_assessment)
        self.assertIsInstance(recommendations.key_strengths, list)
        self.assertIsInstance(recommendations.critical_gaps, list)


class TestDocumentFeatures(unittest.TestCase):
    """Test cases for document features model."""
    
    def test_feature_ranges(self):
        """Test that feature values are within expected ranges."""
        features = DocumentFeatures(
            total_length=1000,
            word_count=150,
            paragraph_count=10,
            section_count=5,
            avg_sentence_length=12.0,
            lexical_diversity=0.6,
            readability_score=65.0,
            technical_term_density=0.1,
            structural_score=0.8,
            evidence_density=5.0,
            indicator_richness=0.7,
            budget_detail_level=0.6,
            content_entropy=1.5,
            planning_horizon_years=4,
            temporal_specificity=0.5
        )
        
        # Test ranges
        self.assertGreaterEqual(features.lexical_diversity, 0.0)
        self.assertLessEqual(features.lexical_diversity, 1.0)
        
        self.assertGreaterEqual(features.readability_score, 0.0)
        self.assertLessEqual(features.readability_score, 100.0)
        
        self.assertGreaterEqual(features.structural_score, 0.0)
        self.assertLessEqual(features.structural_score, 1.0)
        
        self.assertGreaterEqual(features.planning_horizon_years, 1)
        self.assertLessEqual(features.planning_horizon_years, 20)


class TestMunicipalContext(unittest.TestCase):
    """Test cases for municipal context model."""
    
    def test_context_validation(self):
        """Test municipal context validation."""
        context = MunicipalContext(
            total_population=50000,
            urban_population=35000,
            rural_population=15000,
            population_density=75.5,
            municipal_category=MunicipalCategory.TERCERA,
            department="Antioquia",
            region="Andina",
            total_area_km2=665.0,
            border_type=BorderType.INTERNO,
            conflict_status=ConflictStatus.NONE
        )
        
        # Basic validations
        self.assertEqual(context.total_population, 50000)
        self.assertEqual(context.urban_population + context.rural_population, 50000)
        self.assertEqual(context.municipal_category, MunicipalCategory.TERCERA)
        self.assertEqual(context.conflict_status, ConflictStatus.NONE)
    
    def test_optional_fields(self):
        """Test optional fields in municipal context."""
        context = MunicipalContext(
            total_population=20000,
            urban_population=12000,
            rural_population=8000,
            population_density=40.0,
            municipal_category=MunicipalCategory.SEXTA,
            department="Test",
            region="Test",
            total_area_km2=500.0,
            border_type=BorderType.INTERNO,
            conflict_status=ConflictStatus.NONE,
            poverty_index=45.5,
            development_index=0.52,
            technical_staff_count=3
        )
        
        self.assertEqual(context.poverty_index, 45.5)
        self.assertEqual(context.development_index, 0.52)
        self.assertEqual(context.technical_staff_count, 3)


if __name__ == '__main__':
    unittest.main()