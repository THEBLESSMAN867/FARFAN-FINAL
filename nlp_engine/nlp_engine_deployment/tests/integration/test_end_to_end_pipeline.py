<<<<<<< HEAD
"""Integration tests for end-to-end workflows."""

import pytest
from unittest.mock import patch, MagicMock

from nlp_engine.processors import PDFIngester, SemanticChunker
from nlp_engine.embeddings import EmbeddingGenerator
from nlp_engine.search import VectorSearch
from nlp_engine.scoring import MultiCriteriaScorer, EvidenceRetriever


class TestEndToEndPipeline:
    """Test complete end-to-end processing pipeline."""
    
    @pytest.fixture
    def pipeline_components(self):
        """Set up all pipeline components."""
        return {
            'ingester': PDFIngester(),
            'chunker': SemanticChunker(max_chunk_size=200, overlap_size=20),
            'embedder': EmbeddingGenerator(dimensions=128),
            'search': VectorSearch(),
            'scorer': MultiCriteriaScorer(),
            'retriever': EvidenceRetriever(evidence_threshold=0.6)
        }
    
    def test_pdf_ingestion_to_chunking(self, pipeline_components):
        """Test PDF ingestion followed by semantic chunking."""
        ingester = pipeline_components['ingester']
        chunker = pipeline_components['chunker']
        
        # Ingest document
        document = ingester.ingest_pdf("/test/sample.pdf", {"category": "test"})
        
        # Chunk document
        chunks = chunker.chunk_document(document)
        
        assert len(chunks) > 0
        assert all(chunk.document_id == document.id for chunk in chunks)
        assert all(chunk.content.strip() for chunk in chunks)  # No empty chunks
    
    def test_chunking_to_embedding_generation(self, pipeline_components, sample_document):
        """Test chunking followed by embedding generation."""
        chunker = pipeline_components['chunker']
        embedder = pipeline_components['embedder']
        
        # Chunk document
        chunks = chunker.chunk_document(sample_document)
        
        # Generate embeddings
        embeddings = embedder.generate_batch_embeddings(chunks)
        
        assert len(embeddings) == len(chunks)
        assert all(emb.chunk_id == chunks[i].id for i, emb in enumerate(embeddings))
        assert all(emb.embedding.shape == (128,) for emb in embeddings)
    
    def test_embedding_to_vector_search(self, pipeline_components, sample_document):
        """Test embedding generation followed by vector search setup."""
        chunker = pipeline_components['chunker']
        embedder = pipeline_components['embedder'] 
        search = pipeline_components['search']
        
        # Process document
        chunks = chunker.chunk_document(sample_document)
        embeddings = embedder.generate_batch_embeddings(chunks)
        
        # Add to search index
        search.add_embeddings(embeddings, chunks)
        
        # Test search functionality
        query_embedding = embedder.generate_query_embedding("test query")
        results = search.search(query_embedding, top_k=5)
        
        assert len(results) <= 5
        assert len(results) <= len(chunks)
        if results:
            assert all(result.similarity_score <= 1.0 for result in results)
    
    def test_search_to_evidence_retrieval(self, pipeline_components, sample_document):
        """Test vector search followed by evidence retrieval."""
        chunker = pipeline_components['chunker']
        embedder = pipeline_components['embedder']
        search = pipeline_components['search']
        retriever = pipeline_components['retriever']
        
        # Set up search index
        chunks = chunker.chunk_document(sample_document)
        embeddings = embedder.generate_batch_embeddings(chunks)
        search.add_embeddings(embeddings, chunks)
        
        # Perform search
        query_embedding = embedder.generate_query_embedding("document information")
        search_results = search.search(query_embedding, top_k=10)
        
        # Retrieve evidence
        evidence = retriever.retrieve_evidence(search_results, max_evidence=5)
        
        assert len(evidence) <= 5
        assert all(isinstance(ev, str) for ev in evidence)
        assert all(ev.strip() for ev in evidence)  # No empty evidence
    
    def test_evidence_to_scoring(self, pipeline_components, sample_document):
        """Test evidence retrieval followed by multi-criteria scoring."""
        chunker = pipeline_components['chunker']
        embedder = pipeline_components['embedder']
        search = pipeline_components['search']
        retriever = pipeline_components['retriever']
        scorer = pipeline_components['scorer']
        
        # Complete pipeline setup
        chunks = chunker.chunk_document(sample_document)
        embeddings = embedder.generate_batch_embeddings(chunks)
        search.add_embeddings(embeddings, chunks)
        
        # Search and retrieve evidence
        query_embedding = embedder.generate_query_embedding("test content")
        search_results = search.search(query_embedding)
        evidence = retriever.retrieve_evidence(search_results)
        
        # Score document
        score_result = scorer.score_document(
            document_id=sample_document.id,
            search_results=search_results,
            evidence=evidence
        )
        
        assert score_result.document_id == sample_document.id
        assert 0 <= score_result.total_score <= 1
        assert 0 <= score_result.confidence <= 1
        assert "relevance" in score_result.criteria_scores
        assert "completeness" in score_result.criteria_scores
        assert "accuracy" in score_result.criteria_scores
    
    def test_complete_pipeline_workflow(self, pipeline_components):
        """Test complete end-to-end workflow from PDF to scoring."""
        ingester = pipeline_components['ingester']
        chunker = pipeline_components['chunker']
        embedder = pipeline_components['embedder']
        search = pipeline_components['search']
        retriever = pipeline_components['retriever']
        scorer = pipeline_components['scorer']
        
        # Step 1: PDF Ingestion
        document = ingester.ingest_pdf(
            "/test/comprehensive_plan.pdf",
            {"category": "plan", "priority": "high"}
        )
        
        # Step 2: Semantic Chunking
        chunks = chunker.chunk_document(document)
        assert len(chunks) > 0
        
        # Step 3: Embedding Generation
        embeddings = embedder.generate_batch_embeddings(chunks)
        assert len(embeddings) == len(chunks)
        
        # Step 4: Vector Search Setup
        search.add_embeddings(embeddings, chunks)
        assert search.get_index_size() == len(chunks)
        
        # Step 5: Query Processing
        query = "comprehensive planning requirements"
        query_embedding = embedder.generate_query_embedding(query)
        search_results = search.search(query_embedding, top_k=10)
        
        # Step 6: Evidence Retrieval
        evidence = retriever.retrieve_evidence(search_results, max_evidence=5)
        
        # Step 7: Multi-Criteria Scoring
        final_score = scorer.score_document(
            document_id=document.id,
            search_results=search_results,
            evidence=evidence
        )
        
        # Validate final result
        assert final_score.document_id == document.id
        assert isinstance(final_score.total_score, float)
        assert isinstance(final_score.confidence, float)
        assert isinstance(final_score.evidence, list)
        assert isinstance(final_score.criteria_scores, dict)
    
    def test_pipeline_with_multiple_documents(self, pipeline_components):
        """Test pipeline handling multiple documents."""
        ingester = pipeline_components['ingester']
        chunker = pipeline_components['chunker'] 
        embedder = pipeline_components['embedder']
        search = pipeline_components['search']
        scorer = pipeline_components['scorer']
        retriever = pipeline_components['retriever']
        
        # Process multiple documents
        documents = []
        all_chunks = []
        
        for i in range(3):
            doc = ingester.ingest_pdf(f"/test/doc_{i}.pdf", {"doc_num": i})
            documents.append(doc)
            
            chunks = chunker.chunk_document(doc)
            all_chunks.extend(chunks)
        
        # Generate embeddings for all chunks
        embeddings = embedder.generate_batch_embeddings(all_chunks)
        search.add_embeddings(embeddings, all_chunks)
        
        # Test search across all documents
        query_embedding = embedder.generate_query_embedding("test query")
        search_results = search.search(query_embedding, top_k=15)
        
        # Should get results from multiple documents
        document_ids = {result.document_id for result in search_results}
        assert len(document_ids) >= 1  # At least one document represented
        
        # Score each document individually
        scores = []
        for doc in documents:
            doc_results = [r for r in search_results if r.document_id == doc.id]
            if doc_results:
                evidence = retriever.retrieve_evidence(doc_results)
                score = scorer.score_document(doc.id, doc_results, evidence)
                scores.append(score)
        
        assert len(scores) > 0
        assert all(0 <= score.total_score <= 1 for score in scores)
    
    def test_pipeline_error_handling(self, pipeline_components):
        """Test pipeline handles errors gracefully."""
        ingester = pipeline_components['ingester']
        chunker = pipeline_components['chunker']
        embedder = pipeline_components['embedder']
        
        # Test with problematic document
        doc = ingester.ingest_pdf("/test/empty.pdf")
        
        # Even with minimal content, pipeline should handle gracefully
        chunks = chunker.chunk_document(doc)
        
        if chunks:
            embeddings = embedder.generate_batch_embeddings(chunks)
            assert len(embeddings) == len(chunks)
        else:
            # Empty document should produce empty chunks
            assert len(chunks) == 0
    
    def test_pipeline_data_consistency(self, pipeline_components, sample_document):
        """Test data consistency throughout pipeline."""
        chunker = pipeline_components['chunker']
        embedder = pipeline_components['embedder']
        search = pipeline_components['search']
        
        # Process document
        chunks = chunker.chunk_document(sample_document)
        embeddings = embedder.generate_batch_embeddings(chunks)
        search.add_embeddings(embeddings, chunks)
        
        # Verify data consistency
        for i, chunk in enumerate(chunks):
            embedding = embeddings[i]
            
            # Check chunk-embedding correspondence
            assert embedding.chunk_id == chunk.id
            
            # Check search index consistency
            assert chunk.id in search.chunks
            assert chunk.id in search.embeddings
            
            indexed_chunk = search.chunks[chunk.id]
            assert indexed_chunk.content == chunk.content
            assert indexed_chunk.document_id == chunk.document_id
=======
"""Integration tests for end-to-end NLP pipeline."""
import pytest
import tempfile
import os
from unittest.mock import patch, Mock, MagicMock
import numpy as np
from nlp_engine.pipeline import NLPPipeline
from nlp_engine.models.document import Document, DocumentChunk
from nlp_engine.models.evidence import EvidenceResponse


class TestEndToEndPipeline:
    """Integration tests for the complete NLP pipeline."""
    
    @pytest.mark.asyncio
    async def test_complete_pipeline_flow(self):
        """Test the complete flow from PDF ingestion to evidence generation."""
        # Mock the sentence transformer to avoid downloading models
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            # Mock encode method to return consistent embeddings
            mock_model.encode.return_value = np.random.random((1, 384))
            mock_st.return_value = mock_model
            
            pipeline = NLPPipeline(chunk_size=200, overlap=50)
            
            # Create a mock PDF file
            mock_content = """
            Chapter 1: Introduction to Machine Learning
            
            Machine learning is a subset of artificial intelligence that focuses on the use of data and algorithms to imitate the way that humans learn, gradually improving its accuracy.
            
            Machine learning algorithms build a model based on training data in order to make predictions or decisions without being explicitly programmed to do so. Machine learning algorithms are used in a wide variety of applications, such as in medicine, email filtering, speech recognition, and computer vision.
            
            Chapter 2: Types of Machine Learning
            
            There are several types of machine learning approaches. Supervised learning uses labeled training data to learn a mapping function. Unsupervised learning finds patterns in data without labeled examples.
            
            Reinforcement learning involves an agent learning to make decisions by interacting with an environment and receiving rewards or penalties.
            """
            
            # Mock PDF processing
            with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader') as mock_reader:
                mock_page = Mock()
                mock_page.extract_text.return_value = mock_content
                
                mock_pdf_reader = Mock()
                mock_pdf_reader.pages = [mock_page]
                mock_pdf_reader.metadata = {
                    "/Title": "Machine Learning Guide",
                    "/Author": "Test Author"
                }
                mock_reader.return_value = mock_pdf_reader
                
                # Create temporary file
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
                    tmp_file.write(b"mock pdf content")
                    tmp_file.flush()
                    
                    try:
                        # Step 1: Ingest PDF
                        document_id = await pipeline.ingest_pdf(tmp_file.name)
                        
                        assert document_id is not None
                        assert len(document_id) > 0
                        assert document_id in pipeline.documents
                        
                        # Verify document was processed
                        document = pipeline.documents[document_id]
                        assert isinstance(document, Document)
                        assert document.filename == os.path.basename(tmp_file.name)
                        assert len(document.chunks) > 0
                        
                        # Verify chunks have embeddings
                        for chunk in document.chunks:
                            assert chunk.embedding is not None
                            assert len(chunk.embedding) == 384
                        
                        # Step 2: Process query and get evidence
                        query = "What is machine learning?"
                        
                        # Mock the model encode for query processing
                        query_embedding = np.random.random(384)
                        with patch.object(mock_model, 'encode', return_value=np.array([query_embedding])):
                            evidence_response = await pipeline.process_query(query, top_k=5)
                        
                        # Verify evidence response
                        assert isinstance(evidence_response, EvidenceResponse)
                        assert evidence_response.query == query
                        assert evidence_response.execution_time > 0
                        assert 'pipeline_execution_time' in evidence_response.metadata
                        assert 'documents_in_index' in evidence_response.metadata
                        assert 'chunks_in_index' in evidence_response.metadata
                        
                        # Verify pipeline stats
                        stats = pipeline.get_pipeline_stats()
                        assert stats['documents_count'] == 1
                        assert stats['chunks_count'] > 0
                        assert 'index_stats' in stats
                        assert 'embedding_dimension' in stats
                        
                    finally:
                        os.unlink(tmp_file.name)
    
    @pytest.mark.asyncio
    async def test_multiple_document_processing(self):
        """Test processing multiple documents through the pipeline."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.encode.return_value = np.random.random((1, 384))
            mock_st.return_value = mock_model
            
            pipeline = NLPPipeline()
            
            # Create multiple mock documents
            documents_content = [
                "Document 1: Natural language processing is a field of artificial intelligence.",
                "Document 2: Computer vision enables machines to interpret visual information.",
                "Document 3: Deep learning uses neural networks with multiple layers."
            ]
            
            document_ids = []
            
            for i, content in enumerate(documents_content):
                with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader') as mock_reader:
                    mock_page = Mock()
                    mock_page.extract_text.return_value = content
                    
                    mock_pdf_reader = Mock()
                    mock_pdf_reader.pages = [mock_page]
                    mock_pdf_reader.metadata = {"/Title": f"Document {i+1}"}
                    mock_reader.return_value = mock_pdf_reader
                    
                    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
                        tmp_file.write(f"mock content {i}".encode())
                        tmp_file.flush()
                        
                        try:
                            document_id = await pipeline.ingest_pdf(tmp_file.name)
                            document_ids.append(document_id)
                        finally:
                            os.unlink(tmp_file.name)
            
            # Verify all documents were processed
            assert len(document_ids) == 3
            assert len(pipeline.documents) == 3
            
            # Test querying across all documents
            query = "artificial intelligence"
            query_embedding = np.random.random(384)
            
            with patch.object(mock_model, 'encode', return_value=np.array([query_embedding])):
                evidence_response = await pipeline.process_query(query, top_k=10)
            
            assert isinstance(evidence_response, EvidenceResponse)
            assert evidence_response.metadata['documents_in_index'] == 3
    
    @pytest.mark.asyncio
    async def test_batch_ingestion(self):
        """Test batch ingestion of multiple PDFs."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.encode.return_value = np.random.random((1, 384))
            mock_st.return_value = mock_model
            
            pipeline = NLPPipeline()
            
            # Create multiple temporary files
            temp_files = []
            contents = [
                "Content about machine learning and AI research",
                "Information on neural networks and deep learning",
                "Data science and statistical modeling techniques"
            ]
            
            try:
                for i, content in enumerate(contents):
                    tmp_file = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
                    tmp_file.write(f"mock content {i}".encode())
                    tmp_file.flush()
                    temp_files.append(tmp_file.name)
                    tmp_file.close()
                
                # Mock PDF processing for all files
                with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader') as mock_reader:
                    def create_mock_reader(content):
                        mock_page = Mock()
                        mock_page.extract_text.return_value = content
                        
                        mock_pdf_reader = Mock()
                        mock_pdf_reader.pages = [mock_page]
                        mock_pdf_reader.metadata = {"/Title": "Test Document"}
                        return mock_pdf_reader
                    
                    mock_reader.side_effect = [create_mock_reader(content) for content in contents]
                    
                    # Perform batch ingestion
                    document_ids = await pipeline.batch_ingest_pdfs(temp_files, max_concurrent=2)
                    
                    # Verify results
                    assert len(document_ids) == 3
                    assert all(isinstance(doc_id, str) for doc_id in document_ids)
                    assert len(pipeline.documents) == 3
                    
                    # Verify all documents have chunks and embeddings
                    for doc_id in document_ids:
                        document = pipeline.documents[doc_id]
                        assert len(document.chunks) > 0
                        for chunk in document.chunks:
                            assert chunk.embedding is not None
                
            finally:
                # Clean up temporary files
                for file_path in temp_files:
                    if os.path.exists(file_path):
                        os.unlink(file_path)
    
    @pytest.mark.asyncio
    async def test_pipeline_persistence(self):
        """Test saving and loading pipeline state."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.encode.return_value = np.random.random((1, 384))
            mock_st.return_value = mock_model
            
            pipeline = NLPPipeline()
            
            # Add some content to the pipeline
            content = "Test content for persistence testing"
            
            with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader') as mock_reader:
                mock_page = Mock()
                mock_page.extract_text.return_value = content
                
                mock_pdf_reader = Mock()
                mock_pdf_reader.pages = [mock_page]
                mock_pdf_reader.metadata = {"/Title": "Test Document"}
                mock_reader.return_value = mock_pdf_reader
                
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
                    tmp_file.write(b"mock content")
                    tmp_file.flush()
                    
                    try:
                        document_id = await pipeline.ingest_pdf(tmp_file.name)
                        
                        # Save the pipeline state
                        with tempfile.TemporaryDirectory() as temp_dir:
                            index_path = os.path.join(temp_dir, "test_index")
                            
                            # Mock FAISS save/load operations
                            with patch('faiss.write_index') as mock_write, \
                                 patch('faiss.read_index') as mock_read, \
                                 patch('builtins.open', create=True) as mock_open:
                                
                                await pipeline.save_index(index_path)
                                mock_write.assert_called_once()
                                
                                # Create new pipeline and load
                                new_pipeline = NLPPipeline()
                                
                                # Mock the loaded index
                                mock_index = Mock()
                                mock_index.ntotal = 1
                                mock_read.return_value = mock_index
                                
                                await new_pipeline.load_index(index_path)
                                mock_read.assert_called_once()
                                
                                # Verify some state was restored
                                assert len(new_pipeline.document_chunks) > 0
                    
                    finally:
                        os.unlink(tmp_file.name)
    
    @pytest.mark.asyncio
    async def test_pipeline_error_handling(self):
        """Test pipeline error handling and recovery."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_st.return_value = mock_model
            
            pipeline = NLPPipeline()
            
            # Test handling of non-existent file
            with pytest.raises(FileNotFoundError):
                await pipeline.ingest_pdf("/nonexistent/file.pdf")
            
            # Test handling of empty query
            query_embedding = np.random.random(384)
            with patch.object(mock_model, 'encode', return_value=np.array([query_embedding])):
                response = await pipeline.process_query("", top_k=5)
                assert isinstance(response, EvidenceResponse)
                assert response.query == ""
    
    @pytest.mark.asyncio
    async def test_pipeline_scaling(self):
        """Test pipeline performance with multiple documents and queries."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.encode.return_value = np.random.random((1, 384))
            mock_st.return_value = mock_model
            
            pipeline = NLPPipeline(chunk_size=100, overlap=20)
            
            # Create larger content to test chunking
            large_content = " ".join([f"Sentence {i} about machine learning and artificial intelligence." for i in range(50)])
            
            with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader') as mock_reader:
                mock_page = Mock()
                mock_page.extract_text.return_value = large_content
                
                mock_pdf_reader = Mock()
                mock_pdf_reader.pages = [mock_page]
                mock_pdf_reader.metadata = {"/Title": "Large Document"}
                mock_reader.return_value = mock_pdf_reader
                
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
                    tmp_file.write(b"large mock content")
                    tmp_file.flush()
                    
                    try:
                        document_id = await pipeline.ingest_pdf(tmp_file.name)
                        
                        document = pipeline.documents[document_id]
                        # Should create multiple chunks
                        assert len(document.chunks) > 5
                        
                        # Test multiple queries
                        queries = [
                            "machine learning",
                            "artificial intelligence", 
                            "neural networks",
                            "data science"
                        ]
                        
                        query_embedding = np.random.random(384)
                        with patch.object(mock_model, 'encode', return_value=np.array([query_embedding])):
                            for query in queries:
                                response = await pipeline.process_query(query, top_k=10)
                                assert isinstance(response, EvidenceResponse)
                                assert response.execution_time > 0
                        
                        # Verify pipeline stats
                        stats = pipeline.get_pipeline_stats()
                        assert stats['chunks_count'] > 5
                        assert stats['index_stats']['total_vectors'] > 5
                    
                    finally:
                        os.unlink(tmp_file.name)
    
    @pytest.mark.asyncio
    async def test_pipeline_clear(self):
        """Test pipeline clearing functionality."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.encode.return_value = np.random.random((1, 384))
            mock_st.return_value = mock_model
            
            pipeline = NLPPipeline()
            
            # Add content to pipeline
            with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader') as mock_reader:
                mock_page = Mock()
                mock_page.extract_text.return_value = "Test content"
                
                mock_pdf_reader = Mock()
                mock_pdf_reader.pages = [mock_page]
                mock_pdf_reader.metadata = {"/Title": "Test"}
                mock_reader.return_value = mock_pdf_reader
                
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
                    tmp_file.write(b"mock content")
                    tmp_file.flush()
                    
                    try:
                        await pipeline.ingest_pdf(tmp_file.name)
                        
                        # Verify content exists
                        assert len(pipeline.documents) > 0
                        assert len(pipeline.document_chunks) > 0
                        
                        stats_before = pipeline.get_pipeline_stats()
                        assert stats_before['documents_count'] > 0
                        assert stats_before['chunks_count'] > 0
                        
                        # Clear pipeline
                        pipeline.clear_pipeline()
                        
                        # Verify everything is cleared
                        assert len(pipeline.documents) == 0
                        assert len(pipeline.document_chunks) == 0
                        
                        stats_after = pipeline.get_pipeline_stats()
                        assert stats_after['documents_count'] == 0
                        assert stats_after['chunks_count'] == 0
                        
                    finally:
                        os.unlink(tmp_file.name)
>>>>>>> d40416cb (Create comprehensive test suites for nlp_engine modules with unit, integration, and stress tests)
