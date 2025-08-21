"""Pytest configuration and fixtures for testing."""
from datetime import datetime

import pytest


@pytest.fixture()
def sample_pdf_content() -> str:
    """Sample PDF text content for testing."""
    return """
    This is a sample PDF document for testing purposes.
    It contains multiple paragraphs with various information.

    The document discusses natural language processing and machine learning.
    There are several key concepts covered including embeddings, vector search,
    and semantic similarity.

    Chapter 1: Introduction to NLP
    Natural language processing is a field of artificial intelligence.
    It focuses on the interaction between computers and human language.

    Chapter 2: Vector Embeddings
    Vector embeddings represent text as numerical vectors.
    These vectors capture semantic meaning and relationships.
    """


@pytest.fixture()
def sample_document(sample_pdf_content: str) -> dict:
    """Create a sample document for testing."""
    return {
        "id": "test-doc-1",
        "filename": "test.pdf",
        "content": sample_pdf_content,
        "metadata": {"source": "test", "category": "sample"},
        "created_at": datetime.now(),
        "file_path": "/test/path.txt"
    }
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
def sample_pdf_content() -> str:
    """Sample PDF text content for testing."""
    return """
    This is a sample PDF document for testing purposes.
    It contains multiple paragraphs with various information.
    
    The document discusses natural language processing and machine learning.
    There are several key concepts covered including embeddings, vector search,
    and semantic similarity.
    
    Chapter 1: Introduction to NLP
    Natural language processing is a field of artificial intelligence.
    It focuses on the interaction between computers and human language.
    
    Chapter 2: Vector Embeddings
    Vector embeddings represent text as numerical vectors.
    These vectors capture semantic meaning and relationships.
    """


@pytest.fixture
def sample_document(sample_pdf_content) -> Document:
    """Create a sample document for testing."""
    return Document(
        id="test-doc-1",
        filename="test.pdf",
        content=sample_pdf_content,
        file_path="/tmp/test.pdf",
        file_size=1024,
        mime_type="application/pdf",
        created_at=pytest.importorskip("datetime").datetime.now(),
        processed_at=pytest.importorskip("datetime").datetime.now(),
        metadata={"pages": 1, "title": "Test Document"}
    )


@pytest.fixture
def sample_chunks(sample_document):
    """Sample chunks for testing."""
    chunker = SemanticChunker(max_chunk_size=50, overlap_size=10)
    return chunker.chunk_document(sample_document)


@pytest.fixture
def sample_embeddings(sample_chunks):
    """Sample embeddings for testing."""
    generator = EmbeddingGenerator(dimensions=128)
    return generator.generate_batch_embeddings(sample_chunks)


@pytest.fixture
def sample_search_results(sample_chunks):
    """Sample search results for testing."""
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
def text_processor():
    """Text processor instance."""
    return TextProcessor()


@pytest.fixture
def semantic_chunker():
    """Semantic chunker instance."""
    return SemanticChunker(max_chunk_size=100, overlap_size=20)


@pytest.fixture
def pdf_ingester():
    """PDF ingester instance."""
    return PDFIngester()


@pytest.fixture
def embedding_generator():
    """Embedding generator instance."""
    return EmbeddingGenerator(dimensions=128)


@pytest.fixture
def vector_search():
    """Vector search instance."""
    return VectorSearch()


@pytest.fixture
def multi_criteria_scorer():
    """Multi-criteria scorer instance."""
    return MultiCriteriaScorer()


@pytest.fixture
def evidence_retriever():
    """Evidence retriever instance."""
    return EvidenceRetriever()


@pytest.fixture
def mock_pdf_content():
    """Mock PDF content for testing."""
    return "This is extracted content from a PDF file. It contains multiple paragraphs and sections."


@pytest.fixture
def large_document():
    """Large document for stress testing."""
    content = " ".join([f"This is sentence number {i}." for i in range(1000)])
    return Document(
        id="large_doc",
        content=content,
        metadata={"size": "large", "sentences": 1000},
        created_at=datetime.now()
    )

@pytest.fixture
def sample_chunks(sample_document) -> List[DocumentChunk]:
    """Create sample document chunks for testing."""
    content_parts = sample_document.content.strip().split('\n\n')
    chunks = []
    
    for i, part in enumerate(content_parts[:3]):  # Limit to 3 chunks
        if part.strip():
            chunk = DocumentChunk(
                id=f"chunk-{i}",
                document_id=sample_document.id,
                content=part.strip(),
                chunk_index=i,
                start_position=i * 100,
                end_position=(i + 1) * 100,
                metadata={"document_filename": sample_document.filename},
                embedding=np.random.random(384).tolist()  # Mock embedding
            )
            chunks.append(chunk)
    
    return chunks


@pytest.fixture
def sample_evidence() -> Evidence:
    """Create sample evidence for testing."""
    return Evidence(
        id="evidence-1",
        content="Natural language processing is a field of artificial intelligence.",
        source_document_id="test-doc-1",
        source_chunk_id="chunk-1",
        evidence_type=EvidenceType.DIRECT_QUOTE,
        confidence_score=0.85,
        relevance_score=0.92,
        start_position=150,
        end_position=220,
        context="This is context around the evidence.",
        metadata={"extraction_method": "direct"}
    )


@pytest.fixture
def mock_external_service():
    """Mock external service for testing."""
    mock = MagicMock()
    mock.process.return_value = {"status": "success"}
    return mock
def mock_pdf_file() -> Generator[str, None, None]:
    """Create a mock PDF file for testing."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
        # Create a simple PDF-like file (not a real PDF, just for path testing)
        tmp_file.write(b"%PDF-1.4\n%Mock PDF content for testing\n")
        tmp_file.flush()
        yield tmp_file.name
    
    # Cleanup
    if os.path.exists(tmp_file.name):
        os.unlink(tmp_file.name)


@pytest.fixture
async def nlp_pipeline() -> AsyncGenerator[NLPPipeline, None]:
    """Create an NLP pipeline for testing."""
    pipeline = NLPPipeline(
        embedding_model="all-MiniLM-L6-v2",
        chunk_size=500,
        overlap=50
    )
    yield pipeline
    # Cleanup
    pipeline.clear_pipeline()


@pytest.fixture
def vector_index() -> VectorSearchIndex:
    """Create a vector search index for testing."""
    return VectorSearchIndex(dimension=384)


@pytest.fixture
def mock_sentence_transformer():
    """Mock SentenceTransformer for testing."""
    with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock:
        mock_instance = Mock()
        mock_instance.get_sentence_embedding_dimension.return_value = 384
        mock_instance.encode.return_value = np.random.random((1, 384))
        mock.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def performance_test_data() -> dict:
    """Generate test data for performance/stress testing."""
    return {
        "id": "test-doc-1",
        "filename": "test.pdf",
        "content": sample_pdf_content,
        "metadata": {"source": "test", "category": "sample"},
        "created_at": datetime.now(),
        "file_path": "/test/path.txt",
    }


@pytest.fixture(scope="session")
def stress_test_config() -> dict:
    """Configuration for stress tests."""
    return {
        'max_documents': 1000,
        'max_concurrent_requests': 50,
        'test_duration_seconds': 30,
        'memory_limit_mb': 1024,
        'max_response_time_ms': 5000
    }


class MockPDFReader:
    """Mock PDF reader for testing."""
    def __init__(self, content: str, pages: int = 1):
        self.content = content
        self.pages = [MockPage(content)] * pages
        self.metadata = {"/Title": "Test Document", "/Author": "Test Author"}


class MockPage:
    """Mock PDF page for testing."""
    def __init__(self, content: str):
        self.content = content
    
    def extract_text(self) -> str:
        return self.content


@pytest.fixture
def mock_pdf_reader(sample_pdf_content):
    """Create a mock PDF reader."""
    return MockPDFReader(sample_pdf_content)
