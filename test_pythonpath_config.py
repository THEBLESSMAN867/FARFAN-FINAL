#!/usr/bin/env python3
"""
Test script to validate PYTHONPATH configuration functionality.
"""

import os
import sys
from pathlib import Path

def test_pythonpath_env_variable():
    """Test PYTHONPATH environment variable configuration."""
    print("Testing PYTHONPATH Environment Variable Configuration")
    print("=" * 60)
    
    # Test 1: Check current PYTHONPATH
    current_pythonpath = os.environ.get('PYTHONPATH', '')
    current_dir = os.getcwd()
    
    print(f"Current working directory: {current_dir}")
    print(f"Current PYTHONPATH: {current_pythonpath or 'Not set'}")
    
    # Test 2: Set PYTHONPATH manually as the .env.example would
    expected_pythonpath = f"{current_dir}:{current_pythonpath}" if current_pythonpath else current_dir
    os.environ['PYTHONPATH'] = expected_pythonpath
    
    print(f"Set PYTHONPATH to: {expected_pythonpath}")
    
    # Test 3: Try importing a local module to verify it works
    sys.path.insert(0, current_dir)
    
    try:
        # Import from config_consolidated without relative imports
        from config_consolidated.settings import PythonPathSettings
        print("✓ Successfully imported PythonPathSettings without relative imports")
    except ImportError as e:
        print(f"✗ Failed to import PythonPathSettings: {e}")
        return False
    
    # Test 4: Test the PythonPathSettings validator
    try:
        settings = PythonPathSettings()
        pythonpath_value = settings.pythonpath
        print(f"✓ PythonPathSettings validator result: {pythonpath_value}")
        
        # Check that current directory is included
        if current_dir in pythonpath_value:
            print("✓ Current directory is included in PYTHONPATH")
        else:
            print("✗ Current directory is not included in PYTHONPATH")
            return False
    except Exception as e:
        print(f"✗ PythonPathSettings configuration failed: {e}")
        return False
    
    return True

def test_env_file_pythonpath():
    """Test .env.example PYTHONPATH configuration."""
    print("\nTesting .env.example PYTHONPATH Configuration")
    print("=" * 50)
    
    try:
        env_example_path = Path('.env.example')
        if not env_example_path.exists():
            print("✗ .env.example file does not exist")
            return False
        
        content = env_example_path.read_text()
        
        # Check for PYTHONPATH configuration
        if 'PYTHONPATH="${PWD}:${PYTHONPATH}"' in content:
            print("✓ .env.example contains proper PYTHONPATH configuration")
        else:
            print("✗ .env.example does not contain expected PYTHONPATH configuration")
            return False
        
        # Check that PYTHONPATH is in the Python path section
        if 'PYTHON PATH CONFIGURATION' in content:
            print("✓ .env.example has dedicated PYTHON PATH CONFIGURATION section")
        else:
            print("✗ .env.example missing PYTHON PATH CONFIGURATION section")
            return False
        
        return True
    except Exception as e:
        print(f"✗ .env.example test failed: {e}")
        return False

def test_integration_with_application_settings():
    """Test integration with ApplicationSettings."""
    print("\nTesting Integration with ApplicationSettings")
    print("=" * 45)
    
    try:
        # Test without pydantic installed (fallback mode)
        sys.path.insert(0, os.getcwd())
        from config_consolidated.settings import ApplicationSettings, get_settings
        
        # Create settings instance
        settings = get_settings()
        print("✓ ApplicationSettings created successfully")
        
        # Check that pythonpath settings are included
        if hasattr(settings, 'pythonpath'):
            print("✓ ApplicationSettings includes pythonpath configuration")
            pythonpath_value = settings.pythonpath.pythonpath
            current_dir = os.getcwd()
            
            if pythonpath_value and current_dir in pythonpath_value:
                print("✓ Current directory is included in ApplicationSettings pythonpath")
            else:
                print("✗ Current directory not properly configured in ApplicationSettings pythonpath")
                return False
        else:
            print("✗ ApplicationSettings does not include pythonpath configuration")
            return False
        
        return True
    except Exception as e:
        print(f"✗ ApplicationSettings integration test failed: {e}")
        return False

def test_module_import_resolution():
    """Test that modules can be imported correctly with PYTHONPATH setup."""
    print("\nTesting Module Import Resolution")
    print("=" * 35)
    
    current_dir = os.getcwd()
    
    # Ensure current directory is in sys.path
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)
    
    # Set PYTHONPATH environment variable
    existing_pythonpath = os.environ.get('PYTHONPATH', '')
    new_pythonpath = f"{current_dir}:{existing_pythonpath}" if existing_pythonpath else current_dir
    os.environ['PYTHONPATH'] = new_pythonpath
    
    try:
        # Test importing various modules from the project
        test_imports = [
            'config_consolidated.settings',
            'ingestion_engine',
        ]
        
        for module_name in test_imports:
            try:
                __import__(module_name)
                print(f"✓ Successfully imported {module_name}")
            except ImportError as e:
                # This is expected for some modules that may not exist
                print(f"ℹ Could not import {module_name} (may not exist): {e}")
        
        # Test that we can import from config_consolidated without issues
        from config_consolidated.settings import PythonPathSettings, get_settings
        print("✓ Successfully imported core configuration modules")
        
        return True
    except Exception as e:
        print(f"✗ Module import resolution test failed: {e}")
        return False

def main():
    """Run all PYTHONPATH configuration tests."""
    print("PYTHONPATH Configuration Tests")
    print("=" * 70)
    print()
    
    tests = [
        test_pythonpath_env_variable,
        test_env_file_pythonpath,
        test_integration_with_application_settings,
        test_module_import_resolution,
    ]
    
    passed = 0
    for test in tests:
        try:
            if test():
                passed += 1
            print()  # Add spacing between tests
        except Exception as e:
            print(f"✗ Test {test.__name__} failed with exception: {e}")
            print()
    
    print("=" * 70)
    print(f"Tests passed: {passed}/{len(tests)}")
    
    if passed == len(tests):
        print("🎉 All PYTHONPATH configuration tests passed!")
        print("\nThe PYTHONPATH configuration is working correctly:")
        print("1. Environment variable setup in .env.example")
        print("2. PythonPathSettings validator ensuring current directory inclusion")
        print("3. Integration with ApplicationSettings")
        print("4. Module import resolution functionality")
        return 0
    else:
        print("❌ Some PYTHONPATH configuration tests failed!")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)