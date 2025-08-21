#!/usr/bin/env python3
"""
Demonstration script for the evidence processing system.
"""

from evidence_processor import (
    EvidenceProcessor, EvidenceChunk, SourceMetadata, 
    EvidenceType, create_sample_evidence
)
from datetime import datetime


def run_demo():
    """Run a demonstration of the evidence processing system."""
    print("=" * 60)
    print("Evidence Processing System Demo")
    print("=" * 60)
    
    # Create sample evidence using the built-in function
    print("\n1. Creating sample evidence...")
    sample_evidence = create_sample_evidence()
    
    print(f"   ✓ Created {len(sample_evidence)} evidence objects")
    
    # Display the sample evidence
    print("\n2. Sample evidence details:")
    for i, evidence in enumerate(sample_evidence, 1):
        print(f"\n   Evidence {i}:")
        print(f"   • ID: {evidence.evidence_id}")
        print(f"   • Question: {evidence.question_id}")
        print(f"   • Dimension: {evidence.dimension}")
        print(f"   • Type: {evidence.evidence_type.value}")
        print(f"   • Text: {evidence.exact_text}")
        print(f"   • Citation: {evidence.citation.formatted_reference}")
        print(f"   • Score: {evidence.scoring.overall_score:.3f}")
        print(f"   • Confidence: {evidence.scoring.confidence_level.value}")
        print(f"   • Labels: {', '.join(evidence.scoring.classification_labels)}")
        
    # Demonstrate custom processing
    print("\n3. Custom evidence processing...")
    processor = EvidenceProcessor()
    
    # Create custom evidence chunks
    custom_chunks = [
        EvidenceChunk(
            chunk_id="demo_001",
            text="Deep learning models achieved 94% accuracy in image recognition tasks.",
            context_before="The latest benchmark results demonstrate that",
            context_after="outperforming traditional computer vision approaches by 12%."
        ),
        EvidenceChunk(
            chunk_id="demo_002",  
            text="Natural language processing systems require careful bias evaluation.",
            context_before="Research ethics guidelines emphasize that",
            context_after="to ensure fair and equitable outcomes across diverse populations."
        )
    ]
    
    # Create custom metadata
    custom_metadata = [
        SourceMetadata(
            document_id="demo_doc_001",
            title="Advances in Computer Vision: 2024 Benchmark Results",
            author="Dr. Lisa Chen",
            publication_date=datetime(2024, 1, 15),
            page_number=78,
            section_header="Performance Evaluation",
            document_type="conference_paper",
            doi="10.1145/demo.cv.2024"
        ),
        SourceMetadata(
            document_id="demo_doc_002",
            title="Ethical AI Development: Guidelines and Best Practices",
            author="Prof. Michael Rodriguez",
            publication_date=datetime(2023, 11, 30),
            page_number=156,
            section_header="Bias Detection and Mitigation",
            document_type="academic_journal"
        )
    ]
    
    # Process the custom evidence
    custom_evidence = processor.process_evidence_chunks(
        chunks=custom_chunks,
        metadata_list=custom_metadata,
        question_id="demo_question_001",
        dimension="performance",
        evidence_type=EvidenceType.EXPERT_OPINION
    )
    
    print(f"   ✓ Processed {len(custom_evidence)} custom evidence objects")
    
    # Generate evidence summary
    print("\n4. Evidence summary:")
    summary = processor.generate_evidence_summary(custom_evidence)
    
    print(f"   • Total evidence: {summary['total_evidence']}")
    print(f"   • Dimensions covered: {summary['dimensions_covered']}")
    print(f"   • Evidence types: {summary['evidence_types']}")
    print(f"   • Average score: {summary['average_overall_score']:.3f}")
    print(f"   • High confidence count: {summary['high_confidence_count']}")
    print(f"   • Unique sources: {summary['unique_sources']}")
    
    # Demonstrate aggregation
    print("\n5. Aggregating evidence by dimension...")
    aggregated = processor.aggregate_evidence_by_dimension(custom_evidence)
    
    for dimension, evidence_list in aggregated.items():
        print(f"   • {dimension}: {len(evidence_list)} evidence objects")
    
    # Show traceability
    print("\n6. Traceability demonstration:")
    if custom_evidence:
        evidence = custom_evidence[0]
        path = evidence.get_traceability_path()
        print(f"   • Document: {path['document_id']}")
        print(f"   • Chunk: {path['chunk_id']}")  
        print(f"   • Evidence: {path['evidence_id']}")
        print(f"   • Question: {path['question_id']}")
        print(f"   • Dimension: {path['dimension']}")
        
        print(f"\n   Audit trail ({len(evidence.audit_trail)} entries):")
        for entry in evidence.audit_trail:
            print(f"   • {entry['timestamp'][:19]}: {entry['action']}")
    
    # Demonstrate citation formats
    print("\n7. Citation format examples:")
    if custom_evidence:
        citation = custom_evidence[0].citation
        print(f"   • Formatted: {citation.formatted_reference}")
        print(f"   • Short: {citation.short_reference}")
        print(f"   • Inline: {citation.inline_citation}")
        print(f"   • APA: {citation.to_apa_format()}")
        print(f"   • MLA: {citation.to_mla_format()}")
    
    print("\n" + "=" * 60)
    print("Demo completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    run_demo()