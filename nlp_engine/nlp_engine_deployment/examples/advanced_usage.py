#!/usr/bin/env python3
"""
Advanced usage examples for the distributed document processing system.
Shows custom processors, error handling, and integration patterns.
"""

import os
import sys
import time
import json
from pathlib import Path
from typing import Dict, Any, List
import asyncio
import tempfile
import shutil

# Add project path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nlp_engine.pipeline import NLPPipeline
from nlp_engine.models.document import Document, DocumentChunk
from nlp_engine.models.evidence import Evidence, EvidenceType
from processing.document_processor import DocumentProcessor
from semantic_reranking.similarity_scorer import SimilarityScorer
from semantic_reranking.context_expander import ContextExpander


async def demonstrate_pipeline_integration():
    """Demonstrate advanced pipeline integration."""
    print("=== Advanced Pipeline Integration ===\n")
    
    # Create temporary directory
    temp_dir = tempfile.mkdtemp()
    
    try:
        # Initialize pipeline with custom configuration
        config = {
            "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
            "max_chunk_size": 256,
            "overlap_size": 32,
            "similarity_threshold": 0.75,
            "enable_semantic_search": True,
            "enable_evidence_extraction": True,
            "batch_size": 10,
            "cache_embeddings": True
        }
        
        pipeline = NLPPipeline(config=config, storage_path=temp_dir)
        
        # Create complex document
        complex_document = Document(
            id="complex_doc",
            title="Advanced Machine Learning Techniques",
            content="""
            Machine learning has evolved significantly with the introduction of deep learning architectures.
            Transformer models like BERT and GPT have revolutionized natural language processing.
            Convolutional neural networks remain essential for computer vision tasks.
            Reinforcement learning enables agents to learn through interaction with environments.
            Unsupervised learning techniques help discover hidden patterns in data.
            Transfer learning allows models to leverage knowledge from related tasks.
            """,
            source="advanced_ml_guide",
            document_type="text",
            metadata={
                "complexity": "high",
                "topics": ["ml", "deep_learning", "nlp", "cv"],
                "target_audience": "researchers"
            }
        )
        
        print("Processing complex document...")
        
        # Process document through pipeline
        results = await pipeline.process_document(complex_document)
        
        print(f"Processing results: {len(results)} chunks created")
        
        # Perform advanced search
        search_queries = [
            "transformer models BERT GPT",
            "convolutional neural networks vision",
            "reinforcement learning agents"
        ]
        
        for query in search_queries:
            print(f"\nAdvanced search for: '{query}'")
            
            search_results = await pipeline.search(
                query=query,
                top_k=3,
                include_metadata=True,
                expand_context=True
            )
            
            print(f"Found {len(search_results)} relevant results")
            
            for i, result in enumerate(search_results, 1):
                print(f"  {i}. Score: {result.similarity_score:.3f}")
                print(f"     Content: {result.content[:80]}...")
                if result.metadata.get("expanded_context"):
                    print(f"     Context: {result.metadata['expanded_context'][:60]}...")
    
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def demonstrate_custom_processors():
    """Demonstrate custom document processors."""
    print("\n=== Custom Document Processors ===\n")
    
    class TechnicalTermProcessor(DocumentProcessor):
        """Custom processor for technical terms."""
        
        def __init__(self):
            self.technical_terms = {
                "ML": "Machine Learning",
                "AI": "Artificial Intelligence", 
                "NLP": "Natural Language Processing",
                "CV": "Computer Vision",
                "DL": "Deep Learning"
            }
        
        def process_chunk(self, chunk: DocumentChunk) -> DocumentChunk:
            """Process chunk to expand technical terms."""
            content = chunk.content
            
            for abbrev, full_term in self.technical_terms.items():
                if abbrev in content and full_term not in content:
                    content = content.replace(abbrev, f"{abbrev} ({full_term})")
            
            # Update chunk
            processed_chunk = DocumentChunk(
                id=chunk.id,
                document_id=chunk.document_id,
                content=content,
                metadata={
                    **chunk.metadata,
                    "processed_by": "TechnicalTermProcessor",
                    "expansions_applied": True
                }
            )
            
            return processed_chunk
    
    # Test custom processor
    sample_chunk = DocumentChunk(
        id="test_chunk",
        document_id="test_doc",
        content="ML and NLP are key components of modern AI systems. DL techniques improve CV applications.",
        metadata={"source": "technical_paper"}
    )
    
    processor = TechnicalTermProcessor()
    processed_chunk = processor.process_chunk(sample_chunk)
    
    print("Original content:")
    print(f"  {sample_chunk.content}")
    print("\nProcessed content:")
    print(f"  {processed_chunk.content}")
    print(f"\nMetadata: {processed_chunk.metadata}")


def demonstrate_similarity_scoring():
    """Demonstrate advanced similarity scoring."""
    print("\n=== Advanced Similarity Scoring ===\n")
    
    # Initialize similarity scorer
    similarity_scorer = SimilarityScorer(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        cache_size=1000
    )
    
    # Sample texts for comparison
    query = "machine learning algorithms for pattern recognition"
    
    candidates = [
        "Machine learning models can identify complex patterns in data",
        "Deep learning algorithms excel at pattern recognition tasks", 
        "Statistical methods are used for data analysis",
        "Computer vision techniques process visual information",
        "Natural language processing handles text understanding"
    ]
    
    print(f"Query: '{query}'")
    print(f"Candidates: {len(candidates)} texts\n")
    
    # Calculate similarities
    similarities = []
    for i, candidate in enumerate(candidates):
        similarity = similarity_scorer.calculate_similarity(query, candidate)
        similarities.append((i, candidate, similarity))
        print(f"{i+1}. Similarity: {similarity:.3f} - {candidate[:60]}...")
    
    # Rank by similarity
    similarities.sort(key=lambda x: x[2], reverse=True)
    
    print(f"\nRanked by similarity:")
    for rank, (idx, text, score) in enumerate(similarities, 1):
        print(f"  {rank}. Score: {score:.3f} - Text {idx+1}")
    
    # Show statistics
    scores = [s[2] for s in similarities]
    print(f"\nScore statistics:")
    print(f"  Mean: {sum(scores) / len(scores):.3f}")
    print(f"  Min: {min(scores):.3f}, Max: {max(scores):.3f}")
    print(f"  Cache size: {similarity_scorer.get_cache_size()}")


def demonstrate_context_expansion():
    """Demonstrate context expansion techniques."""
    print("\n=== Context Expansion ===\n")
    
    # Initialize context expander
    context_expander = ContextExpander(
        expansion_window=2,
        max_context_length=200
    )
    
    # Sample document chunks in sequence
    chunks = [
        DocumentChunk(
            id="chunk_1",
            document_id="doc_1",
            content="Machine learning is a subset of artificial intelligence.",
            metadata={"position": 0, "section": "introduction"}
        ),
        DocumentChunk(
            id="chunk_2", 
            document_id="doc_1",
            content="It enables computers to learn without explicit programming.",
            metadata={"position": 1, "section": "introduction"}
        ),
        DocumentChunk(
            id="chunk_3",
            document_id="doc_1", 
            content="Deep learning uses neural networks with multiple layers.",
            metadata={"position": 2, "section": "deep_learning"}
        ),
        DocumentChunk(
            id="chunk_4",
            document_id="doc_1",
            content="These networks can model complex patterns in data.",
            metadata={"position": 3, "section": "deep_learning"}
        )
    ]
    
    print(f"Document chunks: {len(chunks)} total\n")
    
    # Expand context for middle chunk
    target_chunk = chunks[1]  # "It enables computers..."
    
    print(f"Target chunk: '{target_chunk.content}'")
    
    expanded_chunk = context_expander.expand_context(target_chunk, chunks)
    
    print(f"Expanded context: '{expanded_chunk.content}'")
    print(f"Context metadata: {expanded_chunk.metadata.get('context_info', {})}")


async def demonstrate_error_handling():
    """Demonstrate error handling and recovery."""
    print("\n=== Error Handling and Recovery ===\n")
    
    class RobustDocumentProcessor:
        """Document processor with error handling."""
        
        def __init__(self):
            self.processed_count = 0
            self.error_count = 0
            self.errors = []
        
        async def process_documents(self, documents: List[Document]) -> Dict[str, Any]:
            """Process documents with error handling."""
            results = {
                "successful": [],
                "failed": [],
                "summary": {}
            }
            
            for doc in documents:
                try:
                    # Simulate processing with potential failure
                    if "error" in doc.title.lower():
                        raise ValueError(f"Simulated error processing: {doc.title}")
                    
                    # Simulate processing time
                    await asyncio.sleep(0.1)
                    
                    processed_doc = Document(
                        id=doc.id,
                        title=doc.title,
                        content=doc.content.upper(),  # Simple processing
                        source=doc.source,
                        document_type=doc.document_type,
                        metadata={
                            **doc.metadata,
                            "processed": True,
                            "processing_time": 0.1
                        }
                    )
                    
                    results["successful"].append(processed_doc)
                    self.processed_count += 1
                    
                except Exception as e:
                    error_info = {
                        "document_id": doc.id,
                        "error": str(e),
                        "timestamp": time.time()
                    }
                    results["failed"].append(error_info)
                    self.errors.append(error_info)
                    self.error_count += 1
                    
                    print(f"Error processing {doc.id}: {e}")
            
            results["summary"] = {
                "total": len(documents),
                "successful": self.processed_count,
                "failed": self.error_count,
                "success_rate": self.processed_count / len(documents) if documents else 0
            }
            
            return results
    
    # Test documents including one that will cause an error
    test_documents = [
        Document(id="doc1", title="Valid Document 1", content="content 1", source="test", document_type="text", metadata={}),
        Document(id="doc2", title="Error Document", content="content 2", source="test", document_type="text", metadata={}),
        Document(id="doc3", title="Valid Document 2", content="content 3", source="test", document_type="text", metadata={})
    ]
    
    processor = RobustDocumentProcessor()
    results = await processor.process_documents(test_documents)
    
    print(f"Processing summary:")
    print(f"  Total documents: {results['summary']['total']}")
    print(f"  Successful: {results['summary']['successful']}")
    print(f"  Failed: {results['summary']['failed']}")
    print(f"  Success rate: {results['summary']['success_rate']:.2%}")
    
    if results["failed"]:
        print(f"\nErrors encountered:")
        for error in results["failed"]:
            print(f"  - {error['document_id']}: {error['error']}")


async def main():
    """Main demonstration function."""
    print("NLP Engine Advanced Usage Examples")
    print("=" * 50)
    
    try:
        await demonstrate_pipeline_integration()
        demonstrate_custom_processors()
        demonstrate_similarity_scoring() 
        demonstrate_context_expansion()
        await demonstrate_error_handling()
        
        print("\n=== Advanced Examples Complete ===")
        print("All advanced examples executed successfully!")
        
    except Exception as e:
        print(f"Error during advanced demonstration: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))