"""Basic test to verify the module works"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from nlp_engine.models import ResponseObject, Evidence, EvidenceType
    from nlp_engine.evaluation import ResponseEvaluator
    
    print("✓ All imports successful")
    
    # Create a simple response
    evidence = Evidence(
        content="Test regulation content",
        evidence_type=EvidenceType.REGULATORY,
        source="test_source",
        confidence=0.9
    )
    
    response = ResponseObject(
        text="Test response content with regulatory information.",
        evidence=[evidence],
        metadata={"test": True}
    )
    
    print("✓ Response object created")
    
    # Create evaluator
    evaluator = ResponseEvaluator()
    print("✓ Evaluator created")
    
    # Evaluate response
    result = evaluator.evaluate_response(response)
    print(f"✓ Evaluation completed: Score={result.overall_score:.2f}, Passes={result.meets_threshold}")
    
    print("\n=== ALL TESTS PASSED ===")
    
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()