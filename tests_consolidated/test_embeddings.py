"""Unit tests for embeddings."""

import pytest
import numpy as np
from unittest.mock import patch

from nlp_engine.embeddings import EmbeddingGenerator
from nlp_engine.data_models import Chunk


class TestEmbeddingGenerator:
    """Test EmbeddingGenerator class."""
    
    def test_init_default_params(self):
        """Test initialization with default parameters."""
        generator = EmbeddingGenerator()
        assert generator.model_name == "mock-embedding-model"
        assert generator.dimensions == 384
    
    def test_init_custom_params(self):
        """Test initialization with custom parameters."""
        generator = EmbeddingGenerator(model_name="custom-model", dimensions=128)
        assert generator.model_name == "custom-model"
        assert generator.dimensions == 128
    
    def test_generate_embedding_valid_chunk(self, embedding_generator, sample_chunks):
        """Test generating embedding for valid chunk."""
        chunk = sample_chunks[0]
        result = embedding_generator.generate_embedding(chunk)
        
        assert result.chunk_id == chunk.id
        assert result.model_name == embedding_generator.model_name
        assert result.dimensions == embedding_generator.dimensions
        assert result.embedding.shape == (embedding_generator.dimensions,)
        assert result.embedding.dtype == np.float32
    
    def test_generate_embedding_empty_content(self, embedding_generator):
        """Test generating embedding for chunk with empty content."""
        empty_chunk = Chunk(
            id="empty",
            document_id="doc123",
            content="",
            start_pos=0,
            end_pos=0,
            metadata={}
        )
        
        with pytest.raises(ValueError, match="Cannot generate embedding for empty content"):
            embedding_generator.generate_embedding(empty_chunk)
    
    def test_generate_embedding_normalized(self, embedding_generator, sample_chunks):
        """Test that generated embeddings are normalized."""
        chunk = sample_chunks[0]
        result = embedding_generator.generate_embedding(chunk)
        
        # Check that embedding is normalized (L2 norm should be approximately 1)
        norm = np.linalg.norm(result.embedding)
        assert abs(norm - 1.0) < 1e-6
    
    def test_generate_embedding_deterministic(self, embedding_generator, sample_chunks):
        """Test that embeddings are deterministic for same content."""
        chunk = sample_chunks[0]
        
        result1 = embedding_generator.generate_embedding(chunk)
        result2 = embedding_generator.generate_embedding(chunk)
        
        np.testing.assert_array_equal(result1.embedding, result2.embedding)
    
    def test_generate_batch_embeddings_valid(self, embedding_generator, sample_chunks):
        """Test generating embeddings for multiple chunks."""
        results = embedding_generator.generate_batch_embeddings(sample_chunks)
        
        assert len(results) == len(sample_chunks)
        for i, result in enumerate(results):
            assert result.chunk_id == sample_chunks[i].id
            assert result.embedding.shape == (embedding_generator.dimensions,)
    
    def test_generate_batch_embeddings_empty(self, embedding_generator):
        """Test generating embeddings for empty chunk list."""
        results = embedding_generator.generate_batch_embeddings([])
        assert len(results) == 0
    
    def test_generate_query_embedding_valid(self, embedding_generator):
        """Test generating embedding for query."""
        query = "test query"
        embedding = embedding_generator.generate_query_embedding(query)
        
        assert embedding.shape == (embedding_generator.dimensions,)
        assert embedding.dtype == np.float32
        
        # Check normalization
        norm = np.linalg.norm(embedding)
        assert abs(norm - 1.0) < 1e-6
    
    def test_generate_query_embedding_empty(self, embedding_generator):
        """Test generating embedding for empty query."""
        with pytest.raises(ValueError, match="Cannot generate embedding for empty query"):
            embedding_generator.generate_query_embedding("")
    
    def test_generate_query_embedding_deterministic(self, embedding_generator):
        """Test that query embeddings are deterministic."""
        query = "test query"
        
        embedding1 = embedding_generator.generate_query_embedding(query)
        embedding2 = embedding_generator.generate_query_embedding(query)
        
        np.testing.assert_array_equal(embedding1, embedding2)
    
    def test_different_content_different_embeddings(self, embedding_generator):
        """Test that different content produces different embeddings."""
        chunk1 = Chunk(
            id="chunk1",
            document_id="doc1",
            content="This is content one",
            start_pos=0,
            end_pos=19,
            metadata={}
        )
        
        chunk2 = Chunk(
            id="chunk2", 
            document_id="doc1",
            content="This is content two",
            start_pos=20,
            end_pos=39,
            metadata={}
        )
        
        result1 = embedding_generator.generate_embedding(chunk1)
        result2 = embedding_generator.generate_embedding(chunk2)
        
        # Embeddings should be different
        assert not np.array_equal(result1.embedding, result2.embedding)