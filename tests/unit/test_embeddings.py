"""Unit tests for embeddings with comprehensive coverage."""

import pytest
import numpy as np
from unittest.mock import patch, MagicMock

from processing.embedding_generator import (
    EmbeddingGenerator, 
    EmbeddingConfig, 
    EmbeddingModelType,
    EmbeddingError,
    ChainIdNotFoundError,
    ChunkNodeNotFoundError,
    ModelNotSupportedError,
    BatchProcessingError
)


@pytest.fixture
def basic_config():
    """Basic embedding configuration for tests."""
    return EmbeddingConfig(
        model_type=EmbeddingModelType.SIMULATED,
        embedding_dim=128,
        batch_size=4,
        simulated_seed=42
    )


@pytest.fixture
def sentence_transformer_config():
    """Configuration for sentence transformer model."""
    return EmbeddingConfig(
        model_type=EmbeddingModelType.SENTENCE_TRANSFORMER,
        model_name="all-MiniLM-L6-v2",
        embedding_dim=384,
        batch_size=8
    )


@pytest.fixture
def embedding_generator(basic_config):
    """Basic embedding generator for tests."""
    return EmbeddingGenerator(basic_config)


@pytest.fixture
def sample_chunks():
    """Sample chunk data for testing."""
    return [
        {
            "chunk_id": "chunk_001",
            "chain_id": "chain_001", 
            "text": "This is the first chunk of text content for testing purposes.",
            "source_document_id": "doc_123",
            "source_path": "/test/doc1.pdf",
            "source_section": "introduction",
            "trace_id": "trace_001"
        },
        {
            "chunk_id": "chunk_002",
            "chain_id": "chain_001",
            "text": "This is the second chunk containing different content for validation.",
            "source_document_id": "doc_123", 
            "source_path": "/test/doc1.pdf",
            "source_section": "methodology",
            "trace_id": "trace_002"
        },
        {
            "chunk_id": "chunk_003",
            "chain_id": "chain_002",
            "text": "Third chunk with more diverse content to test embedding generation.",
            "source_document_id": "doc_124",
            "source_path": "/test/doc2.pdf",
            "source_section": "results",
            "trace_id": "trace_003"
        }
    ]


class TestEmbeddingConfig:
    """Test EmbeddingConfig dataclass."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = EmbeddingConfig()
        assert config.model_type == EmbeddingModelType.SIMULATED
        assert config.model_name == "all-MiniLM-L6-v2"
        assert config.embedding_dim == 384
        assert config.batch_size == 32
        assert config.normalize_embeddings is True
        assert config.similarity_threshold == 0.7
    
    def test_custom_config(self):
        """Test custom configuration values."""
        config = EmbeddingConfig(
            model_type=EmbeddingModelType.SENTENCE_TRANSFORMER,
            model_name="custom-model",
            embedding_dim=768,
            batch_size=16
        )
        assert config.model_type == EmbeddingModelType.SENTENCE_TRANSFORMER
        assert config.model_name == "custom-model"
        assert config.embedding_dim == 768
        assert config.batch_size == 16


class TestEmbeddingGenerator:
    """Test EmbeddingGenerator class."""
    
    def test_init_simulated_model(self, basic_config):
        """Test initialization with simulated model."""
        generator = EmbeddingGenerator(basic_config)
        assert generator.config.model_type == EmbeddingModelType.SIMULATED
        assert generator.model is None
        assert generator.config.embedding_dim == 128
    
    @patch('processing.embedding_generator.HAS_SENTENCE_TRANSFORMERS', True)
    @patch('processing.embedding_generator.SentenceTransformer')
    def test_init_sentence_transformer(self, mock_st, sentence_transformer_config):
        """Test initialization with sentence transformer."""
        mock_model = MagicMock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_st.return_value = mock_model
        
        generator = EmbeddingGenerator(sentence_transformer_config)
        assert generator.config.model_type == EmbeddingModelType.SENTENCE_TRANSFORMER
        assert generator.model is not None
        mock_st.assert_called_once()
    
    @patch('processing.embedding_generator.HAS_SENTENCE_TRANSFORMERS', False)
    def test_init_sentence_transformer_not_installed(self, sentence_transformer_config):
        """Test initialization fails when sentence-transformers not installed."""
        with pytest.raises(ModelNotSupportedError, match="sentence-transformers is required"):
            EmbeddingGenerator(sentence_transformer_config)
    
    def test_validate_chunk_structure_valid(self, embedding_generator, sample_chunks):
        """Test chunk validation with valid structure."""
        chunk = sample_chunks[0]
        # Should not raise any exception
        embedding_generator._validate_chunk_structure(chunk)
    
    def test_validate_chunk_structure_missing_chain_id(self, embedding_generator):
        """Test chunk validation with missing chain_id."""
        invalid_chunk = {
            "chunk_id": "chunk_001",
            "text": "Some text"
        }
        with pytest.raises(ChainIdNotFoundError, match="chunk missing required 'chain_id'"):
            embedding_generator._validate_chunk_structure(invalid_chunk)
    
    def test_validate_chunk_structure_missing_chunk_id(self, embedding_generator):
        """Test chunk validation with missing chunk_id."""
        invalid_chunk = {
            "chain_id": "chain_001",
            "text": "Some text"
        }
        with pytest.raises(ChunkNodeNotFoundError, match="chunk missing required fields"):
            embedding_generator._validate_chunk_structure(invalid_chunk)
    
    def test_extract_texts_valid_chunks(self, embedding_generator, sample_chunks):
        """Test text extraction from valid chunks."""
        texts = embedding_generator._extract_texts(sample_chunks)
        assert len(texts) == 3
        assert texts[0] == sample_chunks[0]["text"]
        assert texts[1] == sample_chunks[1]["text"]
        assert texts[2] == sample_chunks[2]["text"]
    
    def test_extract_texts_invalid_chunk(self, embedding_generator):
        """Test text extraction with invalid chunk."""
        invalid_chunks = [
            {"chunk_id": "chunk_001", "text": "Valid chunk"},
            {"text": "Missing chain_id"}  # Invalid chunk
        ]
        with pytest.raises(BatchProcessingError, match="Error processing chunk 1"):
            embedding_generator._extract_texts(invalid_chunks)
    
    def test_generate_simulated_embedding(self, embedding_generator):
        """Test simulated embedding generation."""
        text = "Test content for embedding"
        embedding = embedding_generator._generate_simulated_embedding(text)
        
        assert isinstance(embedding, np.ndarray)
        assert embedding.shape == (embedding_generator.config.embedding_dim,)
        assert embedding.dtype == np.float32
        
        # Test deterministic behavior
        embedding2 = embedding_generator._generate_simulated_embedding(text)
        np.testing.assert_array_equal(embedding, embedding2)
    
    def test_generate_simulated_embedding_normalized(self, embedding_generator):
        """Test that simulated embeddings are normalized."""
        text = "Test content for embedding"
        embedding = embedding_generator._generate_simulated_embedding(text)
        
        norm = np.linalg.norm(embedding)
        assert abs(norm - 1.0) < 1e-6
    
    def test_generate_embeddings_valid_chunks(self, embedding_generator, sample_chunks):
        """Test embedding generation for valid chunks."""
        results = embedding_generator.generate_embeddings(sample_chunks)
        
        assert len(results) == 3
        for i, result in enumerate(results):
            assert result["chunk_id"] == sample_chunks[i]["chunk_id"]
            assert result["chain_id"] == sample_chunks[i]["chain_id"]
            assert "embedding_id" in result
            assert isinstance(result["embedding"], list)
            assert len(result["embedding"]) == embedding_generator.config.embedding_dim
            assert result["model_type"] == EmbeddingModelType.SIMULATED.value
            assert result["normalized"] is True
    
    def test_generate_embeddings_empty_list(self, embedding_generator):
        """Test embedding generation with empty chunk list."""
        results = embedding_generator.generate_embeddings([])
        assert len(results) == 0
    
    def test_generate_embeddings_invalid_chunks(self, embedding_generator):
        """Test embedding generation with invalid chunks."""
        invalid_chunks = [
            {"chunk_id": "chunk_001", "text": "Missing chain_id"}
        ]
        with pytest.raises(BatchProcessingError):
            embedding_generator.generate_embeddings(invalid_chunks)
    
    def test_generate_query_embedding_valid(self, embedding_generator):
        """Test query embedding generation."""
        query = "test query for search"
        result = embedding_generator.generate_query_embedding(query)
        
        assert result["query"] == query
        assert "embedding_id" in result
        assert isinstance(result["embedding"], list)
        assert len(result["embedding"]) == embedding_generator.config.embedding_dim
        assert result["model_type"] == EmbeddingModelType.SIMULATED.value
        assert result["normalized"] is True
    
    def test_generate_query_embedding_empty_query(self, embedding_generator):
        """Test query embedding generation with empty query."""
        with pytest.raises(EmbeddingError, match="Cannot generate embedding for empty query"):
            embedding_generator.generate_query_embedding("")
    
    def test_generate_query_embedding_whitespace_only(self, embedding_generator):
        """Test query embedding generation with whitespace-only query."""
        with pytest.raises(EmbeddingError, match="Cannot generate embedding for empty query"):
            embedding_generator.generate_query_embedding("   ")
    
    def test_vectorized_similarity_search(self, embedding_generator):
        """Test vectorized similarity search."""
        # Create test embeddings
        query_emb = np.random.normal(0, 1, embedding_generator.config.embedding_dim)
        query_emb = query_emb / np.linalg.norm(query_emb)  # Normalize
        
        candidate_embs = []
        for i in range(5):
            emb = np.random.normal(0, 1, embedding_generator.config.embedding_dim)
            emb = emb / np.linalg.norm(emb)  # Normalize
            candidate_embs.append(emb.tolist())
        
        # Add a very similar embedding
        similar_emb = query_emb + np.random.normal(0, 0.1, embedding_generator.config.embedding_dim) * 0.1
        similar_emb = similar_emb / np.linalg.norm(similar_emb)
        candidate_embs.append(similar_emb.tolist())
        
        results = embedding_generator.vectorized_similarity_search(
            query_emb.tolist(), candidate_embs, top_k=3
        )
        
        assert len(results) <= 3
        for result in results:
            assert "index" in result
            assert "similarity_score" in result
            assert "embedding" in result
            assert 0 <= result["similarity_score"] <= 1
    
    def test_vectorized_similarity_search_empty_candidates(self, embedding_generator):
        """Test similarity search with empty candidates."""
        query_emb = np.random.normal(0, 1, embedding_generator.config.embedding_dim)
        results = embedding_generator.vectorized_similarity_search(query_emb, [], top_k=5)
        assert len(results) == 0
    
    def test_batch_similarity_search(self, embedding_generator):
        """Test batch similarity search."""
        # Create test queries and candidates
        queries = [
            {
                "embedding_id": "query_1",
                "embedding": np.random.normal(0, 1, embedding_generator.config.embedding_dim).tolist()
            },
            {
                "embedding_id": "query_2", 
                "embedding": np.random.normal(0, 1, embedding_generator.config.embedding_dim).tolist()
            }
        ]
        
        candidates = [
            {
                "embedding_id": "cand_1",
                "chunk_id": "chunk_001",
                "chain_id": "chain_001",
                "embedding": np.random.normal(0, 1, embedding_generator.config.embedding_dim).tolist()
            },
            {
                "embedding_id": "cand_2",
                "chunk_id": "chunk_002", 
                "chain_id": "chain_001",
                "embedding": np.random.normal(0, 1, embedding_generator.config.embedding_dim).tolist()
            }
        ]
        
        results = embedding_generator.batch_similarity_search(queries, candidates, top_k=2)
        
        assert len(results) == 2
        assert "query_1" in results
        assert "query_2" in results
        
        for query_id, query_results in results.items():
            for result in query_results:
                assert "candidate_id" in result
                assert "chunk_id" in result
                assert "chain_id" in result
                assert "similarity_score" in result
    
    def test_batch_similarity_search_empty_inputs(self, embedding_generator):
        """Test batch similarity search with empty inputs."""
        results = embedding_generator.batch_similarity_search([], [])
        assert results == {}
        
        queries = [{"embedding_id": "q1", "embedding": [0.1] * 128}]
        results = embedding_generator.batch_similarity_search(queries, [])
        assert results == {}
    
    @patch('processing.embedding_generator.HAS_SENTENCE_TRANSFORMERS', True)
    @patch('processing.embedding_generator.SentenceTransformer')
    def test_sentence_transformer_integration(self, mock_st, sentence_transformer_config):
        """Test integration with sentence transformer."""
        mock_model = MagicMock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_model.encode.return_value = np.random.normal(0, 1, (2, 384)).astype(np.float32)
        mock_st.return_value = mock_model
        
        generator = EmbeddingGenerator(sentence_transformer_config)
        
        chunks = [
            {"chunk_id": "c1", "chain_id": "ch1", "text": "First text"},
            {"chunk_id": "c2", "chain_id": "ch1", "text": "Second text"}
        ]
        
        results = generator.generate_embeddings(chunks)
        
        assert len(results) == 2
        mock_model.encode.assert_called_once()
        
        # Check that the model was called with correct parameters
        call_args = mock_model.encode.call_args
        assert call_args[1]["batch_size"] == sentence_transformer_config.batch_size
        assert call_args[1]["normalize_embeddings"] == sentence_transformer_config.normalize_embeddings
    
    def test_deprecated_batch_generate_embeddings(self, embedding_generator, sample_chunks):
        """Test deprecated method still works but warns."""
        with patch.object(embedding_generator.logger, 'warning') as mock_warning:
            results = embedding_generator.batch_generate_embeddings(sample_chunks)
            
            assert len(results) == 3
            mock_warning.assert_called_once_with(
                "batch_generate_embeddings is deprecated. Use generate_embeddings instead."
            )