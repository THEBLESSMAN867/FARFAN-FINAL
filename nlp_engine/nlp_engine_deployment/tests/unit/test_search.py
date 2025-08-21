"""Unit tests for search functionality."""

import pytest
import numpy as np

from nlp_engine.search import VectorSearch
from nlp_engine.data_models import Chunk, EmbeddingResult


class TestVectorSearch:
    """Test VectorSearch class."""
    
    def test_init_empty(self):
        """Test initialization creates empty index."""
        search = VectorSearch()
        assert len(search.embeddings) == 0
        assert len(search.chunks) == 0
        assert search.get_index_size() == 0
    
    def test_add_embeddings_valid(self, vector_search, sample_embeddings, sample_chunks):
        """Test adding valid embeddings and chunks."""
        vector_search.add_embeddings(sample_embeddings, sample_chunks)
        
        assert vector_search.get_index_size() == len(sample_chunks)
        assert len(vector_search.embeddings) == len(sample_chunks)
        assert len(vector_search.chunks) == len(sample_chunks)
    
    def test_add_embeddings_length_mismatch(self, vector_search, sample_embeddings, sample_chunks):
        """Test adding embeddings with mismatched lengths."""
        with pytest.raises(ValueError, match="Number of embeddings must match number of chunks"):
            vector_search.add_embeddings(sample_embeddings[:2], sample_chunks)
    
    def test_add_embeddings_id_mismatch(self, vector_search):
        """Test adding embeddings with mismatched chunk IDs."""
        chunk = Chunk(
            id="chunk1",
            document_id="doc1",
            content="test",
            start_pos=0,
            end_pos=4,
            metadata={}
        )
        
        embedding = EmbeddingResult(
            chunk_id="chunk2",  # Mismatched ID
            embedding=np.array([0.1, 0.2, 0.3]),
            model_name="test",
            dimensions=3
        )
        
        with pytest.raises(ValueError, match="Embedding chunk ID chunk2 doesn't match chunk ID chunk1"):
            vector_search.add_embeddings([embedding], [chunk])
    
    def test_search_empty_index(self, vector_search):
        """Test searching empty index returns empty results."""
        query_embedding = np.array([0.1, 0.2, 0.3])
        results = vector_search.search(query_embedding)
        
        assert len(results) == 0
    
    def test_search_with_results(self, vector_search, sample_embeddings, sample_chunks, embedding_generator):
        """Test search returns relevant results."""
        vector_search.add_embeddings(sample_embeddings, sample_chunks)
        
        # Use content from first chunk as query
        query_embedding = embedding_generator.generate_query_embedding(sample_chunks[0].content)
        results = vector_search.search(query_embedding, top_k=3)
        
        assert len(results) <= 3
        assert len(results) <= len(sample_chunks)
        
        # Results should be sorted by similarity (descending)
        for i in range(1, len(results)):
            assert results[i-1].similarity_score >= results[i].similarity_score
    
    def test_search_top_k_limit(self, vector_search, sample_embeddings, sample_chunks, embedding_generator):
        """Test search respects top_k limit."""
        vector_search.add_embeddings(sample_embeddings, sample_chunks)
        
        query_embedding = embedding_generator.generate_query_embedding("test query")
        results = vector_search.search(query_embedding, top_k=2)
        
        assert len(results) <= 2
    
    def test_search_min_similarity_filter(self, vector_search, sample_embeddings, sample_chunks, embedding_generator):
        """Test search filters by minimum similarity."""
        vector_search.add_embeddings(sample_embeddings, sample_chunks)
        
        query_embedding = embedding_generator.generate_query_embedding("test query")
        results = vector_search.search(query_embedding, min_similarity=0.9)
        
        # All results should have similarity >= 0.9
        for result in results:
            assert result.similarity_score >= 0.9
    
    def test_cosine_similarity_calculation(self, vector_search):
        """Test cosine similarity calculation."""
        vec1 = np.array([1.0, 0.0, 0.0])
        vec2 = np.array([0.0, 1.0, 0.0])
        vec3 = np.array([1.0, 0.0, 0.0])
        
        # Orthogonal vectors should have similarity 0
        sim1 = vector_search._cosine_similarity(vec1, vec2)
        assert abs(sim1 - 0.0) < 1e-6
        
        # Identical vectors should have similarity 1
        sim2 = vector_search._cosine_similarity(vec1, vec3)
        assert abs(sim2 - 1.0) < 1e-6
    
    def test_cosine_similarity_zero_vectors(self, vector_search):
        """Test cosine similarity with zero vectors."""
        vec1 = np.array([1.0, 2.0, 3.0])
        zero_vec = np.array([0.0, 0.0, 0.0])
        
        sim = vector_search._cosine_similarity(vec1, zero_vec)
        assert sim == 0.0
    
    def test_clear_index(self, vector_search, sample_embeddings, sample_chunks):
        """Test clearing the search index."""
        vector_search.add_embeddings(sample_embeddings, sample_chunks)
        assert vector_search.get_index_size() > 0
        
        vector_search.clear_index()
        assert vector_search.get_index_size() == 0
        assert len(vector_search.embeddings) == 0
        assert len(vector_search.chunks) == 0
    
    def test_search_result_structure(self, vector_search, sample_embeddings, sample_chunks, embedding_generator):
        """Test search result structure and content."""
        vector_search.add_embeddings(sample_embeddings, sample_chunks)
        
        query_embedding = embedding_generator.generate_query_embedding("test")
        results = vector_search.search(query_embedding, top_k=1)
        
        if results:
            result = results[0]
            assert hasattr(result, 'chunk_id')
            assert hasattr(result, 'document_id')
            assert hasattr(result, 'content')
            assert hasattr(result, 'similarity_score')
            assert hasattr(result, 'metadata')
            
            # Verify result corresponds to indexed chunk
            chunk = vector_search.chunks[result.chunk_id]
            assert result.document_id == chunk.document_id
            assert result.content == chunk.content