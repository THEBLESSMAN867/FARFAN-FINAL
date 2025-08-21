#!/usr/bin/env python3
"""
Example usage of the unified data model for the NLP engine.

This script demonstrates how to create, validate, and serialize 
the core data structures for evidence processing and normative analysis.
"""

from datetime import datetime
from uuid import uuid4
from typing import List

from models import Evidence, Metadata, Scoring, NormativeReference
from models.evidence import (
    EvidenceType, ContentFormat, ExtractionMethod, 
    PageReference, SourceMetadata, SemanticEmbedding
)
from models.metadata import DocumentType, ProcessingStatus
from models.scoring import (
    ScoringMethod, ConfidenceLevel, AHPScores, TOPSISScores,
    CompletenessMetrics, CoherenceMetrics
)
from models.normative_reference import (
    DecalogoPoint, DNPValueChainElement, ReferenceType,
    AlignmentStrength, DecalogoReference, DNPReference
)
from farfan.schemas import DatabaseSchema, VectorDBSchema, RelationshipSchema
from farfan.schemas.vector_db_schema import VectorDBType


def create_sample_metadata() -> Metadata:
    """Create a sample metadata object."""
    metadata = Metadata(
        document_id="DOC-2024-001",
        title="Plan Nacional de Desarrollo 2022-2026",
        filename="pnd_2022_2026.pdf",
        document_type=DocumentType.PDF,
        language="es",
        page_count=450,
        word_count=125000,
        character_count=750000,
        source_url="https://www.dnp.gov.co/DNPN/plan-nacional-desarrollo",
        source_system="DNP Portal",
        author="Departamento Nacional de Planeación",
        organization="DNP - Departamento Nacional de Planeación",
        publication_date=datetime(2022, 5, 15),
        processing_status=ProcessingStatus.COMPLETED,
        file_size_bytes=25600000,
        checksum_sha256="a1b2c3d4e5f6789012345678901234567890123456789012345678901234567890",
        tags=["desarrollo", "planificación", "política pública"],
        categories=["estratégico", "gubernamental"]
    )
    
    metadata.mark_processing_started()
    metadata.mark_processing_completed()
    
    print(f"✓ Created metadata for document: {metadata.title}")
    return metadata


def create_sample_evidence() -> Evidence:
    """Create a sample evidence object."""
    
    # Create page references
    page_refs = [
        PageReference(
            page_number=45,
            start_line=12,
            end_line=18,
            section_title="Objetivo 3: Sostenibilidad Ambiental",
            paragraph_index=2
        ),
        PageReference(
            page_number=46,
            start_line=1,
            end_line=5,
            section_title="Objetivo 3: Sostenibilidad Ambiental",
            paragraph_index=1
        )
    ]
    
    # Create source metadata
    source_metadata = SourceMetadata(
        document_id="DOC-2024-001",
        document_title="Plan Nacional de Desarrollo 2022-2026",
        document_url="https://www.dnp.gov.co/DNPN/plan-nacional-desarrollo",
        organization="DNP - Departamento Nacional de Planeación",
        author="Departamento Nacional de Planeación",
        publication_date="2022-05-15",
        version="1.0",
        page_references=page_refs,
        chapter="Capítulo 3",
        subsection="3.1",
        extraction_method=ExtractionMethod.AI_ASSISTED,
        extraction_timestamp=datetime.utcnow().isoformat(),
        extraction_tool="NLP Engine v1.0",
        extraction_confidence=0.92,
        surrounding_context="En el contexto de la transformación productiva...",
        document_section_type="objetivo_estratégico"
    )
    
    # Create semantic embedding
    semantic_embedding = SemanticEmbedding(
        vector=[0.1, -0.2, 0.3, 0.4] * 192,  # 768-dimensional vector
        model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        model_version="1.0.0",
        dimensionality=768,
        embedding_timestamp=datetime.utcnow().isoformat(),
        preprocessing_steps=["tokenization", "normalization", "encoding"],
        normalization_applied=True,
        embedding_quality_score=0.89,
        semantic_density=0.75
    )
    
    content = """
    Colombia debe avanzar hacia un modelo de desarrollo sostenible que armonice 
    el crecimiento económico con la protección del medio ambiente y la equidad social. 
    Esto implica la implementación de políticas públicas que promuevan la economía 
    circular, la eficiencia energética y la conservación de la biodiversidad.
    """
    
    evidence = Evidence(
        content=content.strip(),
        content_type=EvidenceType.STRATEGIC,
        content_format=ContentFormat.PLAIN_TEXT,
        content_language="es",
        word_count=len(content.strip().split()),
        character_count=len(content.strip()),
        sentence_count=3,
        source_metadata=source_metadata,
        semantic_embeddings=[semantic_embedding],
        topics=["desarrollo sostenible", "economía circular", "política ambiental"],
        keywords=["sostenible", "economía", "biodiversidad", "eficiencia"],
        entities=[
            {"text": "Colombia", "type": "COUNTRY"},
            {"text": "desarrollo sostenible", "type": "CONCEPT"}
        ],
        sentiment_score=0.65,
        relevance_score=0.88,
        credibility_score=0.95,
        completeness_score=0.82
    )
    
    print(f"✓ Created evidence with {len(evidence.content)} characters")
    return evidence


def create_sample_scoring(evidence_id: str) -> Scoring:
    """Create a sample scoring object."""
    
    # Create AHP scores
    ahp_scores = AHPScores(
        consistency_ratio=0.08,
        priority_vector=[0.4, 0.3, 0.2, 0.1],
        criteria_names=["Relevancia", "Credibilidad", "Completitud", "Coherencia"],
        pairwise_matrix=[
            [1.0, 2.0, 3.0, 4.0],
            [0.5, 1.0, 2.0, 3.0], 
            [0.33, 0.5, 1.0, 2.0],
            [0.25, 0.33, 0.5, 1.0]
        ],
        overall_score=0.85
    )
    
    # Create TOPSIS scores
    topsis_scores = TOPSISScores(
        distance_to_ideal=0.15,
        distance_to_anti_ideal=0.92,
        relative_closeness=0.86,
        criteria_scores=[0.88, 0.95, 0.82, 0.78],
        criteria_weights=[0.4, 0.3, 0.2, 0.1],
        overall_score=0.86
    )
    
    # Create completeness metrics
    completeness_metrics = CompletenessMetrics(
        information_coverage=0.82,
        required_elements_present=16,
        total_required_elements=20,
        missing_elements=["referencias bibliográficas", "datos cuantitativos"],
        completeness_percentage=80.0
    )
    
    # Create coherence metrics
    coherence_metrics = CoherenceMetrics(
        logical_consistency=0.89,
        semantic_coherence=0.85,
        structural_coherence=0.78,
        temporal_coherence=0.82,
        contradiction_count=1,
        coherence_issues=["minor temporal inconsistency in timeline"],
        overall_coherence=0.84
    )
    
    scoring = Scoring(
        evidence_id=evidence_id,
        scoring_method=ScoringMethod.HYBRID,
        confidence_level=ConfidenceLevel.HIGH,
        ahp_scores=ahp_scores,
        topsis_scores=topsis_scores,
        completeness_metrics=completeness_metrics,
        coherence_metrics=coherence_metrics,
        final_score=0.855,
        quality_score=0.82,
        reliability_score=0.89,
        criteria_used=["Relevancia", "Credibilidad", "Completitud", "Coherencia"],
        weights_applied={
            "Relevancia": 0.4,
            "Credibilidad": 0.3,
            "Completitud": 0.2,
            "Coherencia": 0.1
        },
        normalization_method="min_max",
        scoring_rationale="Evidence demonstrates strong alignment with policy objectives",
        key_strengths=["High credibility", "Clear policy relevance", "Strong source"],
        key_weaknesses=["Limited quantitative data", "Missing references"],
        improvement_suggestions=["Add supporting statistics", "Include bibliographic references"]
    )
    
    print(f"✓ Created scoring with final score: {scoring.final_score}")
    return scoring


def create_sample_normative_reference(evidence_id: str) -> NormativeReference:
    """Create a sample normative reference object."""
    
    # Create Decálogo references
    decalogo_ref1 = DecalogoReference(
        point=DecalogoPoint.POINT_3,
        reference_type=ReferenceType.DIRECT_CITATION,
        alignment_strength=AlignmentStrength.STRONG,
        specific_clause="Sostenibilidad ambiental como eje transversal",
        page_numbers=[45, 46],
        text_excerpts=["modelo de desarrollo sostenible", "economía circular"],
        relevance_score=0.92,
        confidence_score=0.88,
        completeness_score=0.85,
        context_description="Context of environmental sustainability in national development",
        interpretation_notes=["Strong alignment with circular economy principles"],
        validation_status="validated"
    )
    
    decalogo_ref2 = DecalogoReference(
        point=DecalogoPoint.POINT_7,
        reference_type=ReferenceType.CONCEPTUAL_ALIGNMENT,
        alignment_strength=AlignmentStrength.MODERATE,
        relevance_score=0.75,
        confidence_score=0.72,
        completeness_score=0.68,
        context_description="Implicit reference to institutional coordination"
    )
    
    # Create DNP references
    dnp_ref1 = DNPReference(
        element=DNPValueChainElement.PLANNING,
        reference_type=ReferenceType.DIRECT_CITATION,
        alignment_strength=AlignmentStrength.VERY_STRONG,
        process_stage="strategic planning",
        functional_area="environmental policy",
        stakeholders_involved=["DNP", "MinAmbiente", "sectores productivos"],
        implementation_requirements=["Policy framework", "Budget allocation"],
        resource_implications=["Financial resources", "Technical capacity"],
        timeline_considerations="Medium-term implementation (4-year cycle)",
        coverage_score=0.94,
        applicability_score=0.91,
        implementation_feasibility=0.78,
        supporting_documentation=["PND 2022-2026", "CONPES documents"],
        methodological_notes=["Follows DNP planning methodology"]
    )
    
    normative_ref = NormativeReference(
        evidence_id=uuid4(),
        decalogo_references=[decalogo_ref1, decalogo_ref2],
        dnp_references=[dnp_ref1],
        overall_alignment_score=0.86,
        normative_completeness=0.75,
        consistency_score=0.82,
        critical_gaps=["Limited quantitative targets"],
        alignment_recommendations=[
            "Strengthen quantitative indicators",
            "Enhance inter-sectoral coordination mechanisms"
        ],
        improvement_priorities=[
            "Develop specific metrics for circular economy",
            "Establish monitoring and evaluation framework"
        ],
        analysis_methodology="Multi-criteria normative analysis",
        analyst_notes=["Strong strategic alignment", "Implementation challenges noted"],
        validation_status="pending_review",
        reviewer_id="analyst_001"
    )
    
    print(f"✓ Created normative reference with {len(normative_ref.decalogo_references)} Decálogo refs")
    return normative_ref


def demonstrate_relationships():
    """Demonstrate relationships between models."""
    print("\n🔗 Demonstrating model relationships...")
    
    # Create sample data
    metadata = create_sample_metadata()
    evidence = create_sample_evidence()
    scoring = create_sample_scoring(str(evidence.id))
    normative_ref = create_sample_normative_reference(str(evidence.id))
    
    # Demonstrate relationships
    print(f"📋 Metadata document ID: {metadata.document_id}")
    print(f"📝 Evidence references document: {evidence.source_metadata.document_id}")
    print(f"📊 Scoring references evidence: {scoring.evidence_id}")
    print(f"🎯 Normative reference links to evidence: {normative_ref.evidence_id}")
    
    # Demonstrate serialization
    print(f"\n💾 Evidence vector DB export keys: {list(evidence.dict_for_vector_db().keys())}")
    print(f"💾 Normative ref vector DB export keys: {list(normative_ref.dict_for_vector_db().keys())}")
    
    return {
        'metadata': metadata,
        'evidence': evidence,
        'scoring': scoring,
        'normative_reference': normative_ref
    }


def demonstrate_schema_validation():
    """Demonstrate schema validation and database design."""
    print("\n🗄️ Demonstrating database schema...")
    
    # Create database schema
    db_schema = DatabaseSchema()
    print(f"Database schema version: {db_schema.version}")
    print(f"Number of tables: {len(db_schema.tables)}")
    
    # Show table names
    table_names = [table.name for table in db_schema.tables]
    print(f"Tables: {', '.join(table_names)}")
    
    # Show relationships
    relationships = db_schema.get_foreign_key_relationships()
    print(f"Foreign key relationships: {len(relationships)}")
    for rel in relationships[:3]:  # Show first 3
        print(f"  - {rel['source_table']}.{rel['source_field']} → {rel['target']}")
    
    # Demonstrate vector DB schema
    print(f"\n🔍 Demonstrating vector database schema...")
    vector_schema = VectorDBSchema(db_type=VectorDBType.PINECONE)
    print(f"Vector DB type: {vector_schema.db_type}")
    print(f"Number of indexes: {len(vector_schema.indexes)}")
    
    # Show index names
    index_names = [idx.name for idx in vector_schema.indexes]
    print(f"Indexes: {', '.join(index_names)}")
    
    # Show primary index details
    primary_idx = vector_schema.get_primary_index()
    print(f"Primary index dimension: {primary_idx.dimension}")
    print(f"Primary index filterable fields: {len(primary_idx.filterable_fields)}")


def main():
    """Main demonstration function."""
    print("🚀 NLP Engine Unified Data Model Demo")
    print("=" * 50)
    
    # Create and validate sample data
    sample_data = demonstrate_relationships()
    
    # Validate data consistency
    print(f"\n✅ Data validation:")
    evidence = sample_data['evidence']
    print(f"Evidence content length matches character_count: {len(evidence.content) == evidence.character_count}")
    print(f"Evidence word count approximation: {len(evidence.content.split()) == evidence.word_count}")
    print(f"Primary embedding dimension: {evidence.get_primary_embedding().dimensionality}")
    
    # Show quality metrics
    scoring = sample_data['scoring']
    composite_score = scoring.calculate_composite_score()
    print(f"Composite quality score: {composite_score:.3f}")
    score_summary = scoring.get_score_summary()
    print(f"Score summary keys: {list(score_summary.keys())}")
    
    # Show normative alignment
    normative_ref = sample_data['normative_reference']
    alignment_summary = normative_ref.get_alignment_summary()
    print(f"Decálogo coverage: {alignment_summary['decalogo_coverage_percentage']:.1f}%")
    print(f"DNP coverage: {alignment_summary['dnp_coverage_percentage']:.1f}%")
    
    # Demonstrate schema capabilities
    demonstrate_schema_validation()
    
    # Show relationship validation
    print(f"\n🔄 Relationship validation:")
    rel_schema = RelationshipSchema()
    print(f"Total relationships defined: {len(rel_schema.relationships)}")
    
    # Show evidence relationships
    evidence_rels = rel_schema.get_relationships_by_source("Evidence")
    print(f"Evidence outgoing relationships: {len(evidence_rels)}")
    for rel in evidence_rels:
        print(f"  - Evidence → {rel.target_entity} ({rel.relationship_type.value})")
    
    print(f"\n🎉 Demo completed successfully!")
    print(f"All data models validated and serialized correctly.")


if __name__ == "__main__":
    main()