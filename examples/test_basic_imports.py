#!/usr/bin/env python3
"""
Basic import test for intelligent OCR system.
Tests that all modules can be imported correctly.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_basic_imports():
    """Test basic module imports."""
    print("Testing basic imports...")
    
    try:
        from config_consolidated.settings import get_settings
        print("✓ Settings import successful")
    except ImportError as e:
        print(f"✗ Settings import failed: {e}")
        return False
    
    try:
        from ingestion_engine.ocr import (
            IntelligentOCRDecisionSystem,
            CloudOCRCache,
            IntelligentOCRProcessor,
            DocumentCharacteristics,
            OCRDecision,
            OCRCacheEntry
        )
        print("✓ OCR module imports successful")
    except ImportError as e:
        print(f"✗ OCR module imports failed: {e}")
        return False
    
    try:
        settings = get_settings()
        print(f"✓ Settings instantiation successful")
        print(f"  - OCR max file size: {settings.ocr.max_file_size_mb} MB")
        print(f"  - OCR cost per page: ${settings.ocr.cost_per_page}")
    except Exception as e:
        print(f"✗ Settings instantiation failed: {e}")
        return False
    
    try:
        decision_system = IntelligentOCRDecisionSystem(settings)
        print("✓ Decision system instantiation successful")
    except Exception as e:
        print(f"✗ Decision system instantiation failed: {e}")
        return False
    
    try:
        cache = CloudOCRCache(settings)
        print("✓ Cache system instantiation successful")
    except Exception as e:
        print(f"✗ Cache system instantiation failed: {e}")
        return False
    
    return True

def test_dataclass_creation():
    """Test creation of dataclass objects."""
    print("\nTesting dataclass creation...")
    
    try:
        from ingestion_engine.ocr import DocumentCharacteristics, OCRDecision
        from datetime import datetime, timedelta
        
        # Test DocumentCharacteristics
        characteristics = DocumentCharacteristics(
            file_size_mb=5.0,
            page_count=10,
            avg_text_density=0.3,
            image_complexity_score=0.5,
            has_tables=True,
            has_images=False,
            estimated_processing_time=2.5
        )
        print("✓ DocumentCharacteristics creation successful")
        
        # Test OCRDecision
        decision = OCRDecision(
            should_process=True,
            estimated_cost=0.015,
            decision_reasons=["Low text density indicates OCR needed"],
            confidence=0.9,
            alternative_suggestions=[]
        )
        print("✓ OCRDecision creation successful")
        
        return True
        
    except Exception as e:
        print(f"✗ Dataclass creation failed: {e}")
        return False

def main():
    """Main test function."""
    print("Intelligent OCR System - Basic Import Test")
    print("=" * 50)
    
    success = True
    
    success &= test_basic_imports()
    success &= test_dataclass_creation()
    
    print("\n" + "=" * 50)
    if success:
        print("✓ All basic tests passed!")
        return 0
    else:
        print("✗ Some tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())