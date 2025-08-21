"""
Example usage of the ReportCompiler class for generating hierarchical reports.

This script demonstrates how to use the ReportCompiler to generate Macro, Meso, 
and Micro level reports with proper evidence citation and Decalogo alignment assessment.
"""

import asyncio
import uuid
from datetime import datetime
from typing import Dict, List, Any

# Import the report compiler components
from nlp_engine.report_compiler import (
    ReportCompiler, ReportData, ReportType, ReportSection,
    create_report_compiler
)
from nlp_engine.data_models import ScoreResult
from nlp_engine.models.evidence import (
    Evidence, EvidenceCluster, EvidenceResponse, EvidenceType
)
from models.normative_reference import (
    NormativeReference, DecalogoPoint, DNPValueChainElement,
    DecalogoReference, DNPReference, ReferenceType,
    AlignmentStrength
)


def create_sample_evidence() -> List[Evidence]:
    """Create sample evidence data for demonstration."""
    evidence_samples = [
        Evidence(
            id=str(uuid.uuid4()),
            content="El plan establece mecanismos claros de coordinación interinstitucional que fortalecen la capacidad de gestión del sector público.",
            source_document_id="doc_001",
            source_chunk_id="chunk_001",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.85,
            relevance_score=0.92,
            start_position=1250,
            end_position=1380,
            context="Análisis de la estructura organizacional propuesta...",
            metadata={"page": 15, "section": "coordinación"}
        ),
        Evidence(
            id=str(uuid.uuid4()),
            content="Se identifican brechas significativas en los sistemas de monitoreo y evaluación que limitan la capacidad de seguimiento efectivo.",
            source_document_id="doc_001", 
            source_chunk_id="chunk_045",
            evidence_type=EvidenceType.SUMMARY,
            confidence_score=0.78,
            relevance_score=0.83,
            start_position=5420,
            end_position=5580,
            context="Evaluación de los mecanismos de control establecidos...",
            metadata={"page": 28, "section": "monitoreo"}
        ),
        Evidence(
            id=str(uuid.uuid4()),
            content="Los indicadores propuestos demuestran alineación parcial con los estándares internacionales de gestión pública.",
            source_document_id="doc_002",
            source_chunk_id="chunk_012", 
            evidence_type=EvidenceType.INFERENCE,
            confidence_score=0.72,
            relevance_score=0.79,
            start_position=2100,
            end_position=2240,
            context="Comparación con marcos normativos internacionales...",
            metadata={"page": 12, "section": "indicadores"}
        )
    ]
    
    return evidence_samples


def create_sample_evidence_clusters(evidence_list: List[Evidence]) -> List[EvidenceCluster]:
    """Create evidence clusters from individual evidence pieces."""
    clusters = [
        EvidenceCluster(
            id=str(uuid.uuid4()),
            evidence_list=evidence_list[:2],
            cluster_score=0.88,
            topic="Gestión y Coordinación Institucional",
            summary="Evidencia relacionada con mecanismos de coordinación y brechas en monitoreo",
            metadata={
                "evidence_count": 2,
                "average_confidence": 0.815,
                "evidence_types": ["direct_quote", "summary"]
            }
        ),
        EvidenceCluster(
            id=str(uuid.uuid4()),
            evidence_list=[evidence_list[2]],
            cluster_score=0.75,
            topic="Alineación con Estándares Internacionales", 
            summary="Análisis de alineación con marcos normativos internacionales",
            metadata={
                "evidence_count": 1,
                "average_confidence": 0.72,
                "evidence_types": ["inference"]
            }
        )
    ]
    
    return clusters


def create_sample_evidence_responses(clusters: List[EvidenceCluster]) -> List[EvidenceResponse]:
    """Create evidence responses containing clustered evidence."""
    responses = [
        EvidenceResponse(
            query="¿Cuáles son los mecanismos de coordinación institucional establecidos?",
            evidence_clusters=clusters[:1],
            total_evidence_count=2,
            execution_time=1.45,
            confidence_threshold=0.5,
            metadata={"search_method": "semantic", "clusters_generated": 1}
        ),
        EvidenceResponse(
            query="¿Cómo se alinea el plan con estándares internacionales?",
            evidence_clusters=clusters[1:],
            total_evidence_count=1,
            execution_time=0.92,
            confidence_threshold=0.5,
            metadata={"search_method": "keyword", "clusters_generated": 1}
        )
    ]
    
    return responses


def create_sample_scoring_outputs() -> Dict[str, ScoreResult]:
    """Create sample scoring results for different criteria."""
    return {
        "completeness": ScoreResult(
            document_id="plan_analysis_001",
            total_score=0.78,
            criteria_scores={
                "content_coverage": 0.82,
                "stakeholder_inclusion": 0.75,
                "timeline_specificity": 0.77
            },
            evidence=[
                "Plan incluye todos los componentes requeridos",
                "Participación de stakeholders documentada",
                "Cronograma detallado presente"
            ],
            confidence=0.85
        ),
        "coherence": ScoreResult(
            document_id="plan_analysis_001", 
            total_score=0.71,
            criteria_scores={
                "logical_structure": 0.74,
                "consistency": 0.69,
                "flow": 0.70
            },
            evidence=[
                "Estructura lógica clara",
                "Algunas inconsistencias menores detectadas",
                "Flujo narrativo adecuado"
            ],
            confidence=0.79
        ),
        "normative_alignment": ScoreResult(
            document_id="plan_analysis_001",
            total_score=0.83,
            criteria_scores={
                "decalogo_compliance": 0.85,
                "dnp_standards": 0.82,
                "regulatory_adherence": 0.82
            },
            evidence=[
                "Fuerte alineación con puntos del Decálogo",
                "Cumple estándares DNP", 
                "Adherencia regulatoria verificada"
            ],
            confidence=0.88
        )
    }


def create_sample_normative_references() -> List[NormativeReference]:
    """Create sample normative references with Decalogo alignments."""
    
    # Create Decalogo references
    decalogo_ref1 = DecalogoReference(
        point=DecalogoPoint.POINT_3,
        reference_type=ReferenceType.DIRECT_CITATION,
        alignment_strength=AlignmentStrength.STRONG,
        specific_clause="Artículo 15 - Coordinación Interinstitucional",
        page_numbers=[15, 16],
        text_excerpts=[
            "mecanismos claros de coordinación interinstitucional",
            "fortalecen la capacidad de gestión del sector público"
        ],
        relevance_score=0.92,
        confidence_score=0.87,
        completeness_score=0.83,
        context_description="Marco de coordinación institucional propuesto",
        interpretation_notes=["Alineación directa con principios de coordinación"]
    )
    
    decalogo_ref2 = DecalogoReference(
        point=DecalogoPoint.POINT_7,
        reference_type=ReferenceType.PARTIAL_ALIGNMENT,
        alignment_strength=AlignmentStrength.MODERATE,
        specific_clause="Sección 4.2 - Sistemas de Monitoreo",
        page_numbers=[28, 29],
        text_excerpts=[
            "brechas significativas en los sistemas de monitoreo",
            "capacidad de seguimiento efectivo"
        ],
        relevance_score=0.68,
        confidence_score=0.75,
        completeness_score=0.62,
        context_description="Análisis de capacidades de monitoreo y evaluación",
        interpretation_notes=["Reconoce limitaciones actuales en M&E"]
    )
    
    # Create DNP references
    dnp_ref1 = DNPReference(
        element=DNPValueChainElement.COORDINATION,
        reference_type=ReferenceType.CONCEPTUAL_ALIGNMENT,
        alignment_strength=AlignmentStrength.STRONG,
        process_stage="Implementación",
        functional_area="Coordinación interinstitucional",
        stakeholders_involved=["Ministerios", "Entidades territoriales", "Sector privado"],
        implementation_requirements=[
            "Establecimiento de comités de coordinación",
            "Protocolos de intercambio de información"
        ],
        coverage_score=0.85,
        applicability_score=0.88,
        implementation_feasibility=0.76
    )
    
    # Create complete normative reference
    normative_ref = NormativeReference(
        evidence_id=uuid.uuid4(),
        decalogo_references=[decalogo_ref1, decalogo_ref2],
        dnp_references=[dnp_ref1],
        overall_alignment_score=0.81,
        normative_completeness=0.74,
        consistency_score=0.79,
        alignment_recommendations=[
            "Fortalecer mecanismos de monitoreo y evaluación",
            "Desarrollar protocolos específicos de coordinación",
            "Establecer indicadores de cumplimiento claros"
        ],
        improvement_priorities=[
            "Sistemas de seguimiento",
            "Coordinación interinstitucional", 
            "Capacidades técnicas"
        ]
    )
    
    return [normative_ref]


def create_sample_report_data() -> ReportData:
    """Create complete sample report data."""
    
    # Create all components
    evidence_list = create_sample_evidence()
    evidence_clusters = create_sample_evidence_clusters(evidence_list)
    evidence_responses = create_sample_evidence_responses(evidence_clusters)
    scoring_outputs = create_sample_scoring_outputs()
    normative_references = create_sample_normative_references()
    
    # Sample analysis results
    analysis_results = {
        "completeness_analysis": {
            "total_sections": 12,
            "completed_sections": 10,
            "completion_rate": 0.83
        },
        "stakeholder_analysis": {
            "identified_stakeholders": 15,
            "engaged_stakeholders": 12,
            "engagement_rate": 0.80
        },
        "regulatory_compliance": {
            "requirements_identified": 25,
            "requirements_addressed": 21,
            "compliance_rate": 0.84
        }
    }
    
    return ReportData(
        plan_name="Plan Estratégico de Modernización Institucional 2024-2028",
        analysis_results=analysis_results,
        evidence_responses=evidence_responses,
        scoring_outputs=scoring_outputs,
        normative_references=normative_references,
        metadata={
            "analysis_date": datetime.now().isoformat(),
            "analyst_id": "analyst_001",
            "plan_version": "v2.1",
            "total_documents": 15,
            "total_pages": 284
        }
    )


async def demonstrate_report_compilation():
    """Demonstrate the report compilation process."""
    
    print("🔧 Initializing Report Compiler...")
    compiler = create_report_compiler()
    
    print("📊 Creating sample report data...")
    report_data = create_sample_report_data()
    
    # Generate different report types
    report_types = [
        (ReportType.MACRO, "📋 MACRO Report - Strategic Overview"),
        (ReportType.MESO, "📊 MESO Report - Operational Analysis"), 
        (ReportType.MICRO, "🔍 MICRO Report - Detailed Assessment")
    ]
    
    generated_reports = []
    
    for report_type, description in report_types:
        print(f"\n{description}")
        print("=" * 60)
        
        # Compile report
        start_time = datetime.now()
        report = compiler.compile_report(report_data, report_type)
        generation_time = (datetime.now() - start_time).total_seconds()
        
        print(f"Report ID: {report.report_id}")
        print(f"Overall Score: {report.overall_score:.3f}")
        print(f"Generation Time: {generation_time:.2f}s")
        print(f"Sections Generated: {len(report.sections)}")
        print(f"Evidence Citations: {len(report.cited_evidence)}")
        print(f"Decalogo Assessments: {len(report.convergence_assessments)}")
        
        # Display sample content from key sections
        if ReportSection.EXECUTIVE_SUMMARY in report.sections:
            summary = report.sections[ReportSection.EXECUTIVE_SUMMARY]
            print(f"\n📝 Executive Summary Preview:")
            print(f"{summary[:200]}..." if len(summary) > 200 else summary)
        
        if ReportSection.DECALOGO_ALIGNMENT in report.sections:
            alignment = report.sections[ReportSection.DECALOGO_ALIGNMENT]
            print(f"\n🎯 Decalogo Alignment Preview:")
            print(f"{alignment[:200]}..." if len(alignment) > 200 else alignment)
        
        # Display convergence assessments
        print(f"\n🔄 Convergence/Divergence Assessments:")
        for i, assessment in enumerate(report.convergence_assessments[:2], 1):
            print(f"  {i}. {assessment.decalogo_point.value}: {assessment.alignment_type.upper()}")
            print(f"     Strength: {assessment.alignment_strength.value}")
            print(f"     Score: {assessment.score:.3f}")
            print(f"     Supporting Evidence: {len(assessment.evidence_supporting)} pieces")
        
        generated_reports.append(report)
        print(f"\n✅ {report_type.value.upper()} report generated successfully!")
    
    # Summary statistics
    print(f"\n🎉 REPORT GENERATION COMPLETE")
    print("=" * 60)
    print(f"Total Reports Generated: {len(generated_reports)}")
    print(f"Average Overall Score: {sum(r.overall_score for r in generated_reports) / len(generated_reports):.3f}")
    print(f"Total Evidence Citations: {sum(len(r.cited_evidence) for r in generated_reports)}")
    print(f"Total Decalogo Assessments: {sum(len(r.convergence_assessments) for r in generated_reports)}")
    
    return generated_reports


def demonstrate_narrative_generation():
    """Demonstrate the narrative generation capabilities."""
    
    print("\n📝 NARRATIVE GENERATION DEMONSTRATION")
    print("=" * 60)
    
    from nlp_engine.report_compiler import NarrativeGenerator
    
    generator = NarrativeGenerator()
    
    # Sample technical content
    technical_samples = [
        "The analysis reveals score 0.78 for completeness criterion with evidence count 15.",
        "Regulatory compliance assessment shows partial alignment with DNP standards.",
        "Stakeholder engagement metrics indicate 80% participation rate across sectors."
    ]
    
    print("🔧 Transforming technical content to engaging prose:")
    
    for i, technical_text in enumerate(technical_samples, 1):
        print(f"\n{i}. Original Technical Text:")
        print(f"   {technical_text}")
        
        engaging_text = generator.generate_engaging_text(
            technical_text,
            target_audience="non-technical",
            tone="professional"
        )
        
        print(f"   Engaging Narrative:")
        print(f"   {engaging_text}")


if __name__ == "__main__":
    print("🚀 Report Compiler Example - Hierarchical Report Generation")
    print("=" * 80)
    
    # Run the demonstration
    asyncio.run(demonstrate_report_compilation())
    
    # Demonstrate narrative generation
    demonstrate_narrative_generation()
    
    print(f"\n✨ Example completed successfully!")
    print("=" * 80)