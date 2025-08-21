"""Unit tests for data models."""

import pytest
import numpy as np
from datetime import datetime

from nlp_engine.data_models import Document, Chunk, EmbeddingResult, SearchResult, ScoreResult


class TestDocument:
    """Test Document class."""
    
    def test_document_creation_valid(self):
        """Test creating a valid document."""
        doc = Document(
            id="test123",
            content="Test content",
            metadata={"key": "value"},
            created_at=datetime.now()
        )
        assert doc.id == "test123"
        assert doc.content == "Test content"
        assert doc.metadata == {"key": "value"}
    
    def test_document_creation_empty_content(self):
        """Test document creation with empty content raises error."""
        with pytest.raises(ValueError, match="Document content cannot be empty"):
            Document(
                id="test123",
                content="",
                metadata={},
                created_at=datetime.now()
            )
    
    def test_document_creation_empty_id(self):
        """Test document creation with empty ID raises error."""
        with pytest.raises(ValueError, match="Document ID cannot be empty"):
            Document(
                id="",
                content="Test content",
                metadata={},
                created_at=datetime.now()
            )
    
    def test_document_optional_file_path(self):
        """Test document with optional file path."""
        doc = Document(
            id="test123",
            content="Test content",
            metadata={},
            created_at=datetime.now(),
            file_path="/path/to/file.txt"
        )
        assert doc.file_path == "/path/to/file.txt"


class TestChunk:
    """Test Chunk class."""
    
    def test_chunk_creation_valid(self):
        """Test creating a valid chunk."""
        chunk = Chunk(
            id="chunk123",
            document_id="doc123",
            content="Chunk content",
            start_pos=0,
            end_pos=13,
            metadata={"type": "paragraph"}
        )
        assert chunk.id == "chunk123"
        assert chunk.document_id == "doc123"
        assert chunk.content == "Chunk content"
        assert chunk.start_pos == 0
        assert chunk.end_pos == 13
    
    def test_chunk_invalid_positions(self):
        """Test chunk with invalid positions."""
        with pytest.raises(ValueError, match="Positions must be non-negative"):
            Chunk(
                id="chunk123",
                document_id="doc123",
                content="Content",
                start_pos=-1,
                end_pos=10,
                metadata={}
            )
        
        with pytest.raises(ValueError, match="Start position must be less than end position"):
            Chunk(
                id="chunk123",
                document_id="doc123",
                content="Content",
                start_pos=10,
                end_pos=5,
                metadata={}
            )


class TestEmbeddingResult:
    """Test EmbeddingResult class."""
    
    def test_embedding_result_valid(self):
        """Test creating valid embedding result."""
        embedding = np.array([0.1, 0.2, 0.3])
        result = EmbeddingResult(
            chunk_id="chunk123",
            embedding=embedding,
            model_name="test-model",
            dimensions=3
        )
        assert result.chunk_id == "chunk123"
        assert np.array_equal(result.embedding, embedding)
        assert result.model_name == "test-model"
        assert result.dimensions == 3
    
    def test_embedding_result_dimension_mismatch(self):
        """Test embedding result with dimension mismatch."""
        embedding = np.array([0.1, 0.2])
        with pytest.raises(ValueError, match="Embedding dimensions mismatch"):
            EmbeddingResult(
                chunk_id="chunk123",
                embedding=embedding,
                model_name="test-model",
                dimensions=3
            )


class TestSearchResult:
    """Test SearchResult class."""
    
    def test_search_result_valid(self):
        """Test creating valid search result."""
        result = SearchResult(
            chunk_id="chunk123",
            document_id="doc123",
            content="Result content",
            similarity_score=0.85,
            metadata={"rank": 1}
        )
        assert result.chunk_id == "chunk123"
        assert result.similarity_score == 0.85
    
    def test_search_result_invalid_score(self):
        """Test search result with invalid similarity score."""
        with pytest.raises(ValueError, match="Similarity score must be between 0 and 1"):
            SearchResult(
                chunk_id="chunk123",
                document_id="doc123",
                content="Content",
                similarity_score=1.5,
                metadata={}
            )


class TestScoreResult:
    """Test ScoreResult class."""
    
    def test_score_result_valid(self):
        """Test creating valid score result."""
        result = ScoreResult(
            document_id="doc123",
            total_score=0.85,
            criteria_scores={"relevance": 0.9, "completeness": 0.8},
            evidence=["Evidence 1", "Evidence 2"],
            confidence=0.75
        )
        assert result.document_id == "doc123"
        assert result.total_score == 0.85
        assert result.confidence == 0.75
    
    def test_score_result_invalid_scores(self):
        """Test score result with invalid scores."""
        with pytest.raises(ValueError, match="Total score must be between 0 and 1"):
            ScoreResult(
                document_id="doc123",
                total_score=1.5,
                criteria_scores={},
                evidence=[],
                confidence=0.5
            )
        
        with pytest.raises(ValueError, match="Confidence must be between 0 and 1"):
            ScoreResult(
                document_id="doc123",
                total_score=0.5,
                criteria_scores={},
                evidence=[],
                confidence=1.5
            )