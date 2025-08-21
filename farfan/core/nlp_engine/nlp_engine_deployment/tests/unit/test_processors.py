"""Unit tests for processors."""

import pytest
from unittest.mock import patch, mock_open
from datetime import datetime

from nlp_engine.processors import TextProcessor, SemanticChunker, PDFIngester
from nlp_engine.data_models import Document


class TestTextProcessor:
    """Test TextProcessor class."""
    
    def test_clean_text_basic(self, text_processor):
        """Test basic text cleaning."""
        dirty_text = "  This   has    extra   spaces  "
        clean_text = text_processor.clean_text(dirty_text)
        assert clean_text == "This has extra spaces"
    
    def test_clean_text_special_characters(self, text_processor):
        """Test cleaning special characters."""
        text = "Hello@#$%^&* world!"
        clean_text = text_processor.clean_text(text)
        assert "Hello" in clean_text
        assert "world!" in clean_text
        assert "@#$%^&*" not in clean_text
    
    def test_clean_text_empty(self, text_processor):
        """Test cleaning empty text."""
        assert text_processor.clean_text("") == ""
        assert text_processor.clean_text(None) == ""
    
    def test_preprocess_pipeline(self, text_processor):
        """Test full preprocessing pipeline."""
        text = "  This@#$ is   a test!  "
        processed = text_processor.preprocess(text)
        assert processed == "This is a test!"


class TestSemanticChunker:
    """Test SemanticChunker class."""
    
    def test_chunk_document_basic(self, semantic_chunker, sample_document):
        """Test basic document chunking."""
        chunks = semantic_chunker.chunk_document(sample_document)
        
        assert len(chunks) > 0
        assert all(chunk.document_id == sample_document.id for chunk in chunks)
        assert all(chunk.start_pos < chunk.end_pos for chunk in chunks)
    
    def test_chunk_document_empty(self, semantic_chunker):
        """Test chunking empty document."""
        empty_doc = Document(
            id="empty",
            content=" ",
            metadata={},
            created_at=datetime.now()
        )
        chunks = semantic_chunker.chunk_document(empty_doc)
        assert len(chunks) == 0
    
    def test_chunk_size_limit(self):
        """Test chunk size limit enforcement."""
        chunker = SemanticChunker(max_chunk_size=20, overlap_size=5)
        long_text = " ".join([f"Word{i}" for i in range(20)])
        doc = Document(
            id="long",
            content=long_text,
            metadata={},
            created_at=datetime.now()
        )
        
        chunks = chunker.chunk_document(doc)
        for chunk in chunks:
            assert len(chunk.content) <= 25  # Allow some flexibility
    
    def test_chunk_overlap(self):
        """Test chunk overlap functionality."""
        chunker = SemanticChunker(max_chunk_size=30, overlap_size=5)
        text = "First sentence. Second sentence. Third sentence. Fourth sentence."
        doc = Document(
            id="overlap_test",
            content=text,
            metadata={},
            created_at=datetime.now()
        )
        
        chunks = chunker.chunk_document(doc)
        if len(chunks) > 1:
            # Check that chunks have some overlap in content or structure
            assert chunks[0].end_pos > chunks[1].start_pos or len(chunks) == 1
    
    def test_generate_chunk_id(self, semantic_chunker):
        """Test chunk ID generation."""
        chunk_id = semantic_chunker._generate_chunk_id("doc123", 5)
        assert chunk_id == "doc123_chunk_5"
    
    def test_get_overlap(self, semantic_chunker):
        """Test overlap text extraction."""
        text = "word1 word2 word3 word4 word5"
        overlap = semantic_chunker._get_overlap(text)
        words = overlap.split()
        assert len(words) <= semantic_chunker.overlap_size


class TestPDFIngester:
    """Test PDFIngester class."""
    
    def test_ingest_pdf_basic(self, pdf_ingester):
        """Test basic PDF ingestion."""
        file_path = "/test/document.pdf"
        metadata = {"author": "Test Author"}
        
        document = pdf_ingester.ingest_pdf(file_path, metadata)
        
        assert document.id is not None
        assert document.content is not None
        assert document.file_path == file_path
        assert document.metadata["file_type"] == "pdf"
        assert document.metadata["author"] == "Test Author"
    
    def test_ingest_pdf_no_metadata(self, pdf_ingester):
        """Test PDF ingestion without metadata."""
        file_path = "/test/document.pdf"
        
        document = pdf_ingester.ingest_pdf(file_path)
        
        assert document.metadata["file_type"] == "pdf"
        assert document.metadata["file_path"] == file_path
    
    def test_generate_document_id(self, pdf_ingester):
        """Test document ID generation."""
        file_path1 = "/test/doc1.pdf"
        file_path2 = "/test/doc2.pdf"
        
        id1 = pdf_ingester._generate_document_id(file_path1)
        id2 = pdf_ingester._generate_document_id(file_path2)
        
        assert id1 != id2
        assert len(id1) == 16
        assert len(id2) == 16
        
        # Same path should generate same ID
        id1_again = pdf_ingester._generate_document_id(file_path1)
        assert id1 == id1_again