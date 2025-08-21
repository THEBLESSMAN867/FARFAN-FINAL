"""
Unit tests for EmbeddingsPDTProcessor
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
from typing import List, Optional

# Mock the imports that might not be available
try:
    from ingestion_engine.embeddings_pdt_processor import EmbeddingsPDTProcessor
    from ingestion_engine.models import (
        EmbeddingsProcessingConfig, EncodingDetectionResult, 
        ComplianceStatus, PDTContext, DocumentPackage, QualityIndicators
    )
    IMPORTS_AVAILABLE = True
except ImportError as e:
    print(f"Import error: {e}")
    # Create mock classes for testing
    class EmbeddingsPDTProcessor:
        def __init__(self, config=None):
            pass
    
    class EmbeddingsProcessingConfig:
        def __init__(self):
            self.epsilon = 1e-12
    
    IMPORTS_AVAILABLE = False


class TestEmbeddingsPDTProcessor:
    """Test cases for EmbeddingsPDTProcessor"""

    def setup_method(self):
        """Set up test fixtures"""
        if not IMPORTS_AVAILABLE:
            return
        self.config = EmbeddingsProcessingConfig()
        self.processor = EmbeddingsPDTProcessor(self.config)

    def test_initialization(self):
        """Test processor initialization"""
        if not IMPORTS_AVAILABLE:
            print("⚠️  Skipping initialization test - imports not available")
            return
        assert self.processor is not None
        assert self.processor.config is not None

    def test_shannon_entropy_weights_empty_input(self):
        """Test Shannon entropy calculation with empty input"""
        empty_features = np.array([]).reshape(0, 0)
        weights = self.processor.calculate_shannon_entropy_weights(empty_features)
        assert len(weights) == 0

    def test_shannon_entropy_weights_normal_input(self):
        """Test Shannon entropy calculation with normal input"""
        # Create test feature matrix
        features = np.array([
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6], 
            [0.7, 0.8, 0.9],
            [0.2, 0.3, 0.4]
        ])
        
        weights = self.processor.calculate_shannon_entropy_weights(features)
        
        # Weights should sum to 1
        assert abs(np.sum(weights) - 1.0) < 1e-10
        # All weights should be non-negative
        assert np.all(weights >= 0)

    def test_topsis_ranking_empty_input(self):
        """Test TOPSIS ranking with empty input"""
        empty_matrix = np.array([]).reshape(0, 0)
        empty_weights = np.array([])
        
        scores, rankings = self.processor.topsis_multi_criteria_ranking(empty_matrix, empty_weights)
        
        assert len(scores) == 0
        assert len(rankings) == 0

    def test_topsis_ranking_normal_input(self):
        """Test TOPSIS ranking with normal input"""
        # Create test decision matrix
        decision_matrix = np.array([
            [8, 7, 2, 1],
            [5, 3, 7, 5],
            [7, 5, 6, 4],
            [9, 9, 7, 3],
            [11, 10, 3, 7]
        ])
        
        weights = np.array([0.3, 0.3, 0.2, 0.2])
        
        scores, rankings = self.processor.topsis_multi_criteria_ranking(decision_matrix, weights)
        
        # Check output dimensions
        assert len(scores) == decision_matrix.shape[0]
        assert len(rankings) == decision_matrix.shape[0]
        
        # Scores should be between 0 and 1
        assert np.all(scores >= 0)
        assert np.all(scores <= 1)
        
        # Rankings should be unique integers
        assert len(set(rankings)) == len(rankings)

    def test_dynamic_thresholds_empty_input(self):
        """Test dynamic threshold calculation with empty input"""
        empty_scores = np.array([])
        thresholds = self.processor.calculate_dynamic_thresholds(empty_scores)
        
        # Should return default thresholds
        assert 'CUMPLE' in thresholds
        assert 'CUMPLE_PARCIAL' in thresholds
        assert thresholds['CUMPLE'] == 0.8
        assert thresholds['CUMPLE_PARCIAL'] == 0.6

    def test_dynamic_thresholds_normal_input(self):
        """Test dynamic threshold calculation with normal input"""
        scores = np.array([0.2, 0.4, 0.6, 0.7, 0.8, 0.9])
        thresholds = self.processor.calculate_dynamic_thresholds(scores)
        
        assert 'CUMPLE' in thresholds
        assert 'CUMPLE_PARCIAL' in thresholds
        assert thresholds['CUMPLE'] > thresholds['CUMPLE_PARCIAL']

    def test_outlier_detection_insufficient_data(self):
        """Test outlier detection with insufficient data"""
        # Too few samples
        features = np.array([[1, 2]])
        outliers = self.processor.detect_outliers_mahalanobis(features)
        
        assert len(outliers) == 1
        assert not outliers[0]  # Should not detect outliers with insufficient data

    def test_compliance_status_classification(self):
        """Test compliance status classification"""
        thresholds = {'CUMPLE': 0.8, 'CUMPLE_PARCIAL': 0.6}
        
        # Test high score
        high_score_status = self.processor.classify_compliance_status(0.9, thresholds)
        assert high_score_status == ComplianceStatus.CUMPLE
        
        # Test medium score  
        medium_score_status = self.processor.classify_compliance_status(0.7, thresholds)
        assert medium_score_status == ComplianceStatus.CUMPLE_PARCIAL
        
        # Test low score
        low_score_status = self.processor.classify_compliance_status(0.4, thresholds)
        assert low_score_status == ComplianceStatus.NO_CUMPLE

    def test_encoding_detection_utf8(self):
        """Test encoding detection with UTF-8 text"""
        utf8_text = "Hola mundo, este es un texto en español con acentos: niño, corazón."
        utf8_bytes = utf8_text.encode('utf-8')
        
        result = self.processor.detect_encoding_three_tier(utf8_bytes)
        
        assert result.detected_encoding.lower() in ['utf-8', 'utf8']
        assert result.confidence > 0.5
        assert result.linguistic_validation_passed

    def test_encoding_detection_latin1(self):
        """Test encoding detection with Latin-1 text"""
        latin1_text = "Texto con caracteres especiales: ñ, á, é, í, ó, ú"
        latin1_bytes = latin1_text.encode('latin-1')
        
        result = self.processor.detect_encoding_three_tier(latin1_bytes)
        
        # Should detect some valid encoding
        assert result.detected_encoding is not None
        assert len(result.detected_encoding) > 0

    def test_feature_vector_generation(self):
        """Test feature vector generation from document package"""
        # Create mock document package
        quality_indicators = QualityIndicators(
            completeness_index=0.8,
            logical_coherence_hint=0.7,
            tables_found=3,
            ocr_ratio=0.1,
            mandatory_sections_present=['diagnostico', 'programas'],
            missing_sections=['presupuesto']
        )
        
        doc_package = DocumentPackage(
            quality_indicators=quality_indicators,
            sections=[],  # Mock empty sections
            tables=[]     # Mock empty tables
        )
        
        features = self.processor.to_feature_vector(doc_package)
        
        assert len(features) > 0
        assert isinstance(features, np.ndarray)
        assert features.dtype == np.float64

    def test_processing_metrics(self):
        """Test processing metrics retrieval"""
        metrics = self.processor.get_processing_metrics()
        
        assert 'config' in metrics
        assert 'processing_components' in metrics
        assert metrics['processing_components']['shannon_entropy_weighting'] is True
        assert metrics['processing_components']['topsis_ranking'] is True
        assert metrics['processing_components']['three_tier_encoding_detection'] is True

    @pytest.mark.slow
    def test_full_pipeline_integration(self):
        """Integration test for the full processing pipeline"""
        # This test requires more setup and would be marked as slow
        # Create mock documents
        documents = []
        
        # Mock document with context
        quality_indicators = QualityIndicators(
            completeness_index=0.9,
            logical_coherence_hint=0.8,
            tables_found=5,
            ocr_ratio=0.05,
            mandatory_sections_present=['diagnostico', 'programas', 'presupuesto'],
            missing_sections=[]
        )
        
        doc_package = DocumentPackage(
            quality_indicators=quality_indicators,
            sections=[],
            tables=[]
        )
        
        pdt_context = PDTContext(
            municipality_code="001",
            municipality_name="Test Municipality",
            population=10000,
            area_km2=100.0,
            budget=1000000.0
        )
        
        documents.append((doc_package, pdt_context))
        
        # Process documents
        results = self.processor.process_documents(documents)
        
        # Validate results structure
        assert 'scores' in results
        assert 'rankings' in results
        assert 'compliance_status' in results
        assert 'thresholds' in results
        assert 'validation_passed' in results
        
        # Validate results content
        assert len(results['scores']) == len(documents)
        assert len(results['rankings']) == len(documents)
        assert len(results['compliance_status']) == len(documents)


if __name__ == "__main__":
    if not IMPORTS_AVAILABLE:
        print("❌ Cannot run tests - missing required imports")
        sys.exit(1)
        
    # Basic test runner
    test_instance = TestEmbeddingsPDTProcessor()
    test_instance.setup_method()
    
    try:
        test_instance.test_initialization()
        print("✓ Initialization test passed")
        
        test_instance.test_shannon_entropy_weights_empty_input()
        print("✓ Shannon entropy empty input test passed")
        
        test_instance.test_topsis_ranking_empty_input() 
        print("✓ TOPSIS empty input test passed")
        
        test_instance.test_dynamic_thresholds_empty_input()
        print("✓ Dynamic thresholds empty input test passed")
        
        test_instance.test_processing_metrics()
        print("✓ Processing metrics test passed")
        
        print("\n🎉 All basic tests passed!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()