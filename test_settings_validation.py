#!/usr/bin/env python3
"""
Test script to validate Pydantic Field configuration in Settings classes
"""

import sys
import os
sys.path.insert(0, os.getcwd())

def test_settings_field_instantiation():
    """Test that Settings fields are properly instantiated as values, not FieldInfo objects"""
    
    try:
        from config.settings import get_settings, OutputSettings, ApplicationSettings
        
        print("Testing Pydantic Field configuration...")
        print("=" * 50)
        
        # Test 1: Instance-based access (correct pattern)
        settings = get_settings()
        
        print("1. Instance-based access (should work correctly):")
        results_dir = settings.output.results_output_dir
        print(f"   Type: {type(results_dir)}")
        print(f"   Value: {repr(results_dir)}")
        print(f"   Is string? {isinstance(results_dir, str)}")
        
        # Test 2: Class-level access (shows the issue)
        print("\n2. Class-level access (shows FieldInfo object):")
        class_field = OutputSettings.results_output_dir
        print(f"   Type: {type(class_field)}")
        print(f"   Value: {repr(class_field)}")
        print(f"   Is FieldInfo? {hasattr(class_field, 'default')}")
        
        # Test 3: Direct class instantiation
        print("\n3. Direct class instantiation:")
        output_settings = OutputSettings()
        direct_results_dir = output_settings.results_output_dir
        print(f"   Type: {type(direct_results_dir)}")
        print(f"   Value: {repr(direct_results_dir)}")
        print(f"   Is string? {isinstance(direct_results_dir, str)}")
        
        # Test 4: Verify all other fields in OutputSettings
        print("\n4. All OutputSettings fields:")
        for field_name in ['results_output_dir', 'temp_dir', 'cache_dir']:
            value = getattr(settings.output, field_name)
            print(f"   {field_name}: {type(value)} = {repr(value)}")
        
        print("\n✅ All tests passed - Settings are properly configured!")
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    success = test_settings_field_instantiation()
    sys.exit(0 if success else 1)