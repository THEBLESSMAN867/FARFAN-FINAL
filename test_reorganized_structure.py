#!/usr/bin/env python3
"""
Test the reorganized F.A.R.F.A.N project structure
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def test_main_package_imports():
    """Test that main package imports work"""
    try:
        import farfan
        assert farfan.__version__ == "1.2.0"
        print("✅ Main package import successful")
    except ImportError as e:
        print(f"❌ Main package import failed: {e}")
        raise


def test_core_module_imports():
    """Test core module imports"""
    try:
        from farfan.core import auth
        from farfan.core import causal_detection
        from farfan.core import ingestion_engine
        from farfan.core import nlp_engine
        from farfan.core import retrieval_engine
        from farfan.core import semantic_reranking
        print("✅ Core module imports successful")
    except ImportError as e:
        print(f"❌ Core module import failed: {e}")
        raise


def test_new_core_modules():
    """Test new core modules we created"""
    try:
        from farfan.core import mapping
        from farfan.core import validation  
        from farfan.core import catalog
        from farfan.core import predictive_system
        print("✅ New core module imports successful")
    except ImportError as e:
        print(f"❌ New core module import failed: {e}")
        raise


def test_microservices_imports():
    """Test microservices module imports"""
    try:
        from farfan.microservices import framework
        from farfan.microservices import orchestration
        from farfan.microservices import monitoring
        from farfan.microservices import tracing
        print("✅ Microservices module imports successful")
    except ImportError as e:
        print(f"❌ Microservices module import failed: {e}")
        raise


def test_adapters_imports():
    """Test adapter module imports"""
    try:
        from farfan.adapters import dashboard
        from farfan.adapters import processing
        print("✅ Adapter module imports successful")
    except ImportError as e:
        print(f"❌ Adapter module import failed: {e}")
        raise


def test_schemas_imports():
    """Test schema imports"""
    try:
        from farfan.schemas import api_models
        print("✅ Schema imports successful")
    except ImportError as e:
        print(f"❌ Schema import failed: {e}")
        raise


def test_utils_imports():
    """Test utility imports"""
    try:
        from farfan.utils import common
        print("✅ Utils imports successful")
    except ImportError as e:
        print(f"❌ Utils import failed: {e}")
        raise


def test_config_imports():
    """Test configuration imports"""
    try:
        from config_consolidated import settings
        print("✅ Config imports successful")  
    except ImportError as e:
        print(f"❌ Config import failed: {e}")
        raise


def test_mapping_functionality():
    """Test mapping module functionality"""
    try:
        from farfan.core.mapping import DataMapper, FieldMapping
        
        mapper = DataMapper()
        mapping = mapper.create_mapping("old_field", "new_field")
        assert mapping.source_field == "old_field"
        assert mapping.target_field == "new_field"
        
        data = {"old_field": "test_value"}
        result = mapper.apply_mapping(data, [mapping])
        assert result["new_field"] == "test_value"
        
        print("✅ Mapping functionality test successful")
    except Exception as e:
        print(f"❌ Mapping functionality test failed: {e}")
        raise


def test_validation_functionality():
    """Test validation module functionality"""
    try:
        from farfan.core.validation import DataValidator, ValidationRule
        
        validator = DataValidator()
        rule = validator.create_rule("name", "length", min=3, max=50)
        assert rule.field_name == "name"
        assert rule.rule_type == "length"
        
        data = {"name": "test"}
        result = validator.validate_data(data, [rule])
        assert result.is_valid == True
        
        print("✅ Validation functionality test successful")
    except Exception as e:
        print(f"❌ Validation functionality test failed: {e}")
        raise


def test_catalog_functionality():
    """Test catalog module functionality"""
    try:
        from farfan.core.catalog import DataCatalog, DatasetMetadata, FileCatalogStore
        from pathlib import Path
        import tempfile
        
        with tempfile.TemporaryDirectory() as tmpdir:
            store = FileCatalogStore(Path(tmpdir))
            catalog = DataCatalog(store)
            
            entry = catalog.register_dataset(
                "test_dataset",
                "Test Dataset", 
                "A test dataset",
                "/path/to/data",
                {"columns": ["col1", "col2"]}
            )
            
            assert entry.id == "test_dataset"
            assert entry.metadata.name == "Test Dataset"
            
        print("✅ Catalog functionality test successful")
    except Exception as e:
        print(f"❌ Catalog functionality test failed: {e}")
        raise


def test_predictive_system_functionality():
    """Test predictive system functionality"""
    try:
        from farfan.core.predictive_system import PredictiveSystem, TimeSeriesData
        from datetime import datetime
        
        system = PredictiveSystem()
        
        # Test time series data
        ts_data = TimeSeriesData(datetime.now(), 100.0)
        assert ts_data.value == 100.0
        
        print("✅ Predictive system functionality test successful")
    except Exception as e:
        print(f"❌ Predictive system functionality test failed: {e}")
        raise


if __name__ == "__main__":
    """Run tests manually"""
    tests = [
        test_main_package_imports,
        test_core_module_imports,
        test_new_core_modules,
        test_microservices_imports,
        test_adapters_imports,
        test_schemas_imports,
        test_utils_imports,
        test_config_imports,
        test_mapping_functionality,
        test_validation_functionality,
        test_catalog_functionality,
        test_predictive_system_functionality,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"Test {test.__name__} failed: {e}")
            failed += 1
    
    print(f"\n📊 Test Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All tests passed! The reorganized structure is working correctly.")
    else:
        print("⚠️  Some tests failed. Please check the structure.")
        sys.exit(1)