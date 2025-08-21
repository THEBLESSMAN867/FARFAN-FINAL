"""Unit tests for document data models."""
import pytest
from datetime import datetime
from nlp_engine.models.document import Document, DocumentChunk, QueryResult


class TestDocumentChunk:
    """Test cases for DocumentChunk model."""
    
    def test_chunk_creation(self):
        """Test creating a document chunk."""
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Sample chunk content",
            chunk_index=0,
            start_position=0,
            end_position=20,
            metadata={"test": "value"}
        )
        
        assert chunk.id == "chunk-1"
        assert chunk.document_id == "doc-1"
        assert chunk.content == "Sample chunk content"
        assert chunk.chunk_index == 0
        assert chunk.start_position == 0
        assert chunk.end_position == 20
        assert chunk.metadata == {"test": "value"}
        assert chunk.embedding is None
    
    def test_chunk_with_embedding(self):
        """Test chunk with embedding."""
        embedding = [0.1, 0.2, 0.3]
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Content",
            chunk_index=0,
            start_position=0,
            end_position=10,
            metadata={},
            embedding=embedding
        )
        
        assert chunk.embedding == embedding
    
    def test_auto_id_generation(self):
        """Test automatic ID generation when not provided."""
        chunk = DocumentChunk(
            id="",  # Empty ID should trigger auto-generation
            document_id="doc-1",
            content="Content",
            chunk_index=0,
            start_position=0,
            end_position=10,
            metadata={}
        )
        
        assert chunk.id is not None
        assert len(chunk.id) > 0


class TestDocument:
    """Test cases for Document model."""
    
    def test_document_creation(self):
        """Test creating a document."""
        created_at = datetime.now()
        doc = Document(
            id="doc-1",
            filename="test.pdf",
            content="Document content",
            file_path="/path/to/test.pdf",
            file_size=1024,
            mime_type="application/pdf",
            created_at=created_at
        )
        
        assert doc.id == "doc-1"
        assert doc.filename == "test.pdf"
        assert doc.content == "Document content"
        assert doc.file_path == "/path/to/test.pdf"
        assert doc.file_size == 1024
        assert doc.mime_type == "application/pdf"
        assert doc.created_at == created_at
        assert doc.processed_at is None
        assert doc.metadata == {}
        assert doc.chunks == []
    
    def test_document_with_chunks(self):
        """Test document with chunks."""
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Chunk content",
            chunk_index=0,
            start_position=0,
            end_position=15,
            metadata={}
        )
        
        doc = Document(
            id="doc-1",
            filename="test.pdf",
            content="Document content",
            file_path="/path/to/test.pdf",
            file_size=1024,
            mime_type="application/pdf",
            created_at=datetime.now(),
            chunks=[chunk]
        )
        
        assert len(doc.chunks) == 1
        assert doc.chunks[0].id == "chunk-1"
    
    def test_auto_id_generation(self):
        """Test automatic ID generation for document."""
        doc = Document(
            id="",
            filename="test.pdf",
            content="Content",
            file_path="/path/to/test.pdf",
            file_size=1024,
            mime_type="application/pdf",
            created_at=datetime.now()
        )
        
        assert doc.id is not None
        assert len(doc.id) > 0


class TestQueryResult:
    """Test cases for QueryResult model."""
    
    def test_query_result_creation(self):
        """Test creating a query result."""
        doc = Document(
            id="doc-1",
            filename="test.pdf",
            content="Content",
            file_path="/path/to/test.pdf",
            file_size=1024,
            mime_type="application/pdf",
            created_at=datetime.now()
        )
        
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Chunk content",
            chunk_index=0,
            start_position=0,
            end_position=15,
            metadata={}
        )
        
        result = QueryResult(
            query="test query",
            documents=[doc],
            chunks=[chunk],
            scores=[0.85],
            total_results=1,
            execution_time=0.5,
            metadata={"search_type": "semantic"}
        )
        
        assert result.query == "test query"
        assert len(result.documents) == 1
        assert len(result.chunks) == 1
        assert result.scores == [0.85]
        assert result.total_results == 1
        assert result.execution_time == 0.5
        assert result.metadata["search_type"] == "semantic"
    
    def test_empty_query_result(self):
        """Test empty query result."""
        result = QueryResult(
            query="empty query",
            documents=[],
            chunks=[],
            scores=[],
            total_results=0,
            execution_time=0.1,
            metadata={}
        )
        
        assert result.query == "empty query"
        assert len(result.documents) == 0
        assert len(result.chunks) == 0
        assert len(result.scores) == 0
        assert result.total_results == 0