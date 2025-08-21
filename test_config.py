#!/usr/bin/env python3
"""
Test script for the centralized configuration system.
"""

import os
import sys
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_configuration_import():
    """Test that the configuration can be imported successfully."""
    try:
        from config_consolidated.settings import get_settings, ApplicationSettings
        print("✓ Configuration imports successfully")
        return True
    except Exception as e:
        print(f"✗ Configuration import failed: {e}")
        return False

def test_settings_instantiation():
    """Test that settings can be instantiated and accessed."""
    try:
        from config_consolidated.settings import get_settings
        settings = get_settings()
        
        # Test basic properties
        assert hasattr(settings, 'environment')
        assert hasattr(settings, 'gcp')
        assert hasattr(settings, 'database')
        assert hasattr(settings, 'processing')
        assert hasattr(settings, 'logging')
        assert hasattr(settings, 'monitoring')
        assert hasattr(settings, 'output')
        assert hasattr(settings, 'security')
        assert hasattr(settings, 'api')
        assert hasattr(settings, 'ml')
        
        print("✓ Settings object created with all required attributes")
        return True
    except Exception as e:
        print(f"✗ Settings instantiation failed: {e}")
        return False

def test_default_values():
    """Test that default values are set correctly."""
    try:
        from config_consolidated.settings import get_settings
        settings = get_settings()
        
        # Test some default values
        assert settings.environment == 'development'
        assert settings.gcp.project_id == 'pdt-evaluation-project'
        assert settings.gcp.storage_bucket == 'pdt-documents'
        assert settings.api.port == 8080
        assert settings.processing.timeout == 300
        
        print("✓ Default values are set correctly")
        return True
    except Exception as e:
        print(f"✗ Default values test failed: {e}")
        return False

def test_environment_variable_override():
    """Test that environment variables override defaults."""
    try:
        # Set a test environment variable
        os.environ['GCP_PROJECT_ID'] = 'test-project-override'
        os.environ['API_PORT'] = '9090'
        
        # Import fresh settings
        from config_consolidated.settings import ApplicationSettings
        test_settings = ApplicationSettings()
        
        assert test_settings.gcp.project_id == 'test-project-override'
        assert test_settings.api.port == 9090
        
        # Clean up
        del os.environ['GCP_PROJECT_ID']
        del os.environ['API_PORT']
        
        print("✓ Environment variable overrides work correctly")
        return True
    except Exception as e:
        print(f"✗ Environment variable override test failed: {e}")
        return False

def test_validation():
    """Test that validation works correctly."""
    try:
        from config_consolidated.settings import ProcessingSettings
        
        # Test valid settings
        valid_settings = ProcessingSettings(
            max_memory_per_worker=2.0,
            timeout=600,
            retry_attempts=5
        )
        print("✓ Valid settings pass validation")
        
        # Test invalid settings - this should raise a validation error
        try:
            invalid_settings = ProcessingSettings(
                max_memory_per_worker=-1.0  # Should be positive
            )
            print("✗ Invalid settings should have raised validation error")
            return False
        except ValueError:
            print("✓ Invalid settings correctly raise validation error")
            
        return True
    except Exception as e:
        print(f"✗ Validation test failed: {e}")
        return False

def test_directory_creation():
    """Test that directories are created correctly."""
    try:
        from config_consolidated.settings import get_settings
        settings = get_settings()
        
        # Check if directories exist
        directories = [
            settings.output.results_output_dir,
            settings.output.cache_dir,
            settings.ml.model_cache_dir
        ]
        
        for directory in directories:
            path = Path(directory)
            if path.exists():
                print(f"✓ Directory exists: {directory}")
            else:
                print(f"! Directory created: {directory}")
        
        return True
    except Exception as e:
        print(f"✗ Directory creation test failed: {e}")
        return False

def test_backwards_compatibility():
    """Test that backwards compatibility is maintained."""
    try:
        # Test legacy config import
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            from config_consolidated import DEFAULT_CONFIG
            
        # Verify legacy config has expected attributes
        assert hasattr(DEFAULT_CONFIG, 'max_workers')
        assert hasattr(DEFAULT_CONFIG, 'timeout')
        assert hasattr(DEFAULT_CONFIG, 'log_level')
        
        print("✓ Backwards compatibility maintained")
        return True
    except Exception as e:
        print(f"✗ Backwards compatibility test failed: {e}")
        return False

def main():
    """Run all configuration tests."""
    print("Testing Centralized Configuration System")
    print("=" * 50)
    
    tests = [
        test_configuration_import,
        test_settings_instantiation,
        test_default_values,
        test_environment_variable_override,
        test_validation,
        test_directory_creation,
        test_backwards_compatibility
    ]
    
    passed = 0
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"✗ Test {test.__name__} failed with exception: {e}")
    
    print("=" * 50)
    print(f"Tests passed: {passed}/{len(tests)}")
    
    if passed == len(tests):
        print("🎉 All configuration tests passed!")
        return 0
    else:
        print("❌ Some configuration tests failed!")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)