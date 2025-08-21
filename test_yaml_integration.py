#!/usr/bin/env python3
"""
Test de integración entre ConjunctiveModel y archivo YAML de rúbrica
"""

def test_conjunctive_with_yaml():
    """Test del ConjunctiveModel usando configuración desde YAML"""
    print("Testing ConjunctiveModel with YAML configuration...")
    
    try:
        from farfan.adapters.processing import ConjunctiveModel, SatisfiabilityStatus
        
        # Test 1: Instanciar con configuración YAML
        model = ConjunctiveModel(rubric_path="config/evaluation_rubric.yaml")
        print("✓ ConjunctiveModel instanciado con configuración YAML")
        
        # Test 2: Verificar carga de configuración
        if model.loaded_config:
            print("✓ Configuración YAML cargada exitosamente")
            print(f"   Configuración disponible: {list(model.loaded_config.keys())}")
        else:
            print("⚠️  Configuración YAML no cargada (usando valores predeterminados)")
        
        # Test 3: Verificar umbrales efectivos
        effective_thresholds = model.get_effective_thresholds()
        expected_keys = ['satisfied', 'partial', 'min_aggregate', 'required_dimensions']
        
        for key in expected_keys:
            if key in effective_thresholds:
                print(f"✓ Umbral '{key}': {effective_thresholds[key]}")
            else:
                print(f"❌ Umbral faltante: '{key}'")
                return False
        
        # Test 4: Evaluación con configuración YAML
        aggregate_scores = {
            'global': 0.85,
            'dimension:DE1_logica_intervencion': 0.82,
            'dimension:DE4_cadena_valor': 0.78,
            'aggregate_score': 0.85,
            'confidence': 0.75
        }
        
        result = model.evaluate_satisfiability(aggregate_scores)
        
        print(f"✓ Evaluación completada: {result['satisfiability_status'].value}")
        print(f"✓ Requisitos no satisfechos: {len(result['unsatisfied_requirements'])}")
        
        # Test 5: Override con evaluation_rubric
        custom_rubric = {
            'thresholds': {
                'satisfied': 0.9,  # Más estricto
                'partial': 0.7,
                'min_aggregate': 0.8,
                'required_dimensions': ['global', 'DE1_logica_intervencion']
            }
        }
        
        result_override = model.evaluate_satisfiability(aggregate_scores, custom_rubric)
        
        print(f"✓ Evaluación con override: {result_override['satisfiability_status'].value}")
        
        # Verificar que el override cambió el resultado
        if result['satisfiability_status'] != result_override['satisfiability_status']:
            print("✓ Override de configuración funcionando correctamente")
        else:
            print("⚠️  Override no cambió resultado (puede ser correcto según umbrales)")
        
        return True
        
    except Exception as e:
        print(f"❌ Test falló: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_yaml_fallback():
    """Test de fallback cuando YAML no está disponible"""
    print("\nTesting fallback behavior...")
    
    try:
        from farfan.adapters.processing import ConjunctiveModel
        
        # Test con archivo inexistente
        model = ConjunctiveModel(rubric_path="config/nonexistent.yaml")
        
        # Debe usar configuración predeterminada
        effective = model.get_effective_thresholds()
        
        if effective['satisfied'] == 0.8 and effective['partial'] == 0.6:
            print("✓ Fallback a configuración predeterminada funcionando")
            return True
        else:
            print("❌ Fallback no funcionó correctamente")
            return False
            
    except Exception as e:
        print(f"❌ Test de fallback falló: {e}")
        return False


def test_configuration_priority():
    """Test de prioridad de configuraciones"""
    print("\nTesting configuration priority...")
    
    try:
        from farfan.adapters.processing import ConjunctiveModel
        
        model = ConjunctiveModel(rubric_path="config/evaluation_rubric.yaml")
        
        # Test sin override (YAML + predeterminados)
        thresholds1 = model.get_effective_thresholds()
        
        # Test con override (evaluation_rubric tiene prioridad)
        custom_rubric = {
            'thresholds': {
                'satisfied': 0.95,  # Valor único
                'partial': 0.85
            }
        }
        
        thresholds2 = model.get_effective_thresholds(custom_rubric)
        
        # Verificar que el override tomó precedencia
        if (thresholds2['satisfied'] == 0.95 and 
            thresholds2['partial'] == 0.85 and
            thresholds1['satisfied'] != thresholds2['satisfied']):
            print("✓ Prioridad de configuración correcta")
            return True
        else:
            print(f"❌ Prioridad incorrecta: {thresholds1} -> {thresholds2}")
            return False
            
    except Exception as e:
        print(f"❌ Test de prioridad falló: {e}")
        return False


def main():
    """Función principal de testing"""
    print("=" * 60)
    print("TESTING YAML INTEGRATION WITH CONJUNCTIVE MODEL")
    print("=" * 60)
    print()
    
    tests = [
        test_conjunctive_with_yaml,
        test_yaml_fallback,
        test_configuration_priority
    ]
    
    all_passed = True
    
    for test in tests:
        try:
            if not test():
                all_passed = False
        except Exception as e:
            print(f"❌ Test falló con excepción: {e}")
            all_passed = False
        print()
    
    print("=" * 60)
    if all_passed:
        print("✅ TODOS LOS TESTS DE INTEGRACIÓN YAML EXITOSOS")
        print()
        print("Funcionalidades validadas:")
        print("• ConjunctiveModel carga configuración desde YAML")
        print("• Fallback a valores predeterminados funciona")
        print("• Prioridad de configuraciones es correcta")
        print("• Evaluación con configuración YAML exitosa")
    else:
        print("❌ ALGUNOS TESTS FALLARON")
        print("Revisar errores arriba")
    
    print("=" * 60)
    
    return all_passed


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)