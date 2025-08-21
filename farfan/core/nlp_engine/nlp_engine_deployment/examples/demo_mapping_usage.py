"""
Demo script showing how to use the DNP Question Mapping System
Demonstrates the complete workflow from mapping creation to validation
"""

import sys
import os
import json
import tempfile
from pathlib import Path

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from farfan.core.mapping import (
    DNPQuestionMappingSystem,
    QuestionMapping,
    DNPValueChainPosition,
    DecalogoPoint
)
from farfan.core.validation import (
    MappingValidator,
    ValidationSeverity
)
from farfan.core.catalog import (
    QuestionCatalogSystem,
    ImportFormat,
    ImportStatus
)


def demo_basic_mapping_operations():
    """Demonstrate basic mapping operations"""
    print("=== Demo: Basic Mapping Operations ===")
    
    # Initialize mapping system
    mapping_system = DNPQuestionMappingSystem()
    print(f"Initialized system with {len(mapping_system.mappings)} default mappings")
    
    # Get mapping statistics
    stats = mapping_system.get_mapping_statistics()
    print(f"\nMapping Statistics:")
    print(f"  Total questions: {stats['total_questions']}")
    print(f"  By dimension: {stats['by_dimension']}")
    print(f"  By Decálogo point: {len(stats['by_decalogo_point'])} points covered")
    print(f"  By value chain position: {len(stats['by_value_chain_position'])} positions used")
    
    # Demonstrate filtering
    print(f"\nFiltering Examples:")
    de1_questions = mapping_system.get_mappings_by_dimension("DE1")
    print(f"  DE1 questions: {len(de1_questions)}")
    
    security_questions = mapping_system.get_mappings_by_decalogo_point(DecalogoPoint.VIDA_SEGURIDAD)
    print(f"  Security-related questions: {len(security_questions)}")
    
    product_questions = mapping_system.get_mappings_by_value_chain_position(DNPValueChainPosition.PRODUCTS)
    print(f"  Product-level questions: {len(product_questions)}")
    
    return mapping_system


def demo_validation_system(mapping_system):
    """Demonstrate validation system"""
    print("\n=== Demo: Validation System ===")
    
    # Initialize validator
    validator = MappingValidator(mapping_system)
    
    # Run comprehensive validation
    validation_result = validator.validate_comprehensive()
    
    print(f"Validation Results:")
    print(f"  Overall Score: {validation_result.overall_score:.1f}/100")
    print(f"  Status: {'PASSED' if validation_result.is_valid else 'FAILED'}")
    print(f"  Issues Found: {len(validation_result.issues)}")
    
    # Show issues by severity
    issues_by_severity = {}
    for issue in validation_result.issues:
        severity = issue.severity.value
        issues_by_severity[severity] = issues_by_severity.get(severity, 0) + 1
    
    if issues_by_severity:
        print(f"  Issues by severity: {issues_by_severity}")
    
    # Show compliance metrics
    if validation_result.compliance_metrics:
        print(f"\nCompliance Metrics:")
        for metric, value in validation_result.compliance_metrics.items():
            if isinstance(value, float):
                print(f"  {metric.replace('_', ' ').title()}: {value:.1%}")
    
    # Test individual question validation
    print(f"\nIndividual Question Validation:")
    test_questions = ["Q1", "D1", "G1", "CV1"]
    for question_id in test_questions:
        is_valid = validator.validate_question_before_use(question_id)
        print(f"  {question_id}: {'VALID' if is_valid else 'INVALID'}")
    
    return validator


def demo_catalog_import_export():
    """Demonstrate catalog import/export functionality"""
    print("\n=== Demo: Catalog Import/Export ===")
    
    # Initialize catalog system
    catalog_system = QuestionCatalogSystem()
    
    # Create sample questions for import
    sample_questions = {
        "questions": [
            {
                "question_id": "DEMO_Q1",
                "dimension_id": "DE1",
                "question_text": "¿El PDT define productos medibles para seguridad ciudadana?",
                "expected_evidence": "Listado exhaustivo de productos concretos y medibles con metas cuantificables para reducir violencia y mejorar convivencia",
                "decalogo_point": 1,
                "value_chain_position": "products",
                "mandatory": True,
                "weight": 1.2,
                "category": "intervention_logic",
                "source": "Demo_DNP_Methodology"
            },
            {
                "question_id": "DEMO_D1",
                "dimension_id": "DE2", 
                "question_text": "Línea base 2023 con fuente citada para salud materno-infantil",
                "expected_evidence": "Tabla o gráfico con indicadores de mortalidad materno-infantil 2023 con referencia DANE-EEVV",
                "decalogo_point": 4,
                "value_chain_position": "inputs",
                "mandatory": True,
                "weight": 1.0,
                "subdimension": "2.1_diagnostico",
                "category": "health_diagnosis"
            },
            {
                "question_id": "DEMO_G1",
                "dimension_id": "DE3",
                "question_text": "¿Existe identificación de fuentes diversificadas para programas ambientales?",
                "expected_evidence": "Listado detallado: SGP ambiental, SGR, Fondo de Compensación Ambiental, cooperación internacional",
                "decalogo_point": 3,
                "value_chain_position": "inputs",
                "mandatory": True,
                "weight": 1.0,
                "category": "budget_planning"
            },
            {
                "question_id": "DEMO_CV1",
                "dimension_id": "DE4",
                "question_text": "Diagnóstico con brechas claras para protección de líderes sociales",
                "expected_evidence": "Caracterización territorial de riesgos y amenazas con análisis diferencial urbano-rural",
                "decalogo_point": 8,
                "value_chain_position": "inputs",
                "mandatory": True,
                "weight": 1.0,
                "category": "value_chain_inputs"
            }
        ]
    }
    
    # Create temporary file for import
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(sample_questions, f, indent=2, ensure_ascii=False)
        temp_file = f.name
    
    try:
        # Import questions
        print(f"Importing questions from temporary file...")
        import_result = catalog_system.import_questions_from_json(temp_file, validate_immediately=True)
        
        print(f"Import Results:")
        print(f"  Status: {import_result.status.value.upper()}")
        print(f"  Imported: {import_result.imported_count}")
        print(f"  Errors: {import_result.error_count}")
        
        if import_result.errors:
            print(f"  Error details: {import_result.errors[:3]}")  # Show first 3 errors
        
        # Show catalog statistics
        catalog_stats = catalog_system.get_catalog_statistics()
        print(f"\nCatalog Statistics:")
        print(f"  Total questions in catalog: {catalog_stats['total_questions']}")
        print(f"  Questions with complete mappings: {catalog_stats['completeness']['with_mappings']}")
        
        # Demonstrate filtering
        print(f"\nFiltering Demonstrations:")
        de1_questions = catalog_system.get_questions_by_dimension("DE1")
        print(f"  DE1 questions: {len(de1_questions)}")
        
        health_questions = catalog_system.get_questions_by_decalogo_point(4)
        print(f"  Health-related questions: {len(health_questions)}")
        
        input_questions = catalog_system.get_questions_by_value_chain_position("inputs")
        print(f"  Input-level questions: {len(input_questions)}")
        
        # Test individual question validation for pipeline use
        print(f"\nPipeline Readiness Validation:")
        demo_questions = ["DEMO_Q1", "DEMO_D1", "DEMO_G1", "DEMO_CV1"]
        for question_id in demo_questions:
            is_ready = catalog_system.validate_question_before_pipeline_use(question_id)
            print(f"  {question_id}: {'READY' if is_ready else 'NOT READY'}")
        
        # Generate reports
        print(f"\nGenerating Reports...")
        import_report = catalog_system.generate_import_report(import_result)
        print(f"Import report generated ({len(import_report)} characters)")
        
        if import_result.validation_result:
            validation_report = catalog_system.validator.generate_validation_report(import_result.validation_result)
            print(f"Validation report generated ({len(validation_report)} characters)")
        
    finally:
        # Cleanup
        os.unlink(temp_file)
    
    return catalog_system


def demo_export_template():
    """Demonstrate template export functionality"""
    print("\n=== Demo: Template Export ===")
    
    catalog_system = QuestionCatalogSystem()
    
    # Export templates in different formats
    formats = [
        (ImportFormat.JSON, "json"),
        (ImportFormat.CSV, "csv")
    ]
    
    for format_type, extension in formats:
        temp_file = f"template_demo.{extension}"
        try:
            catalog_system.export_catalog_template(temp_file, format_type)
            file_size = os.path.getsize(temp_file)
            print(f"  Exported {format_type.value.upper()} template: {temp_file} ({file_size} bytes)")
            
            # Show first few lines for demonstration
            if format_type == ImportFormat.JSON:
                with open(temp_file, 'r') as f:
                    content = f.read()
                    lines = content.split('\n')[:10]
                    print(f"    Preview (first 10 lines):")
                    for line in lines:
                        print(f"    {line}")
            
        except Exception as e:
            print(f"  Error exporting {format_type.value}: {e}")
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)


def demo_advanced_scenarios():
    """Demonstrate advanced usage scenarios"""
    print("\n=== Demo: Advanced Scenarios ===")
    
    # Initialize systems
    mapping_system = DNPQuestionMappingSystem()
    catalog_system = QuestionCatalogSystem()
    
    # Scenario 1: Update existing mappings
    print(f"\nScenario 1: Dynamic Mapping Updates")
    original_mapping = mapping_system.get_mapping("Q1")
    print(f"  Original Q1 mapping: {original_mapping.decalogo_point.name} -> {original_mapping.value_chain_position.value}")
    
    # Update to different point
    mapping_system.update_mapping("Q1", DecalogoPoint.SALUD, DNPValueChainPosition.RESULTS)
    updated_mapping = mapping_system.get_mapping("Q1")
    print(f"  Updated Q1 mapping: {updated_mapping.decalogo_point.name} -> {updated_mapping.value_chain_position.value}")
    
    # Scenario 2: Export and re-import mappings
    print(f"\nScenario 2: Export/Re-import Cycle")
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        export_file = f.name
    
    try:
        # Export current mappings
        mapping_system.export_mappings(export_file)
        with open(export_file, 'r') as f:
            exported_data = json.load(f)
        print(f"  Exported {len(exported_data)} mappings to file")
        
        # Create new system and import
        new_system = DNPQuestionMappingSystem()
        # Clear default mappings first
        new_system.mappings = {}
        
        import_result = new_system.import_mappings(export_file)
        print(f"  Re-imported with validation: {'SUCCESS' if import_result.is_valid else 'FAILED'}")
        print(f"  New system has {len(new_system.mappings)} mappings")
        
    finally:
        os.unlink(export_file)
    
    # Scenario 3: Cross-dimension analysis
    print(f"\nScenario 3: Cross-dimensional Analysis")
    
    # Find questions that span multiple value chain positions for same Decálogo point
    decalogo_coverage = {}
    for mapping in mapping_system.mappings.values():
        point = mapping.decalogo_point.value
        position = mapping.value_chain_position.value
        
        if point not in decalogo_coverage:
            decalogo_coverage[point] = set()
        decalogo_coverage[point].add(position)
    
    print(f"  Decálogo points with broad value chain coverage:")
    for point, positions in decalogo_coverage.items():
        if len(positions) >= 3:
            point_name = DecalogoPoint(point).name
            print(f"    Point {point} ({point_name}): {len(positions)} positions - {sorted(positions)}")


def main():
    """Main demo function"""
    print("DNP Question Mapping System - Comprehensive Demo")
    print("=" * 60)
    
    try:
        # Run all demonstrations
        mapping_system = demo_basic_mapping_operations()
        validator = demo_validation_system(mapping_system)
        catalog_system = demo_catalog_import_export()
        demo_export_template()
        demo_advanced_scenarios()
        
        print("\n" + "=" * 60)
        print("Demo completed successfully!")
        print("\nKey Takeaways:")
        print("1. All questions must have both Decálogo point and value chain position mappings")
        print("2. Validation ensures data integrity and DNP compliance")
        print("3. Catalog system supports multiple import/export formats")
        print("4. Pipeline validation prevents invalid questions from being used")
        print("5. The system supports comprehensive reporting and analysis")
        
    except Exception as e:
        print(f"\nDemo failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()