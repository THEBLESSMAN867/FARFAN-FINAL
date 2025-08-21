#!/usr/bin/env python3
"""
Validación básica del archivo YAML de rúbrica sin dependencias externas
"""

import json
import os
from pathlib import Path


def validate_yaml_structure():
    """Validación básica de estructura del archivo YAML"""
    print("Validando estructura de config/evaluation_rubric.yaml...")
    
    yaml_path = "config/evaluation_rubric.yaml"
    
    if not os.path.exists(yaml_path):
        print(f"❌ Archivo no encontrado: {yaml_path}")
        return False
    
    print(f"✓ Archivo existe: {yaml_path}")
    
    # Verificar que el archivo no esté vacío
    with open(yaml_path, 'r', encoding='utf-8') as f:
        content = f.read().strip()
    
    if not content:
        print("❌ Archivo está vacío")
        return False
    
    print(f"✓ Archivo tiene contenido ({len(content)} caracteres)")
    
    # Verificar secciones principales (búsqueda textual simple)
    required_sections = [
        'metadata:',
        'thresholds:',
        'dimensiones_evaluacion:',
        'DE1_logica_intervencion:',
        'DE2_inclusion_tematica:',
        'DE3_planificacion_presupuestal:',
        'DE4_cadena_valor:',
        'ponderacion_final:',
        'conjunctive_evaluation:'
    ]
    
    missing_sections = []
    for section in required_sections:
        if section not in content:
            missing_sections.append(section)
    
    if missing_sections:
        print("❌ Secciones faltantes:")
        for section in missing_sections:
            print(f"   - {section}")
        return False
    
    print("✓ Todas las secciones principales están presentes")
    
    # Verificar configuración de umbrales para ConjunctiveModel
    conjunctive_configs = [
        'satisfied: 0.8',
        'partial: 0.6', 
        'min_aggregate: 0.7',
        'required_dimensions:'
    ]
    
    missing_configs = []
    for config in conjunctive_configs:
        if config not in content:
            missing_configs.append(config)
    
    if missing_configs:
        print("⚠️  Configuraciones conjunctivas faltantes:")
        for config in missing_configs:
            print(f"   - {config}")
    else:
        print("✓ Configuración conjunctiva completa")
    
    # Verificar ponderaciones
    ponderaciones = [
        'DE1_logica_intervencion: 0.35',
        'DE2_inclusion_tematica: 0.25',
        'DE3_planificacion_presupuestal: 0.20',
        'DE4_cadena_valor: 0.20'
    ]
    
    ponderaciones_encontradas = []
    for ponderacion in ponderaciones:
        if ponderacion in content:
            ponderaciones_encontradas.append(ponderacion)
    
    print(f"✓ Ponderaciones encontradas: {len(ponderaciones_encontradas)}/{len(ponderaciones)}")
    
    # Verificar estructura de preguntas (búsqueda de patrones)
    question_patterns = ['Q1:', 'Q2:', 'Q3:', 'Q4:', 'Q5:', 'Q6:']
    questions_found = sum(1 for pattern in question_patterns if pattern in content)
    print(f"✓ Preguntas identificadas: {questions_found}")
    
    # Verificar códigos de dimensión
    dimension_codes = ['codigo: "03100"', 'codigo: "IT 03100"']
    codes_found = sum(1 for code in dimension_codes if code in content)
    print(f"✓ Códigos de dimensión encontrados: {codes_found}")
    
    return True


def validate_integration_compatibility():
    """Valida compatibilidad con ConjunctiveModel"""
    print("\nValidando compatibilidad con ConjunctiveModel...")
    
    yaml_path = "config/evaluation_rubric.yaml"
    
    with open(yaml_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar que tiene la configuración necesaria para ConjunctiveModel
    required_for_conjunctive = [
        'thresholds:',
        'satisfied:',
        'partial:', 
        'min_aggregate:',
        'required_dimensions:',
        'conjunctive_evaluation:',
        'enable: true'
    ]
    
    compatibility_score = 0
    for requirement in required_for_conjunctive:
        if requirement in content:
            compatibility_score += 1
        else:
            print(f"⚠️  Configuración faltante: {requirement}")
    
    compatibility_percentage = (compatibility_score / len(required_for_conjunctive)) * 100
    
    if compatibility_percentage >= 80:
        print(f"✓ Compatible con ConjunctiveModel ({compatibility_percentage:.1f}%)")
        return True
    else:
        print(f"❌ Compatibilidad insuficiente ({compatibility_percentage:.1f}%)")
        return False


def validate_file_accessibility():
    """Valida que el archivo sea accesible desde el código"""
    print("\nValidando accesibilidad desde código...")
    
    try:
        # Simular la carga que haría ConjunctiveModel
        yaml_path = "config/evaluation_rubric.yaml"
        
        with open(yaml_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verificar que se puede leer sin errores
        if len(content) > 0:
            print("✓ Archivo legible desde Python")
        
        # Verificar estructura de directorio
        config_dir = Path("config")
        if config_dir.exists() and config_dir.is_dir():
            print("✓ Directorio config/ existe")
        
        return True
        
    except Exception as e:
        print(f"❌ Error de accesibilidad: {e}")
        return False


def generate_summary():
    """Genera resumen del archivo de rúbrica"""
    print("\n" + "="*50)
    print("RESUMEN DEL ARCHIVO DE RÚBRICA")
    print("="*50)
    
    yaml_path = "config/evaluation_rubric.yaml"
    
    with open(yaml_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Estadísticas básicas
    lines = content.split('\n')
    print(f"Líneas totales: {len(lines)}")
    print(f"Caracteres totales: {len(content)}")
    
    # Contar elementos
    dimensions = content.count('_evaluacion:') if '_evaluacion:' in content else content.count('DE')
    questions = sum(1 for line in lines if line.strip().startswith(('Q', 'E', 'D', 'O', 'T', 'S', 'G', 'A', 'R')) and ':' in line)
    
    print(f"Dimensiones estimadas: {dimensions}")  
    print(f"Elementos (preguntas/criterios) estimados: {questions}")
    
    # Verificar secciones clave
    key_sections = [
        ('Metadatos', 'metadata:'),
        ('Umbrales', 'thresholds:'), 
        ('Dimensiones', 'dimensiones_evaluacion:'),
        ('Ponderación', 'ponderacion_final:'),
        ('Validación', 'validacion:'),
        ('Evaluación Conjunctiva', 'conjunctive_evaluation:')
    ]
    
    print("\nSecciones encontradas:")
    for name, pattern in key_sections:
        status = "✓" if pattern in content else "❌"
        print(f"  {status} {name}")
    
    print("\n" + "="*50)


def main():
    """Función principal de validación"""
    print("VALIDACIÓN DE ARCHIVO DE RÚBRICA YAML")
    print("=" * 50)
    print()
    
    validations = [
        validate_yaml_structure,
        validate_integration_compatibility,
        validate_file_accessibility
    ]
    
    all_passed = True
    
    for validation in validations:
        try:
            if not validation():
                all_passed = False
        except Exception as e:
            print(f"❌ Validación falló con excepción: {e}")
            all_passed = False
        print()
    
    generate_summary()
    
    if all_passed:
        print("✅ TODAS LAS VALIDACIONES EXITOSAS")
        print("El archivo YAML de rúbrica está listo para uso con ConjunctiveModel")
    else:
        print("❌ ALGUNAS VALIDACIONES FALLARON")
        print("Revisar errores arriba antes de usar el archivo")
    
    return all_passed


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)