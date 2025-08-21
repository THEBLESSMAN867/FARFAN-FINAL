#!/usr/bin/env python3
"""
Simple validation script for the tracing system without external dependencies.
"""

import sys
import os

def validate_imports():
    """Test that core tracing system can be imported."""
    try:
        from farfan.microservices.tracing import TraceManager, TraceEventType
        print("✓ Core tracing system imports successfully")
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False

def validate_trace_manager():
    """Test basic TraceManager functionality."""
    try:
        from farfan.microservices.tracing import TraceManager, TraceEventType
        
        # Test singleton
        tm1 = TraceManager()
        tm2 = TraceManager()
        assert tm1 is tm2, "TraceManager should be singleton"
        print("✓ TraceManager singleton pattern works")
        
        # Test basic tracing
        tm1.clear_traces()
        trace_id = tm1.start_trace(TraceEventType.DOCUMENT_INGESTION, metadata={"test": True})
        assert trace_id is not None, "Should generate trace ID"
        assert len(trace_id) > 0, "Trace ID should not be empty"
        print("✓ Trace creation works")
        
        # Test trace completion
        tm1.end_trace(trace_id, "success")
        events = tm1._events
        assert trace_id in events, "Trace should be recorded"
        assert events[trace_id].status == "success", "Status should be updated"
        print("✓ Trace completion works")
        
        # Test lineage
        tm1.create_lineage(trace_id, "test_doc.txt", "test_section")
        lineage = tm1.get_lineage(trace_id)
        assert lineage is not None, "Lineage should be created"
        assert lineage.source_document == "test_doc.txt", "Source document should match"
        print("✓ Lineage tracking works")
        
        # Test context manager
        with tm1.trace_context(TraceEventType.CHUNK_EXTRACTION) as ctx_trace_id:
            assert ctx_trace_id is not None, "Context manager should provide trace ID"
        
        ctx_event = tm1._events[ctx_trace_id]
        assert ctx_event.status == "success", "Context manager should complete successfully"
        print("✓ Context manager works")
        
        return True
        
    except Exception as e:
        print(f"✗ TraceManager validation error: {e}")
        import traceback
        traceback.print_exc()
        return False

def validate_file_structure():
    """Validate the project file structure."""
    required_files = [
        "tracing/__init__.py",
        "tracing/trace_manager.py", 
        "tracing/decorators.py",
        "processing/__init__.py",
        "processing/document_processor.py",
        "processing/chunk_extractor.py",
        "processing/embedding_generator.py",
        "processing/evidence_retriever.py",
        "processing/scorer.py",
        "processing/report_compiler.py",
        "examples/pipeline_example.py",
        "tests/test_tracing_system.py",
        "README.md",
        "requirements.txt"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        print(f"✗ Missing files: {missing_files}")
        return False
    else:
        print("✓ All required files present")
        return True

def main():
    """Main validation function."""
    print("=" * 60)
    print("TRACING SYSTEM VALIDATION")
    print("=" * 60)
    
    tests = [
        ("File Structure", validate_file_structure),
        ("Core Imports", validate_imports),
        ("TraceManager Functionality", validate_trace_manager),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\nTesting {test_name}...")
        if test_func():
            passed += 1
        else:
            print(f"Failed: {test_name}")
    
    print("\n" + "=" * 60)
    print(f"VALIDATION RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All validations passed! The tracing system is working correctly.")
        print("\nNext steps:")
        print("1. Install numpy: pip install numpy")
        print("2. Run the full example: python examples/pipeline_example.py")
        print("3. Run comprehensive tests: python -m unittest tests.test_tracing_system -v")
        return 0
    else:
        print("✗ Some validations failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())