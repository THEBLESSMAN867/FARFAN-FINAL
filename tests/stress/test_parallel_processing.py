"""Stress tests for parallel processing capabilities."""
import pytest
import asyncio
import time
import tempfile
import os
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from unittest.mock import patch, Mock
import numpy as np
import psutil
from nlp_engine.pipeline import NLPPipeline


class TestParallelProcessingStress:
    """Stress tests for parallel processing performance."""
    
    @pytest.mark.asyncio
    async def test_concurrent_pdf_ingestion(self):
        """Test concurrent PDF ingestion performance."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.encode.return_value = np.random.random((1, 384))
            mock_st.return_value = mock_model
            
            pipeline = NLPPipeline()
            
            # Create multiple large documents for testing
            num_documents = 20
            document_contents = []
            temp_files = []
            
            for i in range(num_documents):
                # Generate substantial content
                content = " ".join([
                    f"Document {i} section {j}. This contains information about machine learning, "
                    f"artificial intelligence, natural language processing, and data science. "
                    f"The content is designed to create multiple chunks for testing concurrent processing."
                    for j in range(10)  # 10 sections per document
                ])
                document_contents.append(content)
                
                # Create temporary file
                tmp_file = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
                tmp_file.write(f"document {i}".encode())
                tmp_file.flush()
                temp_files.append(tmp_file.name)
                tmp_file.close()
            
            try:
                # Mock PDF processing
                with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader') as mock_reader:
                    def create_mock_reader(content):
                        mock_page = Mock()
                        mock_page.extract_text.return_value = content
                        
                        mock_pdf_reader = Mock()
                        mock_pdf_reader.pages = [mock_page]
                        mock_pdf_reader.metadata = {"/Title": "Test Document"}
                        return mock_pdf_reader
                    
                    mock_reader.side_effect = [
                        create_mock_reader(content) for content in document_contents
                    ]
                    
                    # Test different concurrency levels
                    for max_concurrent in [1, 2, 5, 10]:
                        # Clear pipeline for each test
                        pipeline.clear_pipeline()
                        
                        start_time = time.time()
                        memory_before = psutil.Process().memory_info().rss / 1024 / 1024
                        
                        document_ids = await pipeline.batch_ingest_pdfs(
                            temp_files, 
                            max_concurrent=max_concurrent
                        )
                        
                        ingestion_time = time.time() - start_time
                        memory_after = psutil.Process().memory_info().rss / 1024 / 1024
                        memory_growth = memory_after - memory_before
                        
                        print(f"Concurrency {max_concurrent}:")
                        print(f"  Time: {ingestion_time:.2f} seconds")
                        print(f"  Throughput: {len(document_ids) / ingestion_time:.1f} docs/sec")
                        print(f"  Memory growth: {memory_growth:.1f} MB")
                        
                        # Verify all documents were processed
                        assert len(document_ids) == num_documents
                        assert len(pipeline.documents) == num_documents
                        
                        # Higher concurrency should improve performance (up to a point)
                        if max_concurrent <= 5:
                            expected_max_time = 30 / max_concurrent  # Rough expectation
                            assert ingestion_time < expected_max_time * 2, \
                                f"Concurrency {max_concurrent} didn't improve performance"
                        
                        # Memory usage should be reasonable
                        assert memory_growth < 500, f"Excessive memory growth: {memory_growth} MB"
                        
                        # Reset mocks for next iteration
                        mock_reader.side_effect = [
                            create_mock_reader(content) for content in document_contents
                        ]
            
            finally:
                # Clean up temporary files
                for file_path in temp_files:
                    if os.path.exists(file_path):
                        os.unlink(file_path)
    
    @pytest.mark.asyncio
    async def test_concurrent_query_processing(self):
        """Test concurrent query processing performance."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.encode.return_value = np.random.random((1, 384))
            mock_st.return_value = mock_model
            
            pipeline = NLPPipeline()
            
            # Setup pipeline with documents
            num_documents = 10
            document_contents = [
                f"Document {i} contains information about machine learning, "
                f"artificial intelligence, neural networks, deep learning, "
                f"natural language processing, computer vision, and data science. "
                f"This content provides comprehensive coverage of AI topics."
                for i in range(num_documents)
            ]
            
            # Add documents to pipeline
            with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader') as mock_reader:
                for i, content in enumerate(document_contents):
                    mock_page = Mock()
                    mock_page.extract_text.return_value = content
                    
                    mock_pdf_reader = Mock()
                    mock_pdf_reader.pages = [mock_page]
                    mock_pdf_reader.metadata = {"/Title": f"Document {i}"}
                    mock_reader.return_value = mock_pdf_reader
                    
                    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
                        tmp_file.write(f"content {i}".encode())
                        tmp_file.flush()
                        
                        try:
                            await pipeline.ingest_pdf(tmp_file.name)
                        finally:
                            os.unlink(tmp_file.name)
            
            # Define test queries
            queries = [
                "machine learning algorithms",
                "artificial intelligence applications", 
                "neural network architectures",
                "deep learning techniques",
                "natural language processing",
                "computer vision systems",
                "data science methods",
                "AI research trends",
                "machine learning models",
                "intelligent systems"
            ]
            
            async def process_query(query, query_id):
                """Process a single query and measure performance."""
                start_time = time.time()
                
                query_embedding = np.random.random(384)
                with patch.object(mock_model, 'encode', return_value=np.array([query_embedding])):
                    response = await pipeline.process_query(query, top_k=5)
                
                processing_time = time.time() - start_time
                return query_id, query, processing_time, response
            
            # Test concurrent query processing
            concurrency_levels = [1, 2, 5, 10]
            
            for concurrency in concurrency_levels:
                # Create semaphore to limit concurrency
                semaphore = asyncio.Semaphore(concurrency)
                
                async def limited_process_query(query, query_id):
                    async with semaphore:
                        return await process_query(query, query_id)
                
                start_time = time.time()
                
                # Process all queries with specified concurrency
                tasks = [
                    limited_process_query(query, i) 
                    for i, query in enumerate(queries)
                ]
                
                results = await asyncio.gather(*tasks)
                
                total_time = time.time() - start_time
                processing_times = [result[2] for result in results]
                avg_processing_time = np.mean(processing_times)
                max_processing_time = np.max(processing_times)
                
                print(f"Concurrent queries (concurrency {concurrency}):")
                print(f"  Total time: {total_time:.2f} seconds")
                print(f"  Queries per second: {len(queries) / total_time:.1f}")
                print(f"  Avg query time: {avg_processing_time:.3f} seconds")
                print(f"  Max query time: {max_processing_time:.3f} seconds")
                
                # Verify all queries completed successfully
                assert len(results) == len(queries)
                for query_id, query, processing_time, response in results:
                    assert response.query == query
                    assert processing_time > 0
                    assert response.execution_time > 0
                
                # Performance assertions
                assert avg_processing_time < 1.0, f"Average query time too slow: {avg_processing_time:.3f}s"
                assert max_processing_time < 2.0, f"Maximum query time too slow: {max_processing_time:.3f}s"
                
                # Higher concurrency should improve throughput
                if concurrency > 1:
                    queries_per_second = len(queries) / total_time
                    min_expected_qps = concurrency * 0.5  # Conservative expectation
                    assert queries_per_second >= min_expected_qps, \
                        f"Concurrency {concurrency} didn't improve throughput: {queries_per_second:.1f} QPS"
    
    def test_thread_pool_processing(self):
        """Test processing with thread pools for CPU-bound tasks."""
        from nlp_engine.processing.semantic_processor import SemanticProcessor
        
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            # Mock encode to simulate processing time
            def mock_encode(texts):
                time.sleep(0.01)  # Simulate processing time
                if isinstance(texts, list):
                    return np.random.random((len(texts), 384))
                else:
                    return np.random.random((1, 384))
            
            mock_model.encode.side_effect = mock_encode
            mock_st.return_value = mock_model
            
            processor = SemanticProcessor()
            
            # Generate test texts
            num_texts = 100
            texts = [f"Test text {i} for concurrent processing evaluation" for i in range(num_texts)]
            
            def process_text_batch(batch):
                """Process a batch of texts."""
                start_time = time.time()
                embeddings = processor.model.encode(batch)
                processing_time = time.time() - start_time
                return len(batch), processing_time, embeddings.shape
            
            # Test different batch sizes and worker counts
            batch_sizes = [1, 5, 10, 20]
            worker_counts = [1, 2, 4, 8]
            
            for batch_size in batch_sizes:
                for num_workers in worker_counts:
                    # Create batches
                    batches = [
                        texts[i:i + batch_size] 
                        for i in range(0, len(texts), batch_size)
                    ]
                    
                    start_time = time.time()
                    
                    with ThreadPoolExecutor(max_workers=num_workers) as executor:
                        futures = [executor.submit(process_text_batch, batch) for batch in batches]
                        results = [future.result() for future in futures]
                    
                    total_time = time.time() - start_time
                    total_texts = sum(result[0] for result in results)
                    avg_batch_time = np.mean([result[1] for result in results])
                    
                    print(f"Batch size {batch_size}, Workers {num_workers}:")
                    print(f"  Total time: {total_time:.3f}s")
                    print(f"  Texts per second: {total_texts / total_time:.1f}")
                    print(f"  Avg batch time: {avg_batch_time:.3f}s")
                    
                    # Verify all texts were processed
                    assert total_texts == len(texts)
                    
                    # Performance should improve with more workers (up to a point)
                    texts_per_second = total_texts / total_time
                    if num_workers <= 4 and batch_size >= 5:
                        assert texts_per_second > 10, \
                            f"Low throughput: {texts_per_second:.1f} texts/sec"
    
    @pytest.mark.asyncio
    async def test_memory_pressure_handling(self):
        """Test system behavior under memory pressure."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.encode.return_value = np.random.random((1, 384))
            mock_st.return_value = mock_model
            
            pipeline = NLPPipeline()
            
            # Monitor initial memory usage
            initial_memory = psutil.Process().memory_info().rss / 1024 / 1024
            memory_measurements = [initial_memory]
            
            # Process documents in batches and monitor memory
            batch_size = 5
            num_batches = 10
            
            for batch_num in range(num_batches):
                batch_docs = []
                
                for doc_num in range(batch_size):
                    # Create large content to increase memory pressure
                    large_content = " ".join([
                        f"Batch {batch_num} document {doc_num} section {section}. "
                        f"This is substantial content designed to test memory usage patterns. "
                        f"The content includes technical terms like machine learning, neural networks, "
                        f"artificial intelligence, deep learning, natural language processing. "
                        * 20  # Repeat to make content larger
                        for section in range(5)
                    ])
                    
                    batch_docs.append(large_content)
                
                # Process batch
                with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader') as mock_reader:
                    temp_files = []
                    
                    try:
                        for doc_content in batch_docs:
                            mock_page = Mock()
                            mock_page.extract_text.return_value = doc_content
                            
                            mock_pdf_reader = Mock()
                            mock_pdf_reader.pages = [mock_page]
                            mock_pdf_reader.metadata = {"/Title": "Large Document"}
                            mock_reader.return_value = mock_pdf_reader
                            
                            tmp_file = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
                            tmp_file.write(f"large content {batch_num}".encode())
                            tmp_file.flush()
                            temp_files.append(tmp_file.name)
                            tmp_file.close()
                        
                        # Process files concurrently
                        document_ids = await pipeline.batch_ingest_pdfs(temp_files, max_concurrent=3)
                        
                        # Measure memory after processing
                        current_memory = psutil.Process().memory_info().rss / 1024 / 1024
                        memory_measurements.append(current_memory)
                        
                        memory_growth = current_memory - initial_memory
                        
                        print(f"Batch {batch_num + 1}/{num_batches}:")
                        print(f"  Documents processed: {len(document_ids)}")
                        print(f"  Current memory: {current_memory:.1f} MB")
                        print(f"  Memory growth: {memory_growth:.1f} MB")
                        print(f"  Total documents: {len(pipeline.documents)}")
                        print(f"  Total chunks: {len(pipeline.document_chunks)}")
                        
                        # Memory growth should be reasonable
                        memory_per_doc = memory_growth / len(pipeline.documents)
                        assert memory_per_doc < 20, \
                            f"Excessive memory per document: {memory_per_doc:.1f} MB"
                        
                        # System should not exceed memory limits
                        assert current_memory < 2000, \
                            f"Excessive total memory usage: {current_memory:.1f} MB"
                    
                    finally:
                        # Clean up files
                        for file_path in temp_files:
                            if os.path.exists(file_path):
                                os.unlink(file_path)
            
            # Analyze memory growth pattern
            memory_diffs = np.diff(memory_measurements)
            avg_growth_per_batch = np.mean(memory_diffs)
            
            print(f"\nMemory growth analysis:")
            print(f"  Average growth per batch: {avg_growth_per_batch:.1f} MB")
            print(f"  Total memory growth: {memory_measurements[-1] - memory_measurements[0]:.1f} MB")
            
            # Memory growth should be roughly linear
            assert avg_growth_per_batch > 0, "Memory should grow with more documents"
            assert avg_growth_per_batch < 100, f"Excessive memory growth: {avg_growth_per_batch:.1f} MB per batch"
    
    @pytest.mark.asyncio
    async def test_concurrent_pipeline_operations(self):
        """Test concurrent pipeline operations (ingestion + querying)."""
        with patch('nlp_engine.processing.semantic_processor.SentenceTransformer') as mock_st:
            mock_model = Mock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.encode.return_value = np.random.random((1, 384))
            mock_st.return_value = mock_model
            
            pipeline = NLPPipeline()
            
            # Initialize with some documents
            initial_docs = [
                "Initial document about machine learning and AI research",
                "Document on natural language processing techniques",
                "Information about computer vision and image processing"
            ]
            
            with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader') as mock_reader:
                for i, content in enumerate(initial_docs):
                    mock_page = Mock()
                    mock_page.extract_text.return_value = content
                    
                    mock_pdf_reader = Mock()
                    mock_pdf_reader.pages = [mock_page]
                    mock_pdf_reader.metadata = {"/Title": f"Initial Doc {i}"}
                    mock_reader.return_value = mock_pdf_reader
                    
                    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
                        tmp_file.write(f"initial content {i}".encode())
                        tmp_file.flush()
                        
                        try:
                            await pipeline.ingest_pdf(tmp_file.name)
                        finally:
                            os.unlink(tmp_file.name)
            
            async def continuous_querying(num_queries, query_delay=0.1):
                """Continuously query the pipeline."""
                queries = [
                    "machine learning algorithms",
                    "natural language processing",
                    "computer vision techniques",
                    "artificial intelligence applications"
                ]
                
                query_results = []
                
                for i in range(num_queries):
                    query = queries[i % len(queries)]
                    
                    query_embedding = np.random.random(384)
                    with patch.object(mock_model, 'encode', return_value=np.array([query_embedding])):
                        start_time = time.time()
                        response = await pipeline.process_query(query, top_k=3)
                        query_time = time.time() - start_time
                        
                        query_results.append((i, query, query_time, len(response.evidence_clusters)))
                    
                    await asyncio.sleep(query_delay)
                
                return query_results
            
            async def continuous_ingestion(num_docs, ingestion_delay=0.2):
                """Continuously add documents to the pipeline."""
                ingestion_results = []
                
                with patch('nlp_engine.ingestion.pdf_processor.PyPDF2.PdfReader') as mock_reader:
                    for i in range(num_docs):
                        content = f"New document {i} with content about advanced topics in AI and ML"
                        
                        mock_page = Mock()
                        mock_page.extract_text.return_value = content
                        
                        mock_pdf_reader = Mock()
                        mock_pdf_reader.pages = [mock_page]
                        mock_pdf_reader.metadata = {"/Title": f"New Doc {i}"}
                        mock_reader.return_value = mock_pdf_reader
                        
                        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
                            tmp_file.write(f"new content {i}".encode())
                            tmp_file.flush()
                            
                            try:
                                start_time = time.time()
                                doc_id = await pipeline.ingest_pdf(tmp_file.name)
                                ingestion_time = time.time() - start_time
                                
                                ingestion_results.append((i, doc_id, ingestion_time))
                            finally:
                                os.unlink(tmp_file.name)
                        
                        await asyncio.sleep(ingestion_delay)
                
                return ingestion_results
            
            # Run querying and ingestion concurrently
            start_time = time.time()
            
            query_task = asyncio.create_task(continuous_querying(20, 0.05))
            ingestion_task = asyncio.create_task(continuous_ingestion(10, 0.1))
            
            query_results, ingestion_results = await asyncio.gather(
                query_task, ingestion_task
            )
            
            total_time = time.time() - start_time
            
            print(f"Concurrent operations completed in {total_time:.2f} seconds")
            print(f"Queries processed: {len(query_results)}")
            print(f"Documents ingested: {len(ingestion_results)}")
            
            # Verify all operations completed successfully
            assert len(query_results) == 20
            assert len(ingestion_results) == 10
            
            # Check query performance wasn't significantly degraded
            query_times = [result[2] for result in query_results]
            avg_query_time = np.mean(query_times)
            max_query_time = np.max(query_times)
            
            print(f"Query performance during concurrent operations:")
            print(f"  Average query time: {avg_query_time:.3f} seconds")
            print(f"  Maximum query time: {max_query_time:.3f} seconds")
            
            assert avg_query_time < 0.5, f"Query performance degraded: {avg_query_time:.3f}s avg"
            assert max_query_time < 1.0, f"Some queries too slow: {max_query_time:.3f}s max"
            
            # Check ingestion performance
            ingestion_times = [result[2] for result in ingestion_results]
            avg_ingestion_time = np.mean(ingestion_times)
            
            print(f"Ingestion performance during concurrent operations:")
            print(f"  Average ingestion time: {avg_ingestion_time:.3f} seconds")
            
            assert avg_ingestion_time < 2.0, f"Ingestion too slow: {avg_ingestion_time:.3f}s avg"
            
            # Verify final pipeline state
            final_stats = pipeline.get_pipeline_stats()
            print(f"Final pipeline state:")
            print(f"  Total documents: {final_stats['documents_count']}")
            print(f"  Total chunks: {final_stats['chunks_count']}")
            
            assert final_stats['documents_count'] == len(initial_docs) + len(ingestion_results)
            assert final_stats['chunks_count'] > 0