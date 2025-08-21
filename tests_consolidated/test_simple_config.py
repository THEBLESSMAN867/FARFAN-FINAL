#!/usr/bin/env python3
"""
Simple test script for configuration (no external dependencies).
"""

import os
import sys

def test_basic_import():
    """Test basic import without external dependencies."""
    try:
        # Test basic Python imports work
        from pathlib import Path
        from typing import Optional, List, Dict, Any
        print("✓ Basic imports work")
        
        # Test our config module can be imported
        import config.settings
        print("✓ Configuration module imports successfully")
        
        return True
    except Exception as e:
        print(f"✗ Import test failed: {e}")
        return False

def test_env_example_exists():
    """Test that .env.example file was created."""
    try:
        from pathlib import Path
        env_example_path = Path('.env.example')
        if env_example_path.exists():
            print("✓ .env.example file exists")
            
            # Check that it contains expected sections
            content = env_example_path.read_text()
            expected_sections = [
                'ENVIRONMENT CONFIGURATION',
                'GOOGLE CLOUD PLATFORM SETTINGS',
                'DATABASE SETTINGS',
                'DOCUMENT PROCESSING SETTINGS',
                'LOGGING SETTINGS'
            ]
            
            for section in expected_sections:
                if section in content:
                    print(f"✓ .env.example contains {section}")
                else:
                    print(f"✗ .env.example missing {section}")
                    return False
                    
            return True
        else:
            print("✗ .env.example file does not exist")
            return False
    except Exception as e:
        print(f"✗ .env.example test failed: {e}")
        return False

def test_main_py_updates():
    """Test that main.py was updated to use centralized config."""
    try:
        main_py_content = open('main.py', 'r').read()
        
        # Check that centralized config is imported
        if 'from config_consolidated.settings import get_settings' in main_py_content:
            print("✓ main.py imports centralized config")
        else:
            print("✗ main.py does not import centralized config")
            return False
        
        # Check that direct os.getenv calls were replaced
        if 'os.getenv(' in main_py_content:
            print("! main.py still contains direct os.getenv calls (some may be acceptable)")
        else:
            print("✓ main.py no longer contains os.getenv calls")
        
        # Check that settings object is used
        if 'settings = get_settings()' in main_py_content:
            print("✓ main.py creates settings object")
        else:
            print("✗ main.py does not create settings object")
            return False
            
        return True
    except Exception as e:
        print(f"✗ main.py update test failed: {e}")
        return False

def test_requirements_updated():
    """Test that requirements.txt includes pydantic."""
    try:
        requirements_content = open('requirements.txt', 'r').read()
        
        if 'pydantic' in requirements_content:
            print("✓ requirements.txt includes pydantic")
        else:
            print("✗ requirements.txt missing pydantic")
            return False
            
        if 'python-dotenv' in requirements_content:
            print("✓ requirements.txt includes python-dotenv")
        else:
            print("✗ requirements.txt missing python-dotenv")
            return False
            
        return True
    except Exception as e:
        print(f"✗ requirements.txt test failed: {e}")
        return False

def test_config_structure():
    """Test that config directory structure is correct."""
    try:
        from pathlib import Path
        
        config_dir = Path('config')
        if not config_dir.exists():
            print("✗ config directory does not exist")
            return False
        print("✓ config directory exists")
        
        settings_file = config_dir / 'settings.py'
        if not settings_file.exists():
            print("✗ config/settings.py does not exist")
            return False
        print("✓ config/settings.py exists")
        
        init_file = config_dir / '__init__.py'
        if not init_file.exists():
            print("✗ config/__init__.py does not exist")
            return False
        print("✓ config/__init__.py exists")
        
        return True
    except Exception as e:
        print(f"✗ config structure test failed: {e}")
        return False

def main():
    """Run basic configuration tests."""
    print("Basic Configuration System Tests")
    print("=" * 40)
    
    tests = [
        test_basic_import,
        test_env_example_exists,
        test_main_py_updates,
        test_requirements_updated,
        test_config_structure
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
    
    print("=" * 40)
    print(f"Tests passed: {passed}/{len(tests)}")
    
    if passed == len(tests):
        print("🎉 All basic configuration tests passed!")
        print("\nNext steps:")
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Copy .env.example to .env and configure values")
        print("3. Run the full test suite")
        return 0
    else:
        print("❌ Some basic configuration tests failed!")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)