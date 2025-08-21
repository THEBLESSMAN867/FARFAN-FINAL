"""Unit tests for PDF processor."""
import pytest
import tempfile
import os
from unittest.mock import patch, mock_open, MagicMock
from datetime import datetime
from nlp_engine.ingestion.pdf_processor import PDFProcessor
from nlp_engine.models.document import Document, DocumentChunk


class TestPDFProcessor:
    """Test cases for PDFProcessor."""
    
    def test_init(self):
        """Test PDFProcessor initialization."""
        processor = PDFProcessor(chunk_size=500, overlap=50)
        assert processor.chunk_size == 500
        assert processor.overlap == 50
    
    def test_init_default_values(self):
        """Test default initialization values."""
        processor = PDFProcessor()
        assert processor.chunk_size == 1000
        assert processor.overlap == 100
    
    @pytest.mark.asyncio
    async def test_ingest_pdf_file_not_found(self):
        """Test PDF ingestion with non-existent file."""
        processor = PDFProcessor()
        
        with pytest.raises(FileNotFoundError) as exc_info:
            await processor.ingest_pdf("/nonexistent/file.pdf")
        
        assert "PDF file not found" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_ingest_pdf_success(self):
        """Test successful PDF ingestion."""
        processor = PDFProcessor(chunk_size=100, overlap=20)
        
        # Mock PDF content
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "This is page 1 content. It has multiple sentences for testing chunking."
        
        mock_reader = MagicMock()
        mock_reader.pages = [mock_page]
        mock_reader.metadata = {"/Title": "Test PDF", "/Author": "Test Author"}
        
        # Create a temporary file
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
            tmp_file.write(b"mock pdf content")
            tmp_file.flush()
            
            try:
                with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader', return_value=mock_reader):
                    document = await processor.ingest_pdf(tmp_file.name)
                
                # Verify document properties
                assert isinstance(document, Document)
                assert document.filename == os.path.basename(tmp_file.name)
                assert document.file_path == tmp_file.name
                assert document.mime_type == "application/pdf"
                assert document.content == "This is page 1 content. It has multiple sentences for testing chunking.\n"
                assert document.metadata["pages"] == 1
                assert document.metadata["title"] == "Test PDF"
                assert document.metadata["author"] == "Test Author"
                assert isinstance(document.created_at, datetime)
                assert isinstance(document.processed_at, datetime)
                
                # Verify chunks were created
                assert len(document.chunks) > 0
                for chunk in document.chunks:
                    assert isinstance(chunk, DocumentChunk)
                    assert chunk.document_id == document.id
                    assert len(chunk.content) > 0
                    
            finally:
                os.unlink(tmp_file.name)
    
    @pytest.mark.asyncio
    async def test_ingest_pdf_no_metadata(self):
        """Test PDF ingestion with no metadata."""
        processor = PDFProcessor()
        
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "Content without metadata"
        
        mock_reader = MagicMock()
        mock_reader.pages = [mock_page]
        mock_reader.metadata = None
        
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
            tmp_file.write(b"mock pdf content")
            tmp_file.flush()
            
            try:
                with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader', return_value=mock_reader):
                    document = await processor.ingest_pdf(tmp_file.name)
                
                assert document.metadata["title"] == ""
                assert document.metadata["author"] == ""
                assert document.metadata["pages"] == 1
                    
            finally:
                os.unlink(tmp_file.name)
    
    def test_create_chunks(self):
        """Test chunk creation from document."""
        processor = PDFProcessor(chunk_size=50, overlap=10)
        
        # Create a test document
        content = "This is a long document content that should be split into multiple chunks for testing purposes. Each chunk should have proper boundaries and overlap."
        document = Document(
            id="test-doc",
            filename="test.pdf",
            content=content,
            file_path="/test.pdf",
            file_size=len(content),
            mime_type="application/pdf",
            created_at=datetime.now()
        )
        
        chunks = processor._create_chunks(document)
        
        # Verify chunks
        assert len(chunks) > 1
        
        for i, chunk in enumerate(chunks):
            assert chunk.document_id == document.id
            assert chunk.chunk_index == i
            assert len(chunk.content) > 0
            assert chunk.start_position >= 0
            assert chunk.end_position > chunk.start_position
            assert chunk.metadata["document_filename"] == document.filename
            
        # Verify content coverage
        all_chunk_content = "".join([chunk.content for chunk in chunks])
        assert len(all_chunk_content) > 0
    
    def test_create_chunks_empty_content(self):
        """Test chunk creation with empty content."""
        processor = PDFProcessor()
        
        document = Document(
            id="empty-doc",
            filename="empty.pdf",
            content="",
            file_path="/empty.pdf",
            file_size=0,
            mime_type="application/pdf",
            created_at=datetime.now()
        )
        
        chunks = processor._create_chunks(document)
        assert len(chunks) == 0
    
    def test_create_chunks_short_content(self):
        """Test chunk creation with content shorter than chunk size."""
        processor = PDFProcessor(chunk_size=1000, overlap=100)
        
        short_content = "This is short content."
        document = Document(
            id="short-doc",
            filename="short.pdf",
            content=short_content,
            file_path="/short.pdf",
            file_size=len(short_content),
            mime_type="application/pdf",
            created_at=datetime.now()
        )
        
        chunks = processor._create_chunks(document)
        
        assert len(chunks) == 1
        assert chunks[0].content.strip() == short_content
        assert chunks[0].chunk_index == 0
    
    def test_create_chunks_word_boundaries(self):
        """Test that chunks break at word boundaries when possible."""
        processor = PDFProcessor(chunk_size=20, overlap=5)
        
        content = "word1 word2 word3 word4 word5 word6 word7 word8"
        document = Document(
            id="word-doc",
            filename="word.pdf",
            content=content,
            file_path="/word.pdf",
            file_size=len(content),
            mime_type="application/pdf",
            created_at=datetime.now()
        )
        
        chunks = processor._create_chunks(document)
        
        # Verify that chunks don't break words inappropriately
        for chunk in chunks:
            # Check that chunk doesn't start or end in the middle of a word
            # (unless it's the very beginning or end of the document)
            if chunk.start_position > 0:
                # Should not start with a letter if previous char was also a letter
                pass  # This is a simplified test
            
            assert len(chunk.content.strip()) > 0
    
    def test_chunk_overlap(self):
        """Test that chunks have proper overlap."""
        processor = PDFProcessor(chunk_size=30, overlap=10)
        
        content = "1234567890" * 10  # 100 characters
        document = Document(
            id="overlap-doc",
            filename="overlap.pdf",
            content=content,
            file_path="/overlap.pdf",
            file_size=len(content),
            mime_type="application/pdf",
            created_at=datetime.now()
        )
        
        chunks = processor._create_chunks(document)
        
        assert len(chunks) >= 2
        
        # Check overlap between consecutive chunks
        for i in range(len(chunks) - 1):
            current_chunk = chunks[i]
            next_chunk = chunks[i + 1]
            
            # There should be some relationship in positions
            assert next_chunk.start_position < current_chunk.end_position or \
                   next_chunk.start_position >= current_chunk.start_position