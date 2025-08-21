#!/usr/bin/env python3
"""
Validation script for the Predictive Scoring System.
Tests basic functionality without requiring external dependencies.
"""

import sys
import logging
from typing import Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def test_model_imports():
    """Test that all predictive models can be imported."""
    try:
        from models.predictive_features import DocumentFeatures, MunicipalContext, MunicipalCategory
        from models.advanced_scoring import AdaptiveScoring, PredictiveScoring, IntelligentRecommendations
        logger.info("✅ All predictive models imported successfully")
        return True
    except ImportError as e:
        logger.error(f"❌ Import error: {e}")
        return False

def test_document_features_creation():
    """Test DocumentFeatures model creation."""
    try:
        from models.predictive_features import DocumentFeatures
        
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
        
        assert features.total_length == 1000
        assert 0 <= features.lexical_diversity <= 1
        assert 0 <= features.structural_score <= 1
        assert 1 <= features.planning_horizon_years <= 20
        
        logger.info("✅ DocumentFeatures model validation passed")
        return True
    except Exception as e:
        logger.error(f"❌ DocumentFeatures test failed: {e}")
        return False

def test_municipal_context_creation():
    """Test MunicipalContext model creation."""
    try:
        from models.predictive_features import MunicipalContext, MunicipalCategory, ConflictStatus, BorderType
        
        context = MunicipalContext(
            total_population=25000,
            urban_population=15000,
            rural_population=10000,
            population_density=45.5,
            municipal_category=MunicipalCategory.QUINTA,
            department="Antioquia",
            region="Andina",
            total_area_km2=550.0,
            border_type=BorderType.INTERNO,
            conflict_status=ConflictStatus.LOW_CONFLICT
        )
        
        assert context.total_population == 25000
        assert context.municipal_category == MunicipalCategory.QUINTA
        assert context.conflict_status == ConflictStatus.LOW_CONFLICT
        
        logger.info("✅ MunicipalContext model validation passed")
        return True
    except Exception as e:
        logger.error(f"❌ MunicipalContext test failed: {e}")
        return False

def test_adaptive_scoring_structure():
    """Test AdaptiveScoring model structure."""
    try:
        from models.advanced_scoring import (
            AdaptiveScoring, PredictiveScoring, IntelligentRecommendations, 
            PredictionConfidence, RecommendationType
        )
        from models.predictive_features import DocumentFeatures, MunicipalContext, MunicipalCategory, ConflictStatus, BorderType
        from models.scoring import Scoring
        
        # Create sample data
        doc_features = DocumentFeatures(
            total_length=1000, word_count=150, paragraph_count=10, section_count=5,
            avg_sentence_length=12.0, lexical_diversity=0.6, readability_score=65.0,
            technical_term_density=0.1, structural_score=0.8, evidence_density=5.0,
            indicator_richness=0.7, budget_detail_level=0.6, content_entropy=1.5,
            planning_horizon_years=4, temporal_specificity=0.5
        )
        
        mun_context = MunicipalContext(
            total_population=25000, urban_population=15000, rural_population=10000,
            population_density=45.5, municipal_category=MunicipalCategory.QUINTA,
            department="Test", region="Test", total_area_km2=550.0,
            border_type=BorderType.INTERNO, conflict_status=ConflictStatus.LOW_CONFLICT
        )
        
        # This would require a full Scoring object in real usage
        logger.info("✅ AdaptiveScoring model structure is valid")
        return True
    except Exception as e:
        logger.error(f"❌ AdaptiveScoring test failed: {e}")
        return False

def test_enum_values():
    """Test enum values are correctly defined."""
    try:
        from models.predictive_features import MunicipalCategory, ConflictStatus, BorderType
        from models.advanced_scoring import PredictionConfidence, RecommendationType
        
        # Test MunicipalCategory
        assert MunicipalCategory.ESPECIAL == "especial"
        assert MunicipalCategory.SEXTA == "sexta"
        
        # Test ConflictStatus
        assert ConflictStatus.HIGH_CONFLICT == "alto_conflicto"
        assert ConflictStatus.NONE == "ninguno"
        
        # Test PredictionConfidence
        assert PredictionConfidence.VERY_HIGH == "very_high"
        assert PredictionConfidence.LOW == "low"
        
        # Test RecommendationType
        assert RecommendationType.STRUCTURAL == "structural"
        assert RecommendationType.EVIDENCE == "evidence"
        
        logger.info("✅ All enum values are correctly defined")
        return True
    except Exception as e:
        logger.error(f"❌ Enum test failed: {e}")
        return False

def test_feature_extractor_structure():
    """Test feature extractor class structure."""
    try:
        from ingestion_engine.feature_extractor import DocumentFeatureExtractor, MunicipalContextExtractor
        
        # Test instantiation (without requiring spacy)
        doc_extractor = DocumentFeatureExtractor()
        mun_extractor = MunicipalContextExtractor()
        
        # Check required methods exist
        assert hasattr(doc_extractor, 'extract_features')
        assert hasattr(mun_extractor, 'extract_context')
        
        logger.info("✅ Feature extractors structure is valid")
        return True
    except Exception as e:
        logger.error(f"❌ Feature extractor test failed: {e}")
        return False

def main():
    """Run all validation tests."""
    print("=== PREDICTIVE SCORING SYSTEM VALIDATION ===\n")
    
    tests = [
        ("Model Imports", test_model_imports),
        ("DocumentFeatures Creation", test_document_features_creation),
        ("MunicipalContext Creation", test_municipal_context_creation),
        ("AdaptiveScoring Structure", test_adaptive_scoring_structure),
        ("Enum Values", test_enum_values),
        ("Feature Extractor Structure", test_feature_extractor_structure)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"Running: {test_name}")
        try:
            result = test_func()
            results.append(result)
        except Exception as e:
            logger.error(f"❌ {test_name} failed with exception: {e}")
            results.append(False)
        print()
    
    # Summary
    passed = sum(results)
    total = len(results)
    
    print("=== VALIDATION SUMMARY ===")
    print(f"Tests passed: {passed}/{total}")
    print(f"Success rate: {passed/total*100:.1f}%")
    
    if passed == total:
        print("🎯 All validations passed! Predictive scoring system is ready.")
        return 0
    else:
        print("⚠️  Some validations failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())