#!/usr/bin/env python3
"""
Simple validation script to test the traceability system.
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all modules can be imported."""
    try:
        import nlp_engine
        print("✅ nlp_engine imported successfully")
        
        from farfan.core.nlp_engine import (
            TraceabilityManager,
            DocumentProcessor,
            EmbeddingGenerator,
            RetrievalEngine,
            ScoringEngine,
            AggregationEngine
        )
        print("✅ All main classes imported successfully")
        
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def test_basic_functionality():
    """Test basic functionality."""
    try:
        from farfan.core.nlp_engine import TraceabilityManager
        
        # Test traceability manager creation
        tm = TraceabilityManager(":memory:")  # In-memory SQLite
        print("✅ TraceabilityManager created successfully")
        
        # Test chain creation
        chain_id = tm.start_provenance_chain("test_doc")
        print(f"✅ Provenance chain started: {chain_id[:8]}...")
        
        return True
    except Exception as e:
        print(f"❌ Basic functionality error: {e}")
        return False

def main():
    """Run validation tests."""
    print("🔍 Validating NLP Engine with Traceability System")
    print("=" * 50)
    
    success = True
    
    print("\n1. Testing imports...")
    if not test_imports():
        success = False
    
    print("\n2. Testing basic functionality...")
    if not test_basic_functionality():
        success = False
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 All validation tests passed!")
        return 0
    else:
        print("❌ Some validation tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())