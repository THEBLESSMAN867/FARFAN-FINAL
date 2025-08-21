"""Pytest configuration and fixtures for NLP Engine tests."""
import pytest
import asyncio
import tempfile
import os
from typing import List, Generator, AsyncGenerator
from unittest.mock import Mock, patch
import numpy as np

from nlp_engine.models.document import Document, DocumentChunk
from nlp_engine.models.evidence import Evidence, EvidenceType
from nlp_engine.pipeline import NLPPipeline
from nlp_engine.processing.vector_search import VectorSearchIndex


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def temp_directory():
    """Create a temporary directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def sample_document():
    """Sample document for testing."""
    from datetime import datetime
    return Document(
        id="test-doc-1",
        title="Test Document",
        content="This is a test document with sample content for testing purposes.",
        source="test_source",
        document_type="text",
        processed_at=datetime.now(),
        metadata={"pages": 1, "title": "Test Document"}
    )


@pytest.fixture
def sample_chunks(sample_document):
    """Sample chunks for testing."""
    from nlp_engine.processing.semantic_processor import SemanticChunker
    chunker = SemanticChunker(max_chunk_size=50, overlap_size=10)
    return chunker.chunk_document(sample_document)


@pytest.fixture
def sample_embeddings(sample_chunks):
    """Sample embeddings for testing."""
    from nlp_engine.processing.vector_search import EmbeddingGenerator
    generator = EmbeddingGenerator(dimensions=128)
    return generator.generate_batch_embeddings(sample_chunks)


@pytest.fixture
def sample_search_results(sample_chunks):
    """Sample search results for testing."""
    from nlp_engine.models.document import SearchResult
    return [
        SearchResult(
            chunk_id=chunk.id,
            document_id=chunk.document_id,
            content=chunk.content,
            similarity_score=0.9 - i * 0.1,
            metadata=chunk.metadata
        )
        for i, chunk in enumerate(sample_chunks[:3])
    ]


@pytest.fixture
def mock_vector_index():
    """Mock vector search index for testing."""
    mock_index = Mock(spec=VectorSearchIndex)
    mock_index.search.return_value = []
    mock_index.add_documents.return_value = True
    mock_index.delete_document.return_value = True
    return mock_index


@pytest.fixture
def sample_evidence():
    """Sample evidence for testing."""
    return Evidence(
        id="evidence-1",
        document_id="test-doc-1",
        content="Sample evidence content",
        evidence_type=EvidenceType.DIRECT,
        confidence_score=0.85,
        source_location="page 1, paragraph 2",
        metadata={"extraction_method": "test"}
    )


@pytest.fixture
def nlp_pipeline_config():
    """Configuration for NLP pipeline testing."""
    return {
        "embedding_model": "test-model",
        "max_chunk_size": 512,
        "overlap_size": 50,
        "similarity_threshold": 0.7,
        "enable_semantic_search": True,
        "enable_evidence_extraction": True
    }


@pytest.fixture
def mock_nlp_pipeline(nlp_pipeline_config):
    """Mock NLP pipeline for testing."""
    pipeline = Mock(spec=NLPPipeline)
    pipeline.config = nlp_pipeline_config
    pipeline.process_document.return_value = []
    pipeline.search.return_value = []
    return pipeline


@pytest.fixture(scope="session")
def test_data_directory():
    """Directory containing test data files."""
    current_dir = os.path.dirname(__file__)
    test_data_dir = os.path.join(current_dir, "test_data")
    if not os.path.exists(test_data_dir):
        os.makedirs(test_data_dir)
    return test_data_dir


@pytest.fixture
def sample_pdf_path(test_data_directory):
    """Path to a sample PDF file for testing."""
    pdf_path = os.path.join(test_data_directory, "sample.pdf")
    if not os.path.exists(pdf_path):
        # Create a minimal PDF for testing
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter
        
        c = canvas.Canvas(pdf_path, pagesize=letter)
        c.drawString(100, 750, "This is a test PDF document")
        c.drawString(100, 700, "Used for NLP engine testing")
        c.save()
    
    return pdf_path


@pytest.fixture
def performance_test_documents():
    """Large set of documents for performance testing."""
    documents = []
    for i in range(100):
        doc = Document(
            id=f"perf-doc-{i}",
            title=f"Performance Test Document {i}",
            content=f"This is performance test document {i} " * 50,
            source="performance_test",
            document_type="text",
            metadata={"test_index": i}
        )
        documents.append(doc)
    return documents


@pytest.fixture
def large_embedding_vectors():
    """Large set of embedding vectors for stress testing."""
    return np.random.rand(1000, 384).astype(np.float32)


@pytest.fixture(autouse=True)
def cleanup_test_artifacts():
    """Cleanup test artifacts after each test."""
    yield
    # Cleanup logic here if needed
    pass


@pytest.mark.slow
def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "unit: marks tests as unit tests"
    )