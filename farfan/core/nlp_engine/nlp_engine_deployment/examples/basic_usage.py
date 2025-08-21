#!/usr/bin/env python3
"""
Basic usage example of the hybrid retrieval system.
"""

import os
import sys
import tempfile
import shutil
from typing import List, Dict, Any

# Add project path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nlp_engine.hybrid_retriever import HybridRetriever
from nlp_engine.models.document import Document
from nlp_engine.processing.semantic_processor import SemanticChunker
from semantic_reranking.reranker import SemanticReranker


def create_sample_documents() -> List[Document]:
    """Create sample documents for demonstration."""
    documents = [
        Document(
            id="doc_1",
            title="Introduction to Machine Learning",
            content="Machine learning is a subset of artificial intelligence that enables computers to learn without being explicitly programmed. It focuses on developing algorithms that can identify patterns in data.",
            source="ml_textbook",
            document_type="text",
            metadata={"category": "education", "topic": "machine_learning"}
        ),
        Document(
            id="doc_2", 
            title="Deep Learning Fundamentals",
            content="Deep learning uses neural networks with multiple layers to model and understand complex patterns in data. It has revolutionized fields like computer vision and natural language processing.",
            source="dl_guide",
            document_type="text",
            metadata={"category": "education", "topic": "deep_learning"}
        ),
        Document(
            id="doc_3",
            title="Natural Language Processing",
            content="Natural language processing combines computational linguistics with machine learning to help computers understand human language. It enables applications like chatbots and translation systems.",
            source="nlp_handbook",
            document_type="text",
            metadata={"category": "education", "topic": "nlp"}
        )
    ]
    return documents


def demonstrate_basic_search():
    """Demonstrate basic search functionality."""
    print("=== Basic Hybrid Search Demonstration ===\n")
    
    # Create temporary directory for indices
    temp_dir = tempfile.mkdtemp()
    
    try:
        # Initialize hybrid retriever
        retriever = HybridRetriever(
            vector_index_path=os.path.join(temp_dir, "vector_index"),
            lexical_index_path=os.path.join(temp_dir, "lexical_index")
        )
        
        # Create and index sample documents
        documents = create_sample_documents()
        
        print("Indexing documents...")
        for doc in documents:
            retriever.add_document(doc)
        
        print(f"Indexed {len(documents)} documents\n")
        
        # Perform searches
        queries = [
            "machine learning algorithms",
            "neural networks",
            "language processing"
        ]
        
        for query in queries:
            print(f"Query: '{query}'")
            
            # Semantic search
            semantic_results = retriever.semantic_search(query, top_k=2)
            print(f"  Semantic results: {len(semantic_results)} documents")
            
            # Lexical search  
            lexical_results = retriever.lexical_search(query, top_k=2)
            print(f"  Lexical results: {len(lexical_results)} documents")
            
            # Hybrid search
            hybrid_results = retriever.hybrid_search(query, top_k=2)
            print(f"  Hybrid results: {len(hybrid_results)} documents")
            
            # Show top result
            if hybrid_results:
                top_result = hybrid_results[0]
                print(f"  Top result: {top_result.title} (score: {top_result.score:.3f})")
            
            print()
    
    finally:
        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)


def demonstrate_reranking():
    """Demonstrate semantic reranking."""
    print("=== Semantic Re-ranking Demonstration ===\n")
    
    # Create sample search results
    from nlp_engine.models.document import SearchResult
    
    search_results = [
        SearchResult(
            chunk_id="chunk_1",
            document_id="doc_1", 
            content="Machine learning algorithms can identify patterns in large datasets",
            similarity_score=0.8,
            metadata={"source": "ml_textbook"}
        ),
        SearchResult(
            chunk_id="chunk_2",
            document_id="doc_2",
            content="Deep learning models use multiple layers for complex pattern recognition", 
            similarity_score=0.75,
            metadata={"source": "dl_guide"}
        ),
        SearchResult(
            chunk_id="chunk_3",
            document_id="doc_3",
            content="Natural language processing enables computers to understand text",
            similarity_score=0.7,
            metadata={"source": "nlp_handbook"}
        )
    ]
    
    # Initialize reranker
    reranker = SemanticReranker(model_name="sentence-transformers/all-MiniLM-L6-v2")
    
    query = "machine learning pattern recognition"
    print(f"Query: '{query}'")
    print(f"Original results: {len(search_results)} documents\n")
    
    # Show original order
    print("Original ranking:")
    for i, result in enumerate(search_results, 1):
        print(f"  {i}. Score: {result.similarity_score:.3f} - {result.content[:50]}...")
    
    # Re-rank results
    reranked_results = reranker.rerank_results(query, search_results, top_k=3)
    
    print(f"\nRe-ranked results:")
    for i, result in enumerate(reranked_results, 1):
        print(f"  {i}. Score: {result.similarity_score:.3f} - {result.content[:50]}...")
    
    # Show statistics
    print("\nRe-ranking statistics:")
    stats = reranker.get_statistics(reranked_results)
    for key, value in stats.items():
        print(f"  {key}: {value}")


def demonstrate_chunking():
    """Demonstrate document chunking."""
    print("\n=== Document Chunking Demonstration ===\n")
    
    # Create a longer sample document
    long_document = Document(
        id="long_doc",
        title="Comprehensive Guide to AI",
        content="""
        Artificial Intelligence (AI) is a broad field of computer science focused on creating intelligent machines.
        Machine learning is a crucial subset of AI that enables systems to automatically learn and improve from experience.
        Deep learning, a specialized area of machine learning, uses neural networks with multiple layers.
        Natural language processing allows computers to understand and process human language.
        Computer vision enables machines to interpret and understand visual information from the world.
        Robotics combines AI with physical systems to create autonomous machines.
        Expert systems use knowledge bases and inference engines to solve complex problems.
        """,
        source="ai_guide",
        document_type="text",
        metadata={"category": "comprehensive", "length": "long"}
    )
    
    # Initialize chunker
    chunker = SemanticChunker(max_chunk_size=100, overlap_size=20)
    
    print(f"Original document length: {len(long_document.content)} characters")
    
    # Chunk the document
    chunks = chunker.chunk_document(long_document)
    
    print(f"Number of chunks created: {len(chunks)}")
    print("\nChunk preview:")
    
    for i, chunk in enumerate(chunks[:3], 1):
        preview = chunk.content[:80].replace('\n', ' ').strip()
        print(f"  Chunk {i}: {preview}...")
    
    if len(chunks) > 3:
        print(f"  ... and {len(chunks) - 3} more chunks")


def main():
    """Main demonstration function."""
    print("NLP Engine Basic Usage Examples")
    print("=" * 50)
    
    try:
        demonstrate_basic_search()
        demonstrate_reranking()
        demonstrate_chunking()
        
        print("\n=== Demonstration Complete ===")
        print("All examples executed successfully!")
        
    except Exception as e:
        print(f"Error during demonstration: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())