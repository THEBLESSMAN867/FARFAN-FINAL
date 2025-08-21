"""Unit tests for vector search."""
import pytest
import numpy as np
import tempfile
import os
from unittest.mock import patch, Mock
from nlp_engine.processing.vector_search import VectorSearchIndex
from nlp_engine.models.document import DocumentChunk


class TestVectorSearchIndex:
    """Test cases for VectorSearchIndex."""
    
    def test_init(self):
        """Test VectorSearchIndex initialization."""
        index = VectorSearchIndex(dimension=384)
        
        assert index.dimension == 384
        assert index.index is not None
        assert len(index.chunk_metadata) == 0
        assert len(index.chunk_ids) == 0
    
    def test_init_default_dimension(self):
        """Test default dimension initialization."""
        index = VectorSearchIndex()
        
        assert index.dimension == 384
    
    def test_add_chunks_success(self):
        """Test adding chunks to the index successfully."""
        index = VectorSearchIndex(dimension=3)
        
        chunks = [
            DocumentChunk(
                id="chunk-1",
                document_id="doc-1",
                content="First chunk",
                chunk_index=0,
                start_position=0,
                end_position=11,
                metadata={"test": "value1"},
                embedding=[0.1, 0.2, 0.3]
            ),
            DocumentChunk(
                id="chunk-2",
                document_id="doc-1",
                content="Second chunk",
                chunk_index=1,
                start_position=11,
                end_position=23,
                metadata={"test": "value2"},
                embedding=[0.4, 0.5, 0.6]
            )
        ]
        
        index.add_chunks(chunks)
        
        assert index.index.ntotal == 2
        assert len(index.chunk_metadata) == 2
        assert len(index.chunk_ids) == 2
        
        assert index.chunk_ids[0] == "chunk-1"
        assert index.chunk_ids[1] == "chunk-2"
        
        assert index.chunk_metadata[0]["id"] == "chunk-1"
        assert index.chunk_metadata[0]["content"] == "First chunk"
        assert index.chunk_metadata[1]["id"] == "chunk-2"
        assert index.chunk_metadata[1]["content"] == "Second chunk"
    
    def test_add_chunks_no_embedding(self):
        """Test adding chunks without embeddings raises error."""
        index = VectorSearchIndex(dimension=3)
        
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Chunk without embedding",
            chunk_index=0,
            start_position=0,
            end_position=25,
            metadata={},
            embedding=None
        )
        
        with pytest.raises(ValueError) as exc_info:
            index.add_chunks([chunk])
        
        assert "has no embedding" in str(exc_info.value)
    
    def test_add_chunks_empty_list(self):
        """Test adding empty list of chunks."""
        index = VectorSearchIndex(dimension=3)
        
        index.add_chunks([])
        
        assert index.index.ntotal == 0
        assert len(index.chunk_metadata) == 0
        assert len(index.chunk_ids) == 0
    
    def test_search_success(self):
        """Test successful search."""
        index = VectorSearchIndex(dimension=3)
        
        chunks = [
            DocumentChunk(
                id="chunk-1",
                document_id="doc-1",
                content="First chunk",
                chunk_index=0,
                start_position=0,
                end_position=11,
                metadata={},
                embedding=[1.0, 0.0, 0.0]
            ),
            DocumentChunk(
                id="chunk-2",
                document_id="doc-1",
                content="Second chunk",
                chunk_index=1,
                start_position=11,
                end_position=23,
                metadata={},
                embedding=[0.0, 1.0, 0.0]
            )
        ]
        
        index.add_chunks(chunks)
        
        # Search with query similar to first chunk
        query_embedding = [0.9, 0.1, 0.0]
        scores, results = index.search(query_embedding, top_k=2)
        
        assert len(scores) == 2
        assert len(results) == 2
        
        # First result should be chunk-1 (more similar)
        assert results[0]["id"] == "chunk-1"
        assert results[0]["content"] == "First chunk"
        assert "score" in results[0]
        
        # Scores should be in descending order
        assert scores[0] >= scores[1]
    
    def test_search_empty_index(self):
        """Test search on empty index."""
        index = VectorSearchIndex(dimension=3)
        
        query_embedding = [1.0, 0.0, 0.0]
        scores, results = index.search(query_embedding, top_k=5)
        
        assert len(scores) == 0
        assert len(results) == 0
    
    def test_search_top_k_limit(self):
        """Test search respects top_k limit."""
        index = VectorSearchIndex(dimension=3)
        
        chunks = []
        for i in range(10):
            chunk = DocumentChunk(
                id=f"chunk-{i}",
                document_id="doc-1",
                content=f"Chunk {i}",
                chunk_index=i,
                start_position=i*10,
                end_position=(i+1)*10,
                metadata={},
                embedding=[np.random.random(), np.random.random(), np.random.random()]
            )
            chunks.append(chunk)
        
        index.add_chunks(chunks)
        
        query_embedding = [1.0, 0.0, 0.0]
        scores, results = index.search(query_embedding, top_k=3)
        
        assert len(scores) == 3
        assert len(results) == 3
    
    def test_save_and_load_index(self):
        """Test saving and loading index."""
        index = VectorSearchIndex(dimension=3)
        
        chunks = [
            DocumentChunk(
                id="chunk-1",
                document_id="doc-1",
                content="Test chunk",
                chunk_index=0,
                start_position=0,
                end_position=10,
                metadata={"key": "value"},
                embedding=[0.1, 0.2, 0.3]
            )
        ]
        
        index.add_chunks(chunks)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            filepath = os.path.join(temp_dir, "test_index")
            
            # Save index
            index.save_index(filepath)
            
            # Verify files were created
            assert os.path.exists(f"{filepath}.index")
            assert os.path.exists(f"{filepath}.metadata")
            
            # Create new index and load
            new_index = VectorSearchIndex(dimension=3)
            new_index.load_index(filepath)
            
            # Verify loaded index
            assert new_index.index.ntotal == 1
            assert len(new_index.chunk_metadata) == 1
            assert len(new_index.chunk_ids) == 1
            assert new_index.dimension == 3
            
            assert new_index.chunk_ids[0] == "chunk-1"
            assert new_index.chunk_metadata[0]["id"] == "chunk-1"
            assert new_index.chunk_metadata[0]["content"] == "Test chunk"
    
    def test_get_index_stats(self):
        """Test getting index statistics."""
        index = VectorSearchIndex(dimension=384)
        
        # Empty index stats
        stats = index.get_index_stats()
        assert stats["total_vectors"] == 0
        assert stats["dimension"] == 384
        assert "index_type" in stats
        assert stats["memory_usage_mb"] == 0
        
        # Add some chunks
        chunks = []
        for i in range(5):
            chunk = DocumentChunk(
                id=f"chunk-{i}",
                document_id="doc-1",
                content=f"Chunk {i}",
                chunk_index=i,
                start_position=i*10,
                end_position=(i+1)*10,
                metadata={},
                embedding=np.random.random(384).tolist()
            )
            chunks.append(chunk)
        
        index.add_chunks(chunks)
        
        stats = index.get_index_stats()
        assert stats["total_vectors"] == 5
        assert stats["dimension"] == 384
        assert stats["memory_usage_mb"] > 0
    
    def test_clear_index(self):
        """Test clearing the index."""
        index = VectorSearchIndex(dimension=3)
        
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Test chunk",
            chunk_index=0,
            start_position=0,
            end_position=10,
            metadata={},
            embedding=[0.1, 0.2, 0.3]
        )
        
        index.add_chunks([chunk])
        
        assert index.index.ntotal == 1
        assert len(index.chunk_metadata) == 1
        assert len(index.chunk_ids) == 1
        
        index.clear()
        
        assert index.index.ntotal == 0
        assert len(index.chunk_metadata) == 0
        assert len(index.chunk_ids) == 0
    
    def test_embedding_normalization(self):
        """Test that embeddings are normalized for cosine similarity."""
        index = VectorSearchIndex(dimension=3)
        
        # Create chunk with non-normalized embedding
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Test chunk",
            chunk_index=0,
            start_position=0,
            end_position=10,
            metadata={},
            embedding=[3.0, 4.0, 0.0]  # Magnitude = 5
        )
        
        index.add_chunks([chunk])
        
        # Search with normalized query
        query_embedding = [0.6, 0.8, 0.0]  # Same direction, normalized
        scores, results = index.search(query_embedding, top_k=1)
        
        # Should get high similarity (close to 1.0) due to same direction
        assert len(scores) == 1
        assert scores[0] > 0.9  # High cosine similarity
    
    def test_search_with_invalid_indices(self):
        """Test search handles invalid indices gracefully."""
        index = VectorSearchIndex(dimension=3)
        
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Test chunk",
            chunk_index=0,
            start_position=0,
            end_position=10,
            metadata={},
            embedding=[1.0, 0.0, 0.0]
        )
        
        index.add_chunks([chunk])
        
        # Mock FAISS to return invalid indices
        with patch.object(index.index, 'search') as mock_search:
            # Return mix of valid and invalid indices
            mock_search.return_value = (np.array([[0.9, 0.8]]), np.array([[0, -1]]))
            
            query_embedding = [1.0, 0.0, 0.0]
            scores, results = index.search(query_embedding, top_k=2)
            
            # Should only return valid results
            assert len(results) == 1  # Only valid index 0
            assert results[0]["id"] == "chunk-1"