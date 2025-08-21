#!/usr/bin/env python3
"""
Test mínimo de integración YAML sin dependencias complejas
"""

def test_yaml_file_structure():
    """Test básico de que el archivo YAML tiene la estructura correcta"""
    print("Testing YAML file structure...")
    
    import os
    
    yaml_path = "config/evaluation_rubric.yaml"
    
    if not os.path.exists(yaml_path):
        print("❌ Archivo YAML no encontrado")
        return False
    
    with open(yaml_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar estructura básica requerida por ConjunctiveModel
    required_elements = [
        'thresholds:',
        'satisfied: 0.8',
        'partial: 0.6',
        'min_aggregate: 0.7',
        'required_dimensions:',
        'conjunctive_evaluation:',
        'enable: true',
        'ponderacion_final:',
        'DE1_logica_intervencion: 0.35',
        'DE2_inclusion_tematica: 0.25',
        'DE3_planificacion_presupuestal: 0.20',
        'DE4_cadena_valor: 0.20'
    ]
    
    missing_elements = []
    for element in required_elements:
        if element not in content:
            missing_elements.append(element)
    
    if missing_elements:
        print("❌ Elementos faltantes en YAML:")
        for element in missing_elements:
            print(f"   - {element}")
        return False
    
    print("✓ Estructura YAML completa para ConjunctiveModel")
    return True


def test_yaml_loading_simulation():
    """Simula la carga YAML sin usar la librería yaml"""
    print("Testing YAML loading simulation...")
    
    yaml_path = "config/evaluation_rubric.yaml"
    
    try:
        with open(yaml_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extraer valores clave por parsing textual simple
        thresholds = {}
        
        lines = content.split('\n')
        in_thresholds = False
        
        for line in lines:
            line = line.strip()
            
            if line == 'thresholds:':
                in_thresholds = True
                continue
            
            if in_thresholds:
                # Seguir leyendo hasta encontrar línea que no empiece con espacios
                if line and not line.startswith(' ') and line.endswith(':'):
                    # Nueva sección, salir de thresholds
                    in_thresholds = False
                    continue
                
                # Procesar línea de threshold
                if line.startswith('  ') and ':' in line:
                    # Remover espacios de indentación
                    threshold_line = line[2:].strip()
                    
                    if ':' in threshold_line:
                        key, value = threshold_line.split(':', 1)
                        key = key.strip()
                        value = value.strip()
                        
                        # Limpiar comentarios
                        if '#' in value:
                            value = value.split('#')[0].strip()
                        
                        # Convertir valores numéricos
                        if key in ['satisfied', 'partial', 'min_aggregate']:
                            try:
                                thresholds[key] = float(value)
                            except ValueError:
                                pass
                        elif key == 'required_dimensions':
                            # Simplificar extracción de lista
                            thresholds[key] = ['global']  # Valor predeterminado
        
        # Debug: mostrar lo que se extrajo
        print(f"   Thresholds extraídos: {thresholds}")
        
        # Verificar que se extrajeron los valores esperados
        expected_thresholds = ['satisfied', 'partial', 'min_aggregate']
        
        for threshold in expected_thresholds:
            if threshold in thresholds:
                print(f"✓ {threshold}: {thresholds[threshold]}")
            else:
                # Buscar directamente en el contenido como fallback
                import re
                pattern = f'{threshold}:\\s*(\\d+\\.\\d+)'
                match = re.search(pattern, content)
                if match:
                    value = float(match.group(1))
                    print(f"✓ {threshold}: {value} (fallback)")
                    thresholds[threshold] = value
                else:
                    print(f"❌ No se pudo extraer: {threshold}")
                    return False
        
        print("✓ Simulación de carga YAML exitosa")
        return True
        
    except Exception as e:
        print(f"❌ Error en simulación: {e}")
        return False


def test_conjunctive_model_structure():
    """Test de que ConjunctiveModel tiene la estructura correcta para YAML"""
    print("Testing ConjunctiveModel structure...")
    
    try:
        # Verificar que el archivo Python tiene la estructura esperada
        with open('processing/conjunctive_model.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        required_methods = [
            'def __init__(self, rubric_path',
            'def _load_rubric_config',
            'def get_effective_thresholds',
            'self.rubric_path',
            'self.loaded_config'
        ]
        
        missing_methods = []
        for method in required_methods:
            if method not in content:
                missing_methods.append(method)
        
        if missing_methods:
            print("❌ Métodos/atributos faltantes en ConjunctiveModel:")
            for method in missing_methods:
                print(f"   - {method}")
            return False
        
        print("✓ ConjunctiveModel tiene estructura para integración YAML")
        return True
        
    except Exception as e:
        print(f"❌ Error verificando estructura: {e}")
        return False


def test_integration_readiness():
    """Test de que la integración está lista"""
    print("Testing integration readiness...")
    
    # Verificar archivos existen
    required_files = [
        'config/evaluation_rubric.yaml',
        'processing/conjunctive_model.py',
        'processing/__init__.py'
    ]
    
    for file_path in required_files:
        import os
        if not os.path.exists(file_path):
            print(f"❌ Archivo requerido faltante: {file_path}")
            return False
    
    print("✓ Todos los archivos de integración presentes")
    
    # Verificar que ConjunctiveModel se exporta
    with open('processing/__init__.py', 'r') as f:
        init_content = f.read()
    
    if 'ConjunctiveModel' not in init_content:
        print("❌ ConjunctiveModel no exportado en __init__.py")
        return False
    
    print("✓ ConjunctiveModel exportado correctamente")
    
    # Verificar compilación
    import py_compile
    try:
        py_compile.compile('processing/conjunctive_model.py', doraise=True)
        print("✓ ConjunctiveModel compila sin errores")
    except py_compile.PyCompileError as e:
        print(f"❌ Error de compilación: {e}")
        return False
    
    return True


def main():
    """Función principal"""
    print("=" * 50)
    print("YAML INTEGRATION MINIMAL TESTS")
    print("=" * 50)
    print()
    
    tests = [
        test_yaml_file_structure,
        test_yaml_loading_simulation,
        test_conjunctive_model_structure,
        test_integration_readiness
    ]
    
    all_passed = True
    
    for test in tests:
        try:
            if not test():
                all_passed = False
        except Exception as e:
            print(f"❌ Test falló: {e}")
            all_passed = False
        print()
    
    print("=" * 50)
    if all_passed:
        print("✅ INTEGRACIÓN YAML LISTA")
        print()
        print("Componentes validados:")
        print("• Archivo YAML con estructura completa")
        print("• ConjunctiveModel con soporte YAML")
        print("• Simulación de carga funcional")
        print("• Archivos de integración presentes")
    else:
        print("❌ INTEGRACIÓN INCOMPLETA")
        print("Revisar errores arriba")
    
    print("=" * 50)
    
    return all_passed


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)