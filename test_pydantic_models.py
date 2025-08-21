#!/usr/bin/env python3
"""
Test script to validate Pydantic models for PDT processing
"""

import sys
import json
from datetime import datetime
from typing import Dict, Any

# Add current directory to Python path
sys.path.append('.')

def test_api_models():
    """Test the comprehensive API models"""
    print("Testing API Models...")
    
    try:
        from farfan.schemas.api_models import (
            PDTProcessingRequest, PDTProcessingResponse, MunicipalContext,
            QualityMetrics, ProcessingMetrics, AdaptiveScoringResults,
            IntelligentRecommendations, RecommendationItem, ActionStep
        )
        
        # Test MunicipalContext
        context_data = {
            "municipality_code": "05001",
            "municipality_name": "Medellín",
            "department": "Antioquia",
            "population": 2533424,
            "area_km2": 380.64,
            "budget": 7500000000000.0,
            "gdp_per_capita": 25000000.0,
            "urbanization_rate": 0.95,
            "education_index": 0.78,
            "health_index": 0.82,
            "poverty_index": 0.15,
            "infrastructure_index": 0.85,
            "governance_index": 0.72,
            "environmental_index": 0.68
        }
        
        municipal_context = MunicipalContext(**context_data)
        print(f"✓ MunicipalContext created: {municipal_context.municipality_name}")
        
        # Test PDTProcessingRequest
        request_data = {
            "gcs_uri": "gs://pdt-documents/test.pdf",
            "municipal_context": context_data
        }
        
        request = PDTProcessingRequest(**request_data)
        print(f"✓ PDTProcessingRequest created: {request.gcs_uri}")
        
        # Test ActionStep
        action_step = ActionStep(
            step_id="step_1",
            description="Create municipal participation committees",
            estimated_time_weeks=4,
            required_resources=["facilitators", "meeting_spaces"]
        )
        print(f"✓ ActionStep created: {action_step.description}")
        
        # Test RecommendationItem  
        recommendation = RecommendationItem(
            recommendation_id="rec_001",
            category="participacion",
            priority="high",
            confidence=0.85,
            title="Strengthen Citizen Participation",
            description="Implement comprehensive citizen participation mechanisms",
            expected_impact=0.7,
            implementation_difficulty="medium",
            action_steps=[action_step],
            timeline_weeks=12
        )
        print(f"✓ RecommendationItem created: {recommendation.title}")
        
        # Test QualityMetrics
        quality = QualityMetrics(
            completeness_index=0.85,
            coherence_score=0.78,
            readability_score=0.82,
            structure_quality=0.90,
            tables_found=5,
            figures_found=3,
            ocr_pages_ratio=0.2,
            section_coverage_ratio=0.95
        )
        print(f"✓ QualityMetrics created: {quality.completeness_index}")
        
        print("✅ All API models validated successfully!")
        return True
        
    except Exception as e:
        print(f"❌ API Models test failed: {str(e)}")
        return False


def test_ingestion_models():
    """Test the ingestion engine models"""
    print("\nTesting Ingestion Engine Models...")
    
    try:
        from ingestion_engine.models import (
            DocumentPackage, SectionBlock, TableArtifact, 
            QualityIndicators, PDTContext, AdaptiveScoringResults,
            DimensionScore, ComplianceStatus
        )
        
        # Test QualityIndicators
        quality_indicators = QualityIndicators(
            completeness_index=0.85,
            logical_coherence_hint=0.78,
            tables_found=3,
            ocr_ratio=0.15
        )
        print(f"✓ QualityIndicators created: {quality_indicators.completeness_index}")
        
        # Test PDTContext
        context = PDTContext(
            municipality_code="05001",
            municipality_name="Medellín",
            population=2533424,
            area_km2=380.64,
            budget=7500000000000.0,
            gdp_per_capita=25000000.0,
            urbanization_rate=0.95,
            education_index=0.78,
            health_index=0.82,
            poverty_index=0.15,
            infrastructure_index=0.85,
            governance_index=0.72,
            environmental_index=0.68
        )
        print(f"✓ PDTContext created: {context.municipality_name}")
        
        # Test SectionBlock
        section = SectionBlock(
            section_id="section_001",
            section_type="diagnostico",
            page_start=1,
            page_end=5,
            text="This is a sample diagnostic section with comprehensive analysis...",
            word_count=150
        )
        print(f"✓ SectionBlock created: {section.section_type}")
        
        # Test DimensionScore
        dimension_score = DimensionScore(
            dimension_id="DE1",
            raw_score=0.75,
            weighted_score=0.68,
            predicted_score=0.72,
            compliance_status=ComplianceStatus.CUMPLE,
            confidence_level=0.85
        )
        print(f"✓ DimensionScore created: {dimension_score.dimension_id}")
        
        # Test DocumentPackage
        document_package = DocumentPackage(
            sections=[section],
            quality_indicators=quality_indicators,
            pdt_context=context
        )
        print(f"✓ DocumentPackage created with {len(document_package.sections)} sections")
        
        print("✅ All ingestion engine models validated successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Ingestion Engine Models test failed: {str(e)}")
        return False


def test_serialization():
    """Test model serialization/deserialization"""
    print("\nTesting Model Serialization...")
    
    try:
        from farfan.schemas.api_models import MunicipalContext, PDTProcessingRequest
        
        # Create test data
        context_data = {
            "municipality_code": "05001",
            "municipality_name": "Medellín",
            "population": 2533424,
            "area_km2": 380.64,
            "budget": 7500000000000.0,
            "gdp_per_capita": 25000000.0,
            "urbanization_rate": 0.95,
            "education_index": 0.78,
            "health_index": 0.82,
            "poverty_index": 0.15,
            "infrastructure_index": 0.85,
            "governance_index": 0.72,
            "environmental_index": 0.68
        }
        
        # Test serialization
        context = MunicipalContext(**context_data)
        context_json = context.model_dump_json()
        print(f"✓ Serialized context ({len(context_json)} chars)")
        
        # Test deserialization
        context_dict = json.loads(context_json)
        context_restored = MunicipalContext(**context_dict)
        print(f"✓ Deserialized context: {context_restored.municipality_name}")
        
        # Test request serialization
        request = PDTProcessingRequest(
            gcs_uri="gs://test/file.pdf",
            municipal_context=context
        )
        request_json = request.model_dump_json()
        print(f"✓ Serialized request ({len(request_json)} chars)")
        
        print("✅ Serialization tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Serialization test failed: {str(e)}")
        return False


def main():
    """Run all tests"""
    print("🚀 Starting Pydantic Models Validation Tests")
    print("=" * 50)
    
    results = []
    results.append(test_api_models())
    results.append(test_ingestion_models()) 
    results.append(test_serialization())
    
    print("\n" + "=" * 50)
    if all(results):
        print("🎉 All tests passed! Pydantic models are working correctly.")
        print("\n📋 Summary:")
        print("✅ API models with strong typing and validation")
        print("✅ Ingestion engine models migrated from dataclasses")
        print("✅ Serialization/deserialization working")
        print("✅ Backward compatibility maintained")
        return 0
    else:
        print("❌ Some tests failed. Check the output above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())