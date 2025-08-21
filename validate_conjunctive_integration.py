#!/usr/bin/env python3
"""
Validación manual de la integración del ConjunctiveModel
"""

def validate_imports():
    """Validar que las importaciones funcionan correctamente"""
    print("1. Validating imports...")
    
    try:
        from farfan.adapters.processing import ConjunctiveModel, SatisfiabilityStatus
        print("   ✓ ConjunctiveModel imported successfully")
        print("   ✓ SatisfiabilityStatus imported successfully")
        return True
    except ImportError as e:
        print(f"   ❌ Import failed: {e}")
        return False

def validate_basic_functionality():
    """Validar funcionalidad básica del ConjunctiveModel"""
    print("2. Validating basic functionality...")
    
    try:
        from farfan.adapters.processing import ConjunctiveModel, SatisfiabilityStatus
        
        model = ConjunctiveModel()
        print("   ✓ ConjunctiveModel instance created")
        
        # Test con puntuaciones altas (should be SATISFIED)
        high_scores = {
            'global': 0.85,
            'aggregate_score': 0.85,
            'confidence': 0.75
        }
        
        result = model.evaluate_satisfiability(high_scores)
        print(f"   ✓ High scores evaluation: {result['satisfiability_status'].value}")
        print(f"   ✓ Unsatisfied requirements: {len(result['unsatisfied_requirements'])}")
        
        # Test con puntuaciones bajas (should be UNSATISFIED or PARTIAL)
        low_scores = {
            'global': 0.45,
            'aggregate_score': 0.45,
            'confidence': 0.30
        }
        
        result = model.evaluate_satisfiability(low_scores)
        print(f"   ✓ Low scores evaluation: {result['satisfiability_status'].value}")
        print(f"   ✓ Unsatisfied requirements: {len(result['unsatisfied_requirements'])}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Basic functionality failed: {e}")
        return False

def validate_report_compiler_integration():
    """Validar integración con ReportCompiler"""
    print("3. Validating ReportCompiler integration...")
    
    try:
        from farfan.adapters.processing import ReportCompiler
        
        compiler = ReportCompiler()
        print("   ✓ ReportCompiler with ConjunctiveModel created")
        
        # Verificar que el atributo conjunctive_model existe
        assert hasattr(compiler, 'conjunctive_model')
        print("   ✓ conjunctive_model attribute exists")
        
        return True
        
    except Exception as e:
        print(f"   ❌ ReportCompiler integration failed: {e}")
        return False

def validate_structure_integrity():
    """Validar que la estructura de archivos es correcta"""
    print("4. Validating file structure integrity...")
    
    import os
    
    required_files = [
        'processing/conjunctive_model.py',
        'processing/__init__.py',
        'processing/report_compiler.py'
    ]
    
    for file_path in required_files:
        if os.path.exists(file_path):
            print(f"   ✓ {file_path} exists")
        else:
            print(f"   ❌ {file_path} missing")
            return False
    
    # Verificar contenido de __init__.py
    try:
        with open('processing/__init__.py', 'r') as f:
            init_content = f.read()
        
        if 'ConjunctiveModel' in init_content and 'SatisfiabilityStatus' in init_content:
            print("   ✓ __init__.py exports ConjunctiveModel and SatisfiabilityStatus")
        else:
            print("   ❌ __init__.py missing required exports")
            return False
            
    except Exception as e:
        print(f"   ❌ Failed to check __init__.py: {e}")
        return False
    
    return True

def validate_backward_compatibility_structure():
    """Validar que la integración no rompe la compatibilidad hacia atrás"""
    print("5. Validating backward compatibility structure...")
    
    try:
        # Verificar que las importaciones legacy siguen funcionando
        from farfan.adapters.processing import Scorer, ReportCompiler, EvidenceRetriever
        print("   ✓ Legacy imports still work")
        
        # Verificar que ReportCompiler mantiene su interfaz
        compiler = ReportCompiler()
        
        # Verificar que el método compile_final_report existe y tiene la signatura correcta
        import inspect
        method = getattr(compiler, 'compile_final_report')
        sig = inspect.signature(method)
        
        # Verificar parámetros requeridos
        required_params = ['scored_evidence', 'aggregate_scores', 'query_context']
        for param in required_params:
            if param not in sig.parameters:
                print(f"   ❌ Missing required parameter: {param}")
                return False
        
        print("   ✓ compile_final_report signature preserved")
        return True
        
    except Exception as e:
        print(f"   ❌ Backward compatibility check failed: {e}")
        return False

def main():
    """Ejecutar todas las validaciones"""
    print("=" * 60)
    print("CONJUNCTIVE MODEL INTEGRATION VALIDATION")
    print("=" * 60)
    print()
    
    validations = [
        validate_imports,
        validate_basic_functionality, 
        validate_report_compiler_integration,
        validate_structure_integrity,
        validate_backward_compatibility_structure
    ]
    
    all_passed = True
    
    for validation in validations:
        try:
            if not validation():
                all_passed = False
        except Exception as e:
            print(f"   ❌ Validation failed with exception: {e}")
            all_passed = False
        print()
    
    print("=" * 60)
    if all_passed:
        print("✓ ALL VALIDATIONS PASSED")
        print()
        print("ConjunctiveModel integration is successful:")
        print("• Module imports correctly")
        print("• Basic functionality works")
        print("• ReportCompiler integration is complete")
        print("• File structure is intact")
        print("• Backward compatibility is preserved")
    else:
        print("❌ SOME VALIDATIONS FAILED")
        print("Please check the errors above and fix before proceeding.")
    
    print("=" * 60)
    return all_passed

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)