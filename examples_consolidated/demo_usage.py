#!/usr/bin/env python3
"""
Demonstration of the causal relationship detection module.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from farfan.core.causal_detection import CausalAnalysisPipeline
from causal_detection.pipeline_integration import TextChunk


def main():
    # Sample text with causal relationships
    sample_text = """
    The comprehensive teacher training program significantly improved teaching quality in rural schools.
    Better teaching methods led to increased student engagement and participation in classroom activities.
    As a result of higher student engagement, literacy rates improved by 25% over the academic year.
    However, insufficient funding prevented some schools from fully implementing the program.
    """
    
    # Initialize pipeline with theory of change
    pipeline = CausalAnalysisPipeline(
        theory_of_change_path="examples/theory_of_change_example.json"
    )
    
    # Create text chunk
    chunk = TextChunk(
        id="demo_chunk_1",
        text=sample_text,
        metadata={"source": "evaluation_report", "section": "results"}
    )
    
    # Process text chunk
    print("Processing text for causal relationships...")
    result = pipeline.process_text_chunk(chunk)
    
    # Display results
    print(f"\n=== Causal Analysis Results ===")
    print(f"Chunk ID: {result.chunk_id}")
    print(f"Entities found: {result.processing_metadata['entities_count']}")
    print(f"Relationships found: {result.processing_metadata['relationships_count']}")
    print(f"Overall confidence: {result.confidence_scores['overall']:.2f}")
    
    # Show causal graph
    print(f"\n=== Causal Graph ===")
    graph_data = result.causal_graph
    print(f"Nodes: {len(graph_data['nodes'])}")
    for node in graph_data['nodes']:
        print(f"  - {node['text']} ({node['entity_type']}, conf: {node['confidence']:.2f})")
    
    print(f"\nEdges: {len(graph_data['edges'])}")
    for edge in graph_data['edges']:
        source_node = next(n for n in graph_data['nodes'] if n['id'] == edge['source'])
        target_node = next(n for n in graph_data['nodes'] if n['id'] == edge['target'])
        print(f"  - {source_node['text']} -> {target_node['text']} ({edge['relation_type']}, conf: {edge['confidence']:.2f})")
    
    # Show validation results
    print(f"\n=== Theory of Change Validation ===")
    print(f"Validation findings: {len(result.validation_findings)}")
    for finding in result.validation_findings:
        print(f"  - {finding['result']}: {finding['explanation']} (conf: {finding['confidence']:.2f})")
    
    # Process multiple chunks and get insights
    chunk2 = TextChunk(
        id="demo_chunk_2", 
        text="The teacher training program enabled better classroom management, which reduced student dropout rates.",
        metadata={"source": "evaluation_report", "section": "impact"}
    )
    
    results = pipeline.process_batch([chunk, chunk2])
    insights = pipeline.get_causal_insights(results)
    
    print(f"\n=== Causal Insights ===")
    print(f"Most influential entities: {insights['key_insights']['most_influential_entities']}")
    print(f"Root causes: {insights['key_insights']['root_causes']}")
    print(f"Terminal effects: {insights['key_insights']['terminal_effects']}")
    print(f"Graph statistics: {insights['graph_statistics']}")
    
    # Score evidence relevance
    query = "teacher training effectiveness"
    scores = pipeline.score_evidence_relevance(query, results)
    print(f"\n=== Evidence Relevance for '{query}' ===")
    for chunk_id, score in scores:
        print(f"  - {chunk_id}: {score:.3f}")


if __name__ == "__main__":
    main()