#!/usr/bin/env python3
"""
Test script para verificar la integración del ConjunctiveModel en el pipeline.
"""

import pytest
import json
from pathlib import Path
from typing import Dict, Any

# Importar el pipeline completo con la integración
from farfan.adapters.processing import ConjunctiveModel, SatisfiabilityStatus, ReportCompiler
from examples.pipeline_example import TracedPipeline


def test_conjunctive_model_standalone():
    """Test del ConjunctiveModel como componente independiente."""
    print("Testing ConjunctiveModel standalone...")
    
    model = ConjunctiveModel()
    
    # Caso 1: Todas las puntuaciones satisfechas
    aggregate_scores_high = {
        'global': 0.85,
        'dimension:technical': 0.82,
        'punto_decalogo:1': 0.80,
        'punto_decalogo:2': 0.83,
        'aggregate_score': 0.85,
        'confidence': 0.75
    }
    
    evaluation_rubric_high = {
        'thresholds': {
            'satisfied': 0.8,
            'partial': 0.6,
            'min_aggregate': 0.7,
            'required_dimensions': ['technical']
        }
    }
    
    result_high = model.evaluate_satisfiability(aggregate_scores_high, evaluation_rubric_high)
    
    assert result_high['satisfiability_status'] == SatisfiabilityStatus.SATISFIED
    assert len(result_high['unsatisfied_requirements']) == 0
    assert 'evaluation_id' in result_high
    assert 'requirement_details' in result_high
    
    print(f"✓ High scores -> {result_high['satisfiability_status'].value}")
    print(f"  Unsatisfied requirements: {len(result_high['unsatisfied_requirements'])}")
    
    # Caso 2: Puntuaciones mixtas (parciales)
    aggregate_scores_mixed = {
        'global': 0.65,  # Parcial
        'dimension:technical': 0.75,  # Parcial
        'punto_decalogo:1': 0.50,  # Insatisfecho
        'aggregate_score': 0.65,
        'confidence': 0.60
    }
    
    result_mixed = model.evaluate_satisfiability(aggregate_scores_mixed, evaluation_rubric_high)
    
    assert result_mixed['satisfiability_status'] == SatisfiabilityStatus.PARTIAL
    assert len(result_mixed['unsatisfied_requirements']) > 0
    
    print(f"✓ Mixed scores -> {result_mixed['satisfiability_status'].value}")
    print(f"  Unsatisfied requirements: {len(result_mixed['unsatisfied_requirements'])}")
    
    # Caso 3: Puntuaciones bajas (insatisfechas)
    aggregate_scores_low = {
        'global': 0.40,
        'dimension:technical': 0.45,
        'punto_decalogo:1': 0.30,
        'aggregate_score': 0.40,
        'confidence': 0.30
    }
    
    result_low = model.evaluate_satisfiability(aggregate_scores_low, evaluation_rubric_high)
    
    assert result_low['satisfiability_status'] == SatisfiabilityStatus.UNSATISFIED
    assert len(result_low['unsatisfied_requirements']) > 0
    
    print(f"✓ Low scores -> {result_low['satisfiability_status'].value}")
    print(f"  Unsatisfied requirements: {len(result_low['unsatisfied_requirements'])}")
    
    print("ConjunctiveModel standalone tests passed ✓\n")


def test_conjunctive_integration_in_report_compiler():
    """Test de la integración en ReportCompiler."""
    print("Testing ConjunctiveModel integration in ReportCompiler...")
    
    compiler = ReportCompiler()
    
    # Evidencia simulada
    scored_evidence = [
        {
            "evidence_id": "evidence_1",
            "relevance_score": 0.85,
            "source_path": "test_doc.pdf",
            "source_section": "Results",
            "text": "This is test evidence with high relevance.",
            "trace_id": "trace_001"
        },
        {
            "evidence_id": "evidence_2", 
            "relevance_score": 0.75,
            "source_path": "test_doc.pdf",
            "source_section": "Methodology",
            "text": "Additional evidence for testing purposes.",
            "trace_id": "trace_002"
        }
    ]
    
    # Puntuaciones agregadas simuladas
    aggregate_scores = {
        'global': 0.80,
        'dimension:technical': 0.75,
        'punto_decalogo:1': 0.82,
        'aggregate_score': 0.80,
        'confidence': 0.70
    }
    
    query_context = {"query": "Test query for conjunctive integration"}
    
    report_config = {
        "type": "standard",
        "include_lineage": True,
        "enable_conjunctive_evaluation": True,
        "evaluation_rubric": {
            "thresholds": {
                "satisfied": 0.8,
                "partial": 0.6,
                "min_aggregate": 0.7,
                "required_dimensions": ["technical"]
            }
        }
    }
    
    # Compilar reporte con evaluación conjuntiva
    final_report = compiler.compile_final_report(
        scored_evidence, aggregate_scores, query_context, report_config
    )
    
    # Verificar que la integración es no disruptiva
    assert "report_id" in final_report
    assert "aggregate_scores" in final_report
    assert "executive_summary" in final_report
    assert "detailed_findings" in final_report
    
    # Verificar que los nuevos campos están presentes
    assert "satisfiability_status" in final_report
    assert "unsatisfied_requirements" in final_report
    assert "conjunctive_evaluation" in final_report
    
    # Verificar backward compatibility
    assert final_report["aggregate_scores"] == aggregate_scores
    
    print(f"✓ Report compiled with satisfiability_status: {final_report['satisfiability_status'].value}")
    print(f"✓ Unsatisfied requirements: {len(final_report['unsatisfied_requirements'])}")
    print(f"✓ Conjunctive evaluation ID: {final_report['conjunctive_evaluation']['evaluation_id'][:12]}...")
    print("ReportCompiler integration tests passed ✓\n")


def test_conjunctive_integration_disabled():
    """Test que la evaluación conjuntiva se puede deshabilitar."""
    print("Testing ConjunctiveModel integration disabled...")
    
    compiler = ReportCompiler()
    
    scored_evidence = []
    aggregate_scores = {'global': 0.80, 'aggregate_score': 0.80, 'confidence': 0.70}
    query_context = {"query": "Test query"}
    
    # Configuración con evaluación conjuntiva deshabilitada
    report_config = {
        "type": "standard",
        "enable_conjunctive_evaluation": False
    }
    
    final_report = compiler.compile_final_report(
        scored_evidence, aggregate_scores, query_context, report_config
    )
    
    # Verificar que los campos conjuntivos NO están presentes
    assert "satisfiability_status" not in final_report
    assert "unsatisfied_requirements" not in final_report
    assert "conjunctive_evaluation" not in final_report
    
    # Verificar que el resto del reporte funciona normalmente
    assert "report_id" in final_report
    assert "aggregate_scores" in final_report
    
    print("✓ Conjunctive evaluation successfully disabled")
    print("✓ Report generated normally without conjunctive fields")
    print("ConjunctiveModel disable tests passed ✓\n")


def test_full_pipeline_integration():
    """Test completo del pipeline con evaluación conjuntiva."""
    print("Testing full pipeline integration...")
    
    # Crear documentos de prueba
    sample_dir = Path("test_sample_documents")
    sample_dir.mkdir(exist_ok=True)
    
    doc_content = """
    Executive Summary
    This document presents a comprehensive analysis of the proposed system.
    The technical evaluation shows positive results.
    
    Results
    Performance metrics indicate 85% improvement in throughput.
    System reliability has increased significantly.
    User satisfaction scores are consistently high.
    
    Conclusions
    The implementation successfully meets all technical requirements.
    Operational benefits exceed initial projections.
    """
    
    doc_path = sample_dir / "test_document.txt"
    with open(doc_path, "w") as f:
        f.write(doc_content)
    
    # Configuración del pipeline con evaluación conjuntiva
    pipeline = TracedPipeline()
    query = "What are the performance results and system benefits?"
    
    config = {
        "chunk_size": 256,
        "top_k": 5,
        "scoring_method": "weighted",
        "aggregation_method": "top_k_mean",
        "report_type": "comprehensive",
        "enable_conjunctive_evaluation": True,
        "evaluation_rubric": {
            "thresholds": {
                "satisfied": 0.7,
                "partial": 0.5,
                "min_aggregate": 0.6,
                "required_dimensions": ["global"]
            }
        }
    }
    
    try:
        # Procesar query a través del pipeline completo
        result = pipeline.process_query(query, [str(doc_path)], config)
        
        # Verificar resultados del pipeline
        assert "final_report" in result
        assert "aggregate_scores" in result
        
        final_report = result["final_report"]
        
        # Verificar que la evaluación conjuntiva está integrada
        assert "satisfiability_status" in final_report
        assert "unsatisfied_requirements" in final_report
        assert "conjunctive_evaluation" in final_report
        
        # Verificar que la integración no rompió el pipeline existente
        assert "report_id" in final_report
        assert "evidence_count" in final_report
        assert "processing_stats" in result
        
        print(f"✓ Pipeline processed successfully")
        print(f"✓ Aggregate score: {result['aggregate_scores']['aggregate_score']:.3f}")
        print(f"✓ Satisfiability status: {final_report['satisfiability_status'].value}")
        print(f"✓ Evidence count: {final_report['evidence_count']}")
        print(f"✓ Unsatisfied requirements: {len(final_report['unsatisfied_requirements'])}")
        
        # Limpiar archivos de prueba
        doc_path.unlink()
        sample_dir.rmdir()
        
        print("Full pipeline integration tests passed ✓\n")
        
    except Exception as e:
        # Limpiar archivos en caso de error
        if doc_path.exists():
            doc_path.unlink()
        if sample_dir.exists():
            sample_dir.rmdir()
        raise e


def test_backward_compatibility():
    """Test de compatibilidad hacia atrás."""
    print("Testing backward compatibility...")
    
    # Simular código legacy que no espera campos conjuntivos
    compiler = ReportCompiler()
    
    aggregate_scores = {'aggregate_score': 0.75, 'confidence': 0.65}
    query_context = {"query": "Legacy test query"}
    report_config = {}  # Configuración mínima legacy
    
    final_report = compiler.compile_final_report(
        [], aggregate_scores, query_context, report_config
    )
    
    # Verificar que los campos legacy funcionan
    assert "report_id" in final_report
    assert "aggregate_scores" in final_report
    assert "executive_summary" in final_report
    
    # Los nuevos campos deben estar presentes (habilitados por defecto)
    assert "satisfiability_status" in final_report
    
    # Verificar que el formato de aggregate_scores no cambió
    assert final_report["aggregate_scores"] == aggregate_scores
    
    # Verificar acceso a campos tradicionales
    legacy_score = final_report["aggregate_scores"]["aggregate_score"]
    legacy_confidence = final_report["aggregate_scores"]["confidence"]
    
    assert legacy_score == 0.75
    assert legacy_confidence == 0.65
    
    print("✓ Legacy fields accessible and unchanged")
    print("✓ New fields added without breaking existing structure")
    print("✓ Default configuration enables conjunctive evaluation")
    print("Backward compatibility tests passed ✓\n")


def main():
    """Ejecutar todos los tests de integración."""
    print("="*60)
    print("CONJUNCTIVE MODEL INTEGRATION TESTS")
    print("="*60)
    print()
    
    try:
        # Tests individuales
        test_conjunctive_model_standalone()
        test_conjunctive_integration_in_report_compiler()
        test_conjunctive_integration_disabled()
        test_backward_compatibility()
        
        # Test completo del pipeline (más costoso)
        test_full_pipeline_integration()
        
        print("="*60)
        print("ALL INTEGRATION TESTS PASSED ✓")
        print("="*60)
        print()
        print("La integración del ConjunctiveModel ha sido exitosa:")
        print("• ✓ Funciona como paso intermedio después del scoring")
        print("• ✓ No rompe la compatibilidad hacia atrás") 
        print("• ✓ Se puede habilitar/deshabilitar modularmente")
        print("• ✓ Preserva todos los contratos de API existentes")
        print("• ✓ Añade metadata de satisfacibilidad sin alterar puntuaciones")
        print("• ✓ Integra trazabilidad completa del proceso")
        
    except Exception as e:
        print(f"❌ INTEGRATION TEST FAILED: {e}")
        raise


if __name__ == "__main__":
    main()