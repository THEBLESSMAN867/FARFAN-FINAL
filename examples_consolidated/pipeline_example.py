#!/usr/bin/env python3
"""
Example demonstrating the complete tracing system integration with the processing pipeline.
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, List

# Import the processing modules
from farfan.adapters.processing import (
    DocumentProcessor,
    ChunkExtractor, 
    EmbeddingGenerator,
    EvidenceRetriever,
    Scorer,
    ReportCompiler
)

# Import tracing system
from farfan.microservices.tracing import TraceManager, TraceEventType


class TracedPipeline:
    """Complete pipeline with integrated tracing system."""
    
    def __init__(self):
        self.trace_manager = TraceManager()
        
        # Initialize processing components
        self.document_processor = DocumentProcessor()
        self.chunk_extractor = ChunkExtractor(default_chunk_size=512, overlap=50)
        self.embedding_generator = EmbeddingGenerator(model_name="example_model", embedding_dim=768)
        self.evidence_retriever = EvidenceRetriever(top_k=10, similarity_threshold=0.7)
        self.scorer = Scorer()
        self.report_compiler = ReportCompiler()
    
    def process_query(self, query: str, document_paths: List[str], 
                     config: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process a query through the complete pipeline with full tracing."""
        
        config = config or {}
        
        # Start the main pipeline trace
        with self.trace_manager.trace_context(
            TraceEventType.DOCUMENT_INGESTION,  # Root level process
            metadata={
                "pipeline_type": "full_query_processing",
                "query": query[:100],
                "document_count": len(document_paths),
                "config": config
            }
        ) as pipeline_trace_id:
            
            print(f"Starting pipeline processing with trace ID: {pipeline_trace_id}")
            
            # Step 1: Document Ingestion
            all_documents = []
            for doc_path in document_paths:
                try:
                    # Process document sections if specified
                    if config.get("sections"):
                        documents = self.document_processor.ingest_document_sections(
                            doc_path, config["sections"]
                        )
                        all_documents.extend(documents)
                    else:
                        # Process entire document
                        document = self.document_processor.ingest_document(doc_path)
                        all_documents.append(document)
                except Exception as e:
                    print(f"Error processing document {doc_path}: {e}")
                    continue
            
            print(f"Ingested {len(all_documents)} document sections")
            
            # Step 2: Chunk Extraction
            all_chunks = []
            for document in all_documents:
                if config.get("use_semantic_chunks", False):
                    chunks = self.chunk_extractor.extract_semantic_chunks(document)
                else:
                    chunks = self.chunk_extractor.extract_chunks(
                        document, chunk_size=config.get("chunk_size")
                    )
                all_chunks.extend(chunks)
            
            print(f"Extracted {len(all_chunks)} chunks")
            
            # Step 3: Generate Embeddings
            if config.get("use_batch_embedding", True):
                chunk_embeddings = self.embedding_generator.batch_generate_embeddings(
                    all_chunks, 
                    batch_size=config.get("batch_size", 32),
                    model_name=config.get("embedding_model")
                )
            else:
                chunk_embeddings = self.embedding_generator.generate_embeddings(
                    all_chunks, model_name=config.get("embedding_model")
                )
            
            print(f"Generated {len(chunk_embeddings)} embeddings")
            
            # Step 4: Generate Query Embedding
            query_embedding = self.embedding_generator.generate_query_embedding(
                query, model_name=config.get("embedding_model")
            )
            
            # Step 5: Evidence Retrieval
            if config.get("use_multi_query", False):
                # For demo, create multiple query variants (in practice, use query expansion)
                query_variants = [
                    self.embedding_generator.generate_query_embedding(
                        f"{query} details", model_name=config.get("embedding_model")
                    ),
                    self.embedding_generator.generate_query_embedding(
                        f"{query} summary", model_name=config.get("embedding_model")
                    )
                ]
                evidence = self.evidence_retriever.retrieve_multi_query_evidence(
                    [query_embedding] + query_variants,
                    chunk_embeddings,
                    fusion_method=config.get("fusion_method", "rrf")
                )
            else:
                evidence = self.evidence_retriever.retrieve_evidence(
                    query_embedding, 
                    chunk_embeddings,
                    top_k=config.get("top_k")
                )
            
            print(f"Retrieved {len(evidence)} evidence pieces")
            
            # Step 6: Apply Evidence Filters (if configured)
            if config.get("filter_evidence", False):
                evidence = self.evidence_retriever.filter_evidence_by_criteria(
                    evidence,
                    min_similarity=config.get("min_similarity"),
                    required_sections=config.get("required_sections")
                )
                print(f"Filtered to {len(evidence)} evidence pieces")
            
            # Step 7: Scoring
            scored_evidence = self.scorer.calculate_relevance_scores(
                evidence,
                {"query": query, "type": config.get("query_type", "standard")},
                scoring_method=config.get("scoring_method", "weighted")
            )
            
            print(f"Scored {len(scored_evidence)} evidence pieces")
            
            # Step 8: Calculate Aggregate Scores
            aggregate_scores = self.scorer.calculate_aggregate_scores(
                scored_evidence, 
                aggregation_method=config.get("aggregation_method", "top_k_mean")
            )
            
            # Step 9: Section Analysis (if requested)
            section_scores = None
            if config.get("analyze_sections", False):
                section_scores = self.scorer.calculate_section_scores(scored_evidence)
            
            # Step 10: Report Compilation
            report_config = {
                "type": config.get("report_type", "standard"),
                "include_lineage": config.get("include_lineage", True),
                "include_full_text": config.get("include_full_text", False),
                "include_statistics": config.get("include_statistics", True),
                "similarity_threshold": self.evidence_retriever.similarity_threshold,
                "top_k": self.evidence_retriever.top_k,
                "scoring_method": config.get("scoring_method", "weighted"),
                "aggregation_method": config.get("aggregation_method", "top_k_mean"),
                "embedding_model": config.get("embedding_model", "example_model"),
                "enable_conjunctive_evaluation": config.get("enable_conjunctive_evaluation", True),
                "evaluation_rubric": config.get("evaluation_rubric")
            }
            
            final_report = self.report_compiler.compile_final_report(
                scored_evidence,
                aggregate_scores,
                {"query": query, "type": config.get("query_type", "standard")},
                report_config
            )
            
            print(f"Compiled final report with ID: {final_report['report_id']}")
            
            # Generate section report if requested
            section_report = None
            if section_scores:
                section_report = self.report_compiler.compile_section_report(
                    section_scores,
                    {"query": query, "type": config.get("query_type", "standard")}
                )
            
            # Generate lineage report if requested
            lineage_report = None
            if config.get("generate_lineage_report", False):
                lineage_report = self.report_compiler.compile_lineage_report(
                    pipeline_trace_id,
                    include_full_tree=True
                )
            
            # Return complete results with tracing information
            return {
                "pipeline_trace_id": pipeline_trace_id,
                "query": query,
                "processing_stats": {
                    "documents_processed": len(all_documents),
                    "chunks_extracted": len(all_chunks),
                    "embeddings_generated": len(chunk_embeddings),
                    "evidence_retrieved": len(evidence),
                    "evidence_scored": len(scored_evidence)
                },
                "final_report": final_report,
                "section_report": section_report,
                "lineage_report": lineage_report,
                "aggregate_scores": aggregate_scores
            }
    
    def demonstrate_lineage_tracing(self, result: Dict[str, Any]):
        """Demonstrate lineage tracing capabilities."""
        
        print("\n" + "="*60)
        print("LINEAGE TRACING DEMONSTRATION")
        print("="*60)
        
        pipeline_trace_id = result["pipeline_trace_id"]
        final_report = result["final_report"]
        
        # Show complete trace tree
        print(f"\n1. Complete Trace Tree for Pipeline {pipeline_trace_id}:")
        trace_tree = self.trace_manager.get_trace_tree(pipeline_trace_id)
        self._print_trace_tree(trace_tree, indent=0)
        
        # Show source lineage for final report
        print(f"\n2. Source Lineage for Final Report:")
        report_trace_id = final_report["trace_id"]
        source_lineage = self.trace_manager.get_source_lineage(report_trace_id)
        
        for i, step in enumerate(source_lineage):
            print(f"   Step {i+1}: {step['event_type']} -> {step['trace_id'][:8]}...")
            if step.get("source_document"):
                print(f"            Source: {step['source_document']}")
            if step.get("metadata"):
                key_metadata = {k: v for k, v in step['metadata'].items() if k in ['chunk_id', 'evidence_id', 'score_id']}
                if key_metadata:
                    print(f"            Metadata: {key_metadata}")
        
        # Show specific evidence lineage
        print(f"\n3. Evidence Lineage Examples:")
        evidence_details = final_report.get("detailed_findings", {}).get("evidence_details", [])
        
        for i, evidence in enumerate(evidence_details[:3]):  # Show first 3 pieces of evidence
            print(f"\n   Evidence {i+1} (ID: {evidence['evidence_id'][:8]}...):")
            print(f"   - Score: {evidence['relevance_score']:.3f}")
            print(f"   - Source: {evidence['source_document']}")
            print(f"   - Section: {evidence['source_section']}")
            print(f"   - Text Preview: {evidence['text_preview'][:100]}...")
            
            # Show lineage back to source
            if 'evidence_id' in evidence:
                print(f"   - Lineage: Can trace back through processing pipeline")
        
        # Show processing statistics with lineage info
        print(f"\n4. Processing Statistics with Lineage:")
        lineage_info = final_report.get("lineage_trace", {})
        if lineage_info:
            print(f"   - Total processing steps: {lineage_info.get('total_traces', 'N/A')}")
            print(f"   - Processing stages: {', '.join(lineage_info.get('processing_stages', []))}")
            print(f"   - Lineage chain length: {lineage_info.get('lineage_chain_length', 'N/A')}")
        
        # Export trace data
        print(f"\n5. Exporting Trace Data:")
        trace_export = self.trace_manager.export_traces(format="json")
        export_path = f"trace_export_{pipeline_trace_id[:8]}.json"
        
        with open(export_path, 'w') as f:
            f.write(trace_export)
        
        print(f"   - Exported complete trace data to: {export_path}")
        print(f"   - Export size: {len(trace_export)} characters")
    
    def _print_trace_tree(self, tree: Dict[str, Any], indent: int = 0):
        """Recursively print trace tree structure."""
        if not tree or "event" not in tree:
            return
        
        event = tree["event"]
        prefix = "  " * indent + ("├─ " if indent > 0 else "")
        
        print(f"{prefix}{event['event_type']} ({event['trace_id'][:8]}...)")
        print(f"{prefix}   Status: {event['status']}, Duration: {event.get('duration_ms', 'N/A')}ms")
        
        if event.get('metadata'):
            key_items = list(event['metadata'].items())[:2]  # Show first 2 metadata items
            for key, value in key_items:
                print(f"{prefix}   {key}: {str(value)[:50]}{'...' if len(str(value)) > 50 else ''}")
        
        # Print children
        for child in tree.get("children", []):
            self._print_trace_tree(child, indent + 1)


def create_sample_documents():
    """Create sample documents for demonstration."""
    
    # Create sample directory
    sample_dir = Path("sample_documents")
    sample_dir.mkdir(exist_ok=True)
    
    # Sample document 1: Technical Plan
    doc1_content = """
    Executive Summary
    This document outlines the technical implementation plan for the new system architecture.
    The proposed solution addresses scalability and performance requirements.
    
    Introduction
    The current system faces several challenges including limited throughput and scalability bottlenecks.
    This plan proposes a microservices architecture to address these issues.
    
    Methodology
    We will implement a phased approach with the following stages:
    1. Infrastructure setup
    2. Service decomposition
    3. Data migration
    4. Testing and validation
    
    Results
    Expected improvements include 3x throughput increase and 50% reduction in response time.
    The new architecture will support horizontal scaling.
    
    Conclusions
    The proposed architecture provides significant benefits and addresses current limitations.
    Implementation timeline is estimated at 6 months.
    
    Recommendations
    Immediate next steps include team training and infrastructure provisioning.
    Regular monitoring and performance evaluation will be essential.
    """
    
    with open(sample_dir / "technical_plan.txt", "w") as f:
        f.write(doc1_content)
    
    # Sample document 2: Requirements Document
    doc2_content = """
    Executive Summary
    This requirements document specifies the functional and non-functional requirements
    for the system upgrade project.
    
    Introduction
    The system must support increased user load and provide improved user experience.
    Security and compliance requirements are also critical considerations.
    
    Results
    Performance requirements include:
    - Response time under 200ms for 95% of requests
    - Support for 10,000 concurrent users
    - 99.9% uptime availability
    
    Security requirements:
    - End-to-end encryption
    - Multi-factor authentication
    - Audit logging
    
    Conclusions
    Meeting these requirements will ensure system success and user satisfaction.
    Regular testing and validation will be necessary throughout development.
    """
    
    with open(sample_dir / "requirements.txt", "w") as f:
        f.write(doc2_content)
    
    return [
        str(sample_dir / "technical_plan.txt"),
        str(sample_dir / "requirements.txt")
    ]


def main():
    """Main demonstration function."""
    
    print("="*80)
    print("COMPREHENSIVE TRACING SYSTEM DEMONSTRATION")
    print("="*80)
    
    # Create sample documents
    print("\n1. Creating sample documents...")
    document_paths = create_sample_documents()
    print(f"   Created documents: {document_paths}")
    
    # Initialize pipeline
    print("\n2. Initializing traced pipeline...")
    pipeline = TracedPipeline()
    
    # Define query and configuration
    query = "What are the performance requirements and expected improvements?"
    
    config = {
        "sections": ["Executive Summary", "Results", "Conclusions"],
        "chunk_size": 256,
        "use_semantic_chunks": True,
        "use_batch_embedding": True,
        "batch_size": 16,
        "embedding_model": "demo_model",
        "top_k": 8,
        "min_similarity": 0.6,
        "scoring_method": "weighted",
        "aggregation_method": "top_k_mean",
        "analyze_sections": True,
        "include_lineage": True,
        "include_statistics": True,
        "generate_lineage_report": True,
        "report_type": "comprehensive",
        "enable_conjunctive_evaluation": True,
        "evaluation_rubric": {
            "thresholds": {
                "satisfied": 0.8,
                "partial": 0.6,
                "min_aggregate": 0.7,
                "required_dimensions": ["global"]
            }
        }
    }
    
    print(f"   Query: {query}")
    print(f"   Configuration: {json.dumps({k: v for k, v in config.items() if k not in ['sections']}, indent=2)}")
    
    # Process query through pipeline
    print("\n3. Processing query through traced pipeline...")
    try:
        result = pipeline.process_query(query, document_paths, config)
        
        # Display results summary
        print("\n4. Results Summary:")
        print(f"   Pipeline Trace ID: {result['pipeline_trace_id']}")
        print(f"   Final Report ID: {result['final_report']['report_id']}")
        print(f"   Overall Score: {result['aggregate_scores']['aggregate_score']:.3f}")
        print(f"   Confidence: {result['aggregate_scores']['confidence']:.3f}")
        
        # Mostrar información conjuntiva si está disponible
        if 'satisfiability_status' in result['final_report']:
            print(f"   Satisfiability Status: {result['final_report']['satisfiability_status'].value}")
            unsatisfied_count = len(result['final_report'].get('unsatisfied_requirements', []))
            print(f"   Unsatisfied Requirements: {unsatisfied_count}")
        print(f"   Evidence Count: {result['final_report']['evidence_count']}")
        
        stats = result['processing_stats']
        print(f"   Processing Stats:")
        for key, value in stats.items():
            print(f"     - {key.replace('_', ' ').title()}: {value}")
        
        # Demonstrate lineage tracing
        print("\n5. Demonstrating lineage tracing capabilities...")
        pipeline.demonstrate_lineage_tracing(result)
        
        # Save final report
        report_path = f"final_report_{result['final_report']['report_id'][:8]}.json"
        with open(report_path, 'w') as f:
            # Make report JSON serializable
            serializable_report = json.loads(json.dumps(result['final_report'], default=str))
            json.dump(serializable_report, f, indent=2)
        
        print(f"\n6. Results saved to: {report_path}")
        
        # Demonstrate trace querying
        print(f"\n7. Trace Querying Examples:")
        
        # Get specific lineage information
        final_report_lineage = pipeline.trace_manager.get_lineage(result['final_report']['trace_id'])
        if final_report_lineage:
            print(f"   - Final report traces back to: {final_report_lineage.source_document}")
            print(f"   - Document section: {final_report_lineage.document_section}")
            print(f"   - Processing chain: {len(final_report_lineage.chunk_ids)} chunks -> "
                  f"{len(final_report_lineage.embedding_ids)} embeddings -> "
                  f"{len(final_report_lineage.evidence_ids)} evidence -> "
                  f"{len(final_report_lineage.score_ids)} scores")
        
        print(f"\n{'='*80}")
        print("DEMONSTRATION COMPLETED SUCCESSFULLY")
        print("="*80)
        print(f"Key artifacts generated:")
        print(f"  - Final report: {report_path}")
        print(f"  - Trace export: trace_export_{result['pipeline_trace_id'][:8]}.json")
        print(f"  - Sample documents: sample_documents/")
        print(f"\nThe tracing system successfully captured complete data lineage")
        print(f"from original documents through all processing stages to final scores.")
        
    except Exception as e:
        print(f"Error during pipeline processing: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())