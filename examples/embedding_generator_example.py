"""Example usage of the refactored EmbeddingGenerator with batch processing and configurable architecture."""

import numpy as np
from processing.embedding_generator import (
    EmbeddingGenerator,
    EmbeddingConfig,
    EmbeddingModelType,
    ChainIdNotFoundError,
    ChunkNodeNotFoundError
)


def main():
    """Demonstrate the enhanced EmbeddingGenerator functionality."""
    
    # Example 1: Simulated embedding model (fast for testing)
    print("=== Example 1: Simulated Embedding Model ===")
    
    simulated_config = EmbeddingConfig(
        model_type=EmbeddingModelType.SIMULATED,
        embedding_dim=256,
        batch_size=8,
        simulated_seed=42,
        normalize_embeddings=True
    )
    
    generator = EmbeddingGenerator(simulated_config)
    
    # Sample chunks with proper structure
    sample_chunks = [
        {
            "chunk_id": "chunk_001",
            "chain_id": "chain_alpha",
            "text": "This document discusses the territorial development plan for the northern region.",
            "source_document_id": "doc_123",
            "source_path": "/docs/territorial_plan_north.pdf",
            "source_section": "introduction"
        },
        {
            "chunk_id": "chunk_002", 
            "chain_id": "chain_alpha",
            "text": "The economic analysis shows significant growth potential in agricultural sectors.",
            "source_document_id": "doc_123",
            "source_path": "/docs/territorial_plan_north.pdf", 
            "source_section": "economic_analysis"
        },
        {
            "chunk_id": "chunk_003",
            "chain_id": "chain_beta",
            "text": "Infrastructure development requires coordinated investment in transportation networks.",
            "source_document_id": "doc_124",
            "source_path": "/docs/infrastructure_report.pdf",
            "source_section": "transportation"
        }
    ]
    
    # Generate embeddings using batch processing
    embeddings = generator.generate_embeddings(sample_chunks)
    
    print(f"Generated {len(embeddings)} embeddings")
    for emb in embeddings:
        print(f"  - Chunk {emb['chunk_id']}: {emb['embedding_dimension']} dims, "
              f"chain: {emb['chain_id']}, normalized: {emb['normalized']}")
    
    # Example 2: Query embedding and similarity search
    print("\n=== Example 2: Query Embedding and Similarity Search ===")
    
    query = "agricultural development and economic growth"
    query_result = generator.generate_query_embedding(query)
    
    print(f"Query embedding generated: {query_result['embedding_dimension']} dimensions")
    
    # Perform vectorized similarity search
    similarity_results = generator.vectorized_similarity_search(
        query_result["embedding"],
        [emb["embedding"] for emb in embeddings],
        top_k=3
    )
    
    print(f"Top {len(similarity_results)} similar chunks:")
    for i, result in enumerate(similarity_results):
        chunk_idx = result["index"]
        score = result["similarity_score"]
        chunk_id = sample_chunks[chunk_idx]["chunk_id"]
        print(f"  {i+1}. Chunk {chunk_id}: similarity = {score:.4f}")
    
    # Example 3: Batch similarity search
    print("\n=== Example 3: Batch Similarity Search ===")
    
    queries = [
        {"embedding_id": "q1", "query": "territorial development", "embedding": query_result["embedding"]},
        {"embedding_id": "q2", "query": "infrastructure investment", 
         "embedding": generator.generate_query_embedding("infrastructure investment")["embedding"]}
    ]
    
    candidates = [
        {
            "embedding_id": emb["embedding_id"],
            "chunk_id": emb["chunk_id"], 
            "chain_id": emb["chain_id"],
            "embedding": emb["embedding"]
        }
        for emb in embeddings
    ]
    
    batch_results = generator.batch_similarity_search(queries, candidates, top_k=2)
    
    for query_id, results in batch_results.items():
        print(f"Query {query_id} results:")
        for result in results:
            print(f"  - Chunk {result['chunk_id']}: score = {result['similarity_score']:.4f}")
    
    # Example 4: Error handling demonstration
    print("\n=== Example 4: Error Handling ===")
    
    # Test missing chain_id error
    try:
        invalid_chunks = [{"chunk_id": "bad_chunk", "text": "Missing chain_id"}]
        generator.generate_embeddings(invalid_chunks)
    except ChainIdNotFoundError as e:
        print(f"✓ Caught expected error: {e}")
    
    # Test missing chunk_id error  
    try:
        invalid_chunks = [{"chain_id": "chain_001", "text": "Missing chunk_id"}]
        generator.generate_embeddings(invalid_chunks)
    except ChunkNodeNotFoundError as e:
        print(f"✓ Caught expected error: {e}")
    
    # Example 5: Configuration with sentence transformers (if available)
    print("\n=== Example 5: Sentence Transformer Configuration (Demo) ===")
    
    try:
        st_config = EmbeddingConfig(
            model_type=EmbeddingModelType.SENTENCE_TRANSFORMER,
            model_name="all-MiniLM-L6-v2",
            batch_size=16,
            max_seq_length=512,
            use_vectorized_similarity=True
        )
        
        # This will work if sentence-transformers is installed
        st_generator = EmbeddingGenerator(st_config)
        print(f"✓ Sentence transformer model loaded: {st_config.model_name}")
        print(f"  Embedding dimension: {st_generator.config.embedding_dim}")
        
        # Generate a small batch to test
        st_embeddings = st_generator.generate_embeddings(sample_chunks[:2])
        print(f"  Generated {len(st_embeddings)} embeddings with real model")
        
    except Exception as e:
        print(f"ℹ Sentence transformer not available: {e}")
        print("  Install with: pip install sentence-transformers")
    
    print("\n=== Example Complete ===")


if __name__ == "__main__":
    main()