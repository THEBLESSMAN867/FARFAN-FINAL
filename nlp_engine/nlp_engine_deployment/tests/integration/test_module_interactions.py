"""Integration tests for module interactions and data flow."""

import pytest
import numpy as np
from unittest.mock import Mock, patch

from nlp_engine.data_models import Document, Chunk
from nlp_engine.processors import TextProcessor, SemanticChunker
from nlp_engine.embeddings import EmbeddingGenerator
from nlp_engine.search import VectorSearch
from nlp_engine.scoring import MultiCriteriaScorer, EvidenceRetriever


class TestModuleInteractions:
    """Test interactions between different modules."""
    
    def test_processor_to_embedder_data_flow(self):
        """Test data flow from processors to embedding generator."""
        processor = TextProcessor()
        chunker = SemanticChunker(max_chunk_size=100)
        embedder = EmbeddingGenerator(dimensions=64)
        
        # Create test document
        raw_text = "  This@#$ is   raw text!   It needs   processing.  "
        processed_text = processor.preprocess(raw_text)
        
        from nlp_engine.data_models import Document
        from datetime import datetime
        
        document = Document(
            id="test_doc",
            content=processed_text,
            metadata={"processed": True},
            created_at=datetime.now()
        )
        
        # Chunk processed document
        chunks = chunker.chunk_document(document)
        assert len(chunks) > 0
        
        # Generate embeddings from chunks
        embeddings = embedder.generate_batch_embeddings(chunks)
        
        # Verify data integrity through pipeline
        assert len(embeddings) == len(chunks)
        for i, embedding in enumerate(embeddings):
            assert embedding.chunk_id == chunks[i].id
            assert embedding.embedding.shape == (64,)
    
    def test_embedder_to_search_integration(self):
        """Test integration between embedding generator and vector search."""
        embedder = EmbeddingGenerator(dimensions=128)
        search = VectorSearch()
        
        # Create test chunks
        chunks = [
            Chunk(
                id=f"chunk_{i}",
                document_id="doc1",
                content=f"This is test content for chunk {i}",
                start_pos=i*20,
                end_pos=(i+1)*20,
                metadata={"index": i}
            ) for i in range(5)
        ]
        
        # Generate embeddings
        embeddings = embedder.generate_batch_embeddings(chunks)
        
        # Add to search index
        search.add_embeddings(embeddings, chunks)
        
        # Test search functionality
        query = "test content chunk"
        query_embedding = embedder.generate_query_embedding(query)
        results = search.search(query_embedding, top_k=3)
        
        # Verify search results maintain data relationships
        assert len(results) <= 3
        for result in results:
            # Check that result chunk exists in original chunks
            original_chunk = next(c for c in chunks if c.id == result.chunk_id)
            assert original_chunk.content == result.content
            assert original_chunk.document_id == result.document_id
    
    def test_search_to_scoring_integration(self):
        """Test integration between search and scoring components."""
        search = VectorSearch()
        scorer = MultiCriteriaScorer()
        retriever = EvidenceRetriever(evidence_threshold=0.5)
        
        # Set up search with mock data
        from nlp_engine.data_models import SearchResult
        
        search_results = [
            SearchResult(
                chunk_id=f"chunk_{i}",
                document_id="doc1",
                content=f"High quality content piece {i} with relevant information",
                similarity_score=0.9 - i * 0.1,
                metadata={"quality": "high"}
            ) for i in range(4)
        ]
        
        # Retrieve evidence
        evidence = retriever.retrieve_evidence(search_results, max_evidence=3)
        
        # Score document
        score_result = scorer.score_document(
            document_id="doc1",
            search_results=search_results,
            evidence=evidence
        )
        
        # Verify scoring uses search and evidence data correctly
        assert score_result.document_id == "doc1"
        assert len(score_result.evidence) == len(evidence)
        assert score_result.total_score > 0  # Should have positive score with good results
        
        # Check that criteria scores are influenced by search results
        assert score_result.criteria_scores["relevance"] > 0.5  # High similarity scores
    
    def test_cross_module_error_propagation(self):
        """Test error handling across module boundaries."""
        chunker = SemanticChunker()
        embedder = EmbeddingGenerator()
        search = VectorSearch()
        
        # Test with invalid chunk
        invalid_chunk = Chunk(
            id="invalid",
            document_id="doc1",
            content="",  # Empty content
            start_pos=0,
            end_pos=0,
            metadata={}
        )
        
        # Embedding generator should handle error
        with pytest.raises(ValueError):
            embedder.generate_embedding(invalid_chunk)
        
        # Test search with mismatched data
        valid_chunk = Chunk(
            id="valid",
            document_id="doc1", 
            content="Valid content",
            start_pos=0,
            end_pos=13,
            metadata={}
        )
        
        valid_embedding = embedder.generate_embedding(valid_chunk)
        
        # Mismatched chunk ID should raise error
        mismatched_chunk = Chunk(
            id="different_id",
            document_id="doc1",
            content="Valid content",
            start_pos=0,
            end_pos=13,
            metadata={}
        )
        
        with pytest.raises(ValueError):
            search.add_embeddings([valid_embedding], [mismatched_chunk])
    
    def test_data_type_compatibility(self):
        """Test data type compatibility across modules."""
        embedder = EmbeddingGenerator(dimensions=256)
        search = VectorSearch()
        
        # Test numpy array handling
        chunk = Chunk(
            id="test_chunk",
            document_id="doc1",
            content="Test content for compatibility",
            start_pos=0,
            end_pos=27,
            metadata={}
        )
        
        embedding_result = embedder.generate_embedding(chunk)
        
        # Verify numpy array properties
        assert isinstance(embedding_result.embedding, np.ndarray)
        assert embedding_result.embedding.dtype == np.float32
        
        # Test search compatibility
        search.add_embeddings([embedding_result], [chunk])
        
        query_embedding = embedder.generate_query_embedding("test query")
        results = search.search(query_embedding)
        
        # Verify similarity scores are proper floats
        for result in results:
            assert isinstance(result.similarity_score, float)
            assert 0 <= result.similarity_score <= 1
    
    def test_metadata_preservation(self):
        """Test metadata preservation across module boundaries."""
        chunker = SemanticChunker()
        embedder = EmbeddingGenerator()
        search = VectorSearch()
        scorer = MultiCriteriaScorer()
        
        # Create document with rich metadata
        from datetime import datetime
        
        document = Document(
            id="metadata_test",
            content="This document has extensive metadata that should be preserved",
            metadata={
                "author": "Test Author",
                "category": "integration_test", 
                "priority": 9,
                "tags": ["test", "metadata", "preservation"]
            },
            created_at=datetime.now(),
            file_path="/test/metadata.pdf"
        )
        
        # Process through pipeline
        chunks = chunker.chunk_document(document)
        embeddings = embedder.generate_batch_embeddings(chunks)
        search.add_embeddings(embeddings, chunks)
        
        # Perform search
        query_embedding = embedder.generate_query_embedding("document metadata")
        results = search.search(query_embedding)
        
        # Verify metadata preservation in search results
        if results:
            result = results[0]
            original_chunk = chunks[0]  # Assuming first chunk matches first result
            
            # Check that chunk metadata is preserved
            assert "sentence_count" in result.metadata  # Added by chunker
        
        # Score document (metadata should flow through to final result)
        evidence = [result.content for result in results[:3]]
        score_result = scorer.score_document(document.id, results, evidence)
        
        assert score_result.document_id == document.id
    
    def test_concurrent_module_operations(self):
        """Test modules handle concurrent operations correctly."""
        import threading
        import time
        
        embedder = EmbeddingGenerator(dimensions=64)
        search = VectorSearch()
        
        # Prepare test data
        chunks = [
            Chunk(
                id=f"concurrent_chunk_{i}",
                document_id="concurrent_doc",
                content=f"Concurrent test content {i}",
                start_pos=i*20,
                end_pos=(i+1)*20,
                metadata={"thread": i % 3}
            ) for i in range(10)
        ]
        
        embeddings = embedder.generate_batch_embeddings(chunks)
        search.add_embeddings(embeddings, chunks)
        
        # Concurrent search operations
        search_results = []
        errors = []
        
        def search_operation(query_num):
            try:
                query = f"concurrent test {query_num}"
                query_embedding = embedder.generate_query_embedding(query)
                results = search.search(query_embedding, top_k=3)
                search_results.append((query_num, results))
            except Exception as e:
                errors.append((query_num, e))
        
        # Run concurrent searches
        threads = []
        for i in range(5):
            thread = threading.Thread(target=search_operation, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        # Verify no errors and consistent results
        assert len(errors) == 0, f"Concurrent operations failed: {errors}"
        assert len(search_results) == 5
        
        # All searches should return valid results
        for query_num, results in search_results:
            assert len(results) <= 3
            for result in results:
                assert 0 <= result.similarity_score <= 1
    
    def test_memory_efficiency_across_modules(self):
        """Test memory efficiency in module interactions."""
        import gc
        import sys
        
        # Get initial memory baseline
        gc.collect()
        initial_objects = len(gc.get_objects())
        
        # Create and process large dataset
        embedder = EmbeddingGenerator(dimensions=128)
        search = VectorSearch()
        
        # Create many chunks
        large_chunks = [
            Chunk(
                id=f"memory_chunk_{i}",
                document_id=f"memory_doc_{i//10}",
                content=f"Memory test content for chunk {i} " * 10,
                start_pos=0,
                end_pos=100,
                metadata={"index": i}
            ) for i in range(100)
        ]
        
        # Process in batches to test memory management
        batch_size = 20
        for i in range(0, len(large_chunks), batch_size):
            batch = large_chunks[i:i+batch_size]
            embeddings = embedder.generate_batch_embeddings(batch)
            search.add_embeddings(embeddings, batch)
        
        # Perform searches
        for i in range(10):
            query_embedding = embedder.generate_query_embedding(f"memory test {i}")
            results = search.search(query_embedding, top_k=5)
            assert len(results) <= 5
        
        # Clean up and check memory
        search.clear_index()
        del large_chunks, embeddings, results
        gc.collect()
        
        # Memory should not have grown excessively
        final_objects = len(gc.get_objects())
        object_growth = final_objects - initial_objects
        
        # Allow some growth but not excessive
        assert object_growth < 1000, f"Excessive memory growth: {object_growth} objects"