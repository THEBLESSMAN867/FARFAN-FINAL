"""Unit tests for semantic processor."""
import pytest
import numpy as np
from unittest.mock import Mock, patch, AsyncMock
from nlp_engine.processing.semantic_processor import SemanticProcessor
from nlp_engine.models.document import Document, DocumentChunk


class TestSemanticProcessor:
    """Test cases for SemanticProcessor."""
    
    def test_init(self):
        """Test SemanticProcessor initialization."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_st.return_value.get_sentence_embedding_dimension.return_value = 384
            
            processor = SemanticProcessor(model_name="test-model")
            
            mock_st.assert_called_once_with("test-model")
            assert processor.embedding_dim == 384
    
    def test_init_default_model(self):
        """Test default model initialization."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_st.return_value.get_sentence_embedding_dimension.return_value = 384
            
            processor = SemanticProcessor()
            
            mock_st.assert_called_once_with("all-MiniLM-L6-v2")
    
    @pytest.mark.asyncio
    async def test_process_document_no_chunks(self):
        """Test processing document with no chunks."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer'):
            processor = SemanticProcessor()
            
            document = Document(
                id="doc-1",
                filename="test.pdf",
                content="Test content",
                file_path="/test.pdf",
                file_size=100,
                mime_type="application/pdf",
                created_at=pytest.importorskip("datetime").datetime.now(),
                chunks=[]
            )
            
            result = await processor.process_document(document)
            
            assert result == document
            assert len(result.chunks) == 0
    
    @pytest.mark.asyncio
    async def test_process_document_with_chunks(self):
        """Test processing document with chunks."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_st.return_value.get_sentence_embedding_dimension.return_value = 384
            
            processor = SemanticProcessor()
            
            # Mock the embedding generation
            mock_embeddings = np.array([[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]])
            
            with patch.object(processor, '_generate_embeddings_batch', return_value=mock_embeddings):
                chunks = [
                    DocumentChunk(
                        id="chunk-1",
                        document_id="doc-1",
                        content="First chunk content",
                        chunk_index=0,
                        start_position=0,
                        end_position=20,
                        metadata={}
                    ),
                    DocumentChunk(
                        id="chunk-2",
                        document_id="doc-1",
                        content="Second chunk content",
                        chunk_index=1,
                        start_position=20,
                        end_position=40,
                        metadata={}
                    )
                ]
                
                document = Document(
                    id="doc-1",
                    filename="test.pdf",
                    content="Test content",
                    file_path="/test.pdf",
                    file_size=100,
                    mime_type="application/pdf",
                    created_at=pytest.importorskip("datetime").datetime.now(),
                    chunks=chunks
                )
                
                result = await processor.process_document(document)
                
                assert len(result.chunks) == 2
                assert result.chunks[0].embedding == [0.1, 0.2, 0.3]
                assert result.chunks[1].embedding == [0.4, 0.5, 0.6]
    
    @pytest.mark.asyncio
    async def test_generate_embeddings_batch(self):
        """Test batch embedding generation."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]])
            mock_st.return_value = mock_model
            
            processor = SemanticProcessor()
            
            texts = ["First text", "Second text"]
            
            embeddings = await processor._generate_embeddings_batch(texts)
            
            mock_model.encode.assert_called_once_with(texts)
            assert isinstance(embeddings, np.ndarray)
            assert embeddings.shape == (2, 3)
    
    def test_compute_similarity(self):
        """Test similarity computation."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer'):
            processor = SemanticProcessor()
            
            embedding1 = [1.0, 0.0, 0.0]
            embedding2 = [0.0, 1.0, 0.0]
            
            similarity = processor.compute_similarity(embedding1, embedding2)
            
            # These vectors are orthogonal, so similarity should be 0
            assert abs(similarity) < 1e-10
    
    def test_compute_similarity_identical(self):
        """Test similarity with identical embeddings."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer'):
            processor = SemanticProcessor()
            
            embedding = [1.0, 2.0, 3.0]
            
            similarity = processor.compute_similarity(embedding, embedding)
            
            # Identical vectors should have similarity of 1
            assert abs(similarity - 1.0) < 1e-10
    
    def test_compute_similarity_zero_norm(self):
        """Test similarity with zero norm vectors."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer'):
            processor = SemanticProcessor()
            
            zero_embedding = [0.0, 0.0, 0.0]
            normal_embedding = [1.0, 2.0, 3.0]
            
            similarity = processor.compute_similarity(zero_embedding, normal_embedding)
            
            assert similarity == 0.0
    
    @pytest.mark.asyncio
    async def test_process_query(self):
        """Test query processing."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3]])
            mock_st.return_value = mock_model
            
            processor = SemanticProcessor()
            
            query = "test query"
            embedding = await processor.process_query(query)
            
            mock_model.encode.assert_called_once_with([query])
            assert embedding == [0.1, 0.2, 0.3]
    
    def test_extract_keywords(self):
        """Test keyword extraction."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer'):
            processor = SemanticProcessor()
            
            text = "Natural language processing and machine learning are important fields in artificial intelligence"
            
            keywords = processor.extract_keywords(text, max_keywords=5)
            
            assert len(keywords) <= 5
            assert all(isinstance(keyword, str) for keyword in keywords)
            assert all(len(keyword) > 2 for keyword in keywords)  # No short words
    
    def test_extract_keywords_with_stop_words(self):
        """Test keyword extraction removes stop words."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer'):
            processor = SemanticProcessor()
            
            text = "The quick brown fox jumps over the lazy dog and runs to the forest"
            
            keywords = processor.extract_keywords(text)
            
            # Stop words should be filtered out
            stop_words = {'the', 'and', 'to', 'over'}
            for keyword in keywords:
                assert keyword not in stop_words
    
    def test_extract_keywords_frequency_sorting(self):
        """Test that keywords are sorted by frequency."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer'):
            processor = SemanticProcessor()
            
            text = "machine learning machine learning artificial intelligence machine"
            
            keywords = processor.extract_keywords(text, max_keywords=3)
            
            # "machine" should be first as it appears most frequently
            assert "machine" in keywords
            assert "learning" in keywords
    
    def test_extract_keywords_empty_text(self):
        """Test keyword extraction with empty text."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer'):
            processor = SemanticProcessor()
            
            keywords = processor.extract_keywords("", max_keywords=5)
            
            assert keywords == []
    
    def test_extract_keywords_max_limit(self):
        """Test keyword extraction respects max limit."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer'):
            processor = SemanticProcessor()
            
            # Text with many unique words
            text = " ".join([f"word{i}" for i in range(20)])
            
            keywords = processor.extract_keywords(text, max_keywords=5)
            
            assert len(keywords) == 5