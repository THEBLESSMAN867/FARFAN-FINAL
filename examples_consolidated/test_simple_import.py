#!/usr/bin/env python3
"""
Simple import test without OpenCV dependency.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

def main():
    print("Testing simple imports...")
    
    try:
        print("Importing settings...")
        from config_consolidated.settings import get_settings
        settings = get_settings()
        print(f"✓ Settings loaded")
        print(f"  Environment: {settings.environment}")
        print(f"  OCR enabled: {getattr(settings, 'ocr', None) is not None}")
        
        if hasattr(settings, 'ocr'):
            print(f"  OCR max file size: {settings.ocr.max_file_size_mb} MB")
            print(f"  OCR cost per page: ${settings.ocr.cost_per_page}")
            print(f"  OCR cache enabled: {settings.ocr.enable_cache}")
        
        return 0
        
    except Exception as e:
        print(f"✗ Import failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())