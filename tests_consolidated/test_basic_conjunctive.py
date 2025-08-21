#!/usr/bin/env python3
"""Test básico del ConjunctiveModel"""

def test_basic_import():
    try:
        from farfan.adapters.processing import ConjunctiveModel, SatisfiabilityStatus
        print('✓ ConjunctiveModel imported successfully')
        return True
    except Exception as e:
        print(f'❌ Import failed: {e}')
        return False

def test_basic_functionality():
    try:
        from farfan.adapters.processing import ConjunctiveModel, SatisfiabilityStatus
        
        model = ConjunctiveModel()
        scores = {'global': 0.8, 'aggregate_score': 0.8}
        result = model.evaluate_satisfiability(scores)
        
        print('✓ Basic evaluation completed')
        print(f'Status: {result["satisfiability_status"].value}')
        print(f'Requirements: {len(result["unsatisfied_requirements"])}')
        
        return True
    except Exception as e:
        print(f'❌ Basic functionality failed: {e}')
        return False

if __name__ == "__main__":
    print("Testing ConjunctiveModel basic functionality...")
    success = test_basic_import()
    if success:
        success = test_basic_functionality()
    
    if success:
        print("✓ All basic tests passed")
    else:
        print("❌ Tests failed")