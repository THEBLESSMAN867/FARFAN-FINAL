"""Stress tests for vector search performance."""
import pytest
import time
import numpy as np
import psutil
import gc
from concurrent.futures import ThreadPoolExecutor, as_completed
from nlp_engine.processing.vector_search import VectorSearchIndex
from nlp_engine.models.document import DocumentChunk


class TestVectorSearchStress:
    """Stress tests for vector search index performance."""
    
    def test_large_index_creation(self):
        """Test creating and populating a large vector index."""
        index = VectorSearchIndex(dimension=384)
        
        # Generate large number of chunks
        num_chunks = 10000
        chunks = []
        
        start_time = time.time()
        memory_before = psutil.Process().memory_info().rss / 1024 / 1024  # MB
        
        for i in range(num_chunks):
            chunk = DocumentChunk(
                id=f"chunk-{i}",
                document_id=f"doc-{i // 100}",  # 100 chunks per document
                content=f"This is chunk {i} with content about topic {i % 10}",
                chunk_index=i % 100,
                start_position=i * 100,
                end_position=(i + 1) * 100,
                metadata={"batch": i // 1000},
                embedding=np.random.random(384).tolist()
            )
            chunks.append(chunk)
            
            # Add in batches to monitor memory usage
            if len(chunks) == 1000:
                index.add_chunks(chunks)
                chunks = []
                
                # Monitor memory growth
                memory_current = psutil.Process().memory_info().rss / 1024 / 1024
                memory_growth = memory_current - memory_before
                print(f"Added {i+1} chunks, memory growth: {memory_growth:.1f} MB")
                
                # Ensure memory growth is reasonable (less than 200MB per 1000 chunks)
                assert memory_growth < 200, f"Excessive memory growth: {memory_growth} MB"
        
        # Add remaining chunks
        if chunks:
            index.add_chunks(chunks)
        
        creation_time = time.time() - start_time
        memory_after = psutil.Process().memory_info().rss / 1024 / 1024
        total_memory_growth = memory_after - memory_before
        
        # Verify index was created successfully
        assert index.index.ntotal == num_chunks
        assert len(index.chunk_metadata) == num_chunks
        assert len(index.chunk_ids) == num_chunks
        
        # Performance assertions
        assert creation_time < 60, f"Index creation took too long: {creation_time} seconds"
        assert total_memory_growth < 2000, f"Excessive memory usage: {total_memory_growth} MB"
        
        print(f"Created index with {num_chunks} vectors in {creation_time:.2f} seconds")
        print(f"Total memory growth: {total_memory_growth:.1f} MB")
    
    def test_search_performance(self):
        """Test search performance with large index."""
        index = VectorSearchIndex(dimension=384)
        
        # Create moderately sized index for performance testing
        num_chunks = 5000
        chunks = []
        
        for i in range(num_chunks):
            chunk = DocumentChunk(
                id=f"chunk-{i}",
                document_id=f"doc-{i // 50}",
                content=f"Content {i}",
                chunk_index=i % 50,
                start_position=i * 50,
                end_position=(i + 1) * 50,
                metadata={},
                embedding=np.random.random(384).tolist()
            )
            chunks.append(chunk)
        
        index.add_chunks(chunks)
        
        # Test search performance
        num_queries = 100
        query_times = []
        
        for i in range(num_queries):
            query_embedding = np.random.random(384).tolist()
            
            start_time = time.time()
            scores, results = index.search(query_embedding, top_k=10)
            search_time = time.time() - start_time
            
            query_times.append(search_time)
            
            # Verify search results
            assert len(scores) <= 10
            assert len(results) <= 10
            assert len(scores) == len(results)
        
        # Performance statistics
        avg_search_time = np.mean(query_times)
        max_search_time = np.max(query_times)
        p95_search_time = np.percentile(query_times, 95)
        
        print(f"Search performance over {num_queries} queries:")
        print(f"  Average: {avg_search_time*1000:.2f} ms")
        print(f"  95th percentile: {p95_search_time*1000:.2f} ms") 
        print(f"  Maximum: {max_search_time*1000:.2f} ms")
        
        # Performance assertions
        assert avg_search_time < 0.1, f"Average search time too slow: {avg_search_time*1000:.2f} ms"
        assert p95_search_time < 0.2, f"95th percentile too slow: {p95_search_time*1000:.2f} ms"
        assert max_search_time < 0.5, f"Maximum search time too slow: {max_search_time*1000:.2f} ms"
    
    def test_concurrent_search_performance(self):
        """Test concurrent search performance."""
        index = VectorSearchIndex(dimension=384)
        
        # Create index with moderate size
        num_chunks = 2000
        chunks = []
        
        for i in range(num_chunks):
            chunk = DocumentChunk(
                id=f"chunk-{i}",
                document_id=f"doc-{i // 20}",
                content=f"Content {i}",
                chunk_index=i % 20,
                start_position=i * 30,
                end_position=(i + 1) * 30,
                metadata={},
                embedding=np.random.random(384).tolist()
            )
            chunks.append(chunk)
        
        index.add_chunks(chunks)
        
        def perform_search(query_id):
            """Perform a single search operation."""
            query_embedding = np.random.random(384).tolist()
            start_time = time.time()
            scores, results = index.search(query_embedding, top_k=5)
            search_time = time.time() - start_time
            return query_id, search_time, len(results)
        
        # Test with different concurrency levels
        for num_workers in [1, 2, 4, 8, 16]:
            num_queries = 100
            
            start_time = time.time()
            
            with ThreadPoolExecutor(max_workers=num_workers) as executor:
                futures = [executor.submit(perform_search, i) for i in range(num_queries)]
                results = []
                
                for future in as_completed(futures):
                    query_id, search_time, result_count = future.result()
                    results.append((query_id, search_time, result_count))
            
            total_time = time.time() - start_time
            search_times = [search_time for _, search_time, _ in results]
            avg_search_time = np.mean(search_times)
            
            print(f"Concurrent search with {num_workers} workers:")
            print(f"  Total time: {total_time:.2f} seconds")
            print(f"  Queries per second: {num_queries / total_time:.1f}")
            print(f"  Average search time: {avg_search_time*1000:.2f} ms")
            
            # Verify all searches completed successfully
            assert len(results) == num_queries
            assert all(result_count > 0 for _, _, result_count in results)
            
            # Performance should not degrade significantly with concurrency
            if num_workers <= 4:  # Reasonable concurrency levels
                assert avg_search_time < 0.2, f"Search time degraded with {num_workers} workers"
    
    def test_memory_usage_scaling(self):
        """Test memory usage scales linearly with index size."""
        dimension = 384
        memory_measurements = []
        
        # Test with increasing index sizes
        sizes = [1000, 2000, 4000, 8000]
        
        for size in sizes:
            # Clear memory before test
            gc.collect()
            memory_before = psutil.Process().memory_info().rss / 1024 / 1024
            
            index = VectorSearchIndex(dimension=dimension)
            
            chunks = []
            for i in range(size):
                chunk = DocumentChunk(
                    id=f"chunk-{i}",
                    document_id=f"doc-{i // 10}",
                    content=f"Content {i}",
                    chunk_index=i % 10,
                    start_position=i * 20,
                    end_position=(i + 1) * 20,
                    metadata={},
                    embedding=np.random.random(dimension).tolist()
                )
                chunks.append(chunk)
            
            index.add_chunks(chunks)
            
            memory_after = psutil.Process().memory_info().rss / 1024 / 1024
            memory_used = memory_after - memory_before
            memory_per_vector = memory_used / size
            
            memory_measurements.append((size, memory_used, memory_per_vector))
            
            print(f"Index size {size}: {memory_used:.1f} MB total, {memory_per_vector:.3f} MB per vector")
            
            # Memory per vector should be reasonable and consistent
            assert memory_per_vector < 0.01, f"Excessive memory per vector: {memory_per_vector:.3f} MB"
            
            # Clean up
            del index
            del chunks
            gc.collect()
        
        # Verify memory usage grows approximately linearly
        sizes_array = np.array([m[0] for m in memory_measurements])
        memory_array = np.array([m[1] for m in memory_measurements])
        
        # Calculate correlation between size and memory usage
        correlation = np.corrcoef(sizes_array, memory_array)[0, 1]
        print(f"Size-Memory correlation: {correlation:.3f}")
        
        assert correlation > 0.9, f"Memory usage not linear with size: correlation = {correlation:.3f}"
    
    def test_index_persistence_performance(self):
        """Test performance of saving and loading large indices."""
        import tempfile
        import os
        
        index = VectorSearchIndex(dimension=384)
        
        # Create moderately sized index
        num_chunks = 3000
        chunks = []
        
        for i in range(num_chunks):
            chunk = DocumentChunk(
                id=f"chunk-{i}",
                document_id=f"doc-{i // 30}",
                content=f"Test content {i} for persistence testing",
                chunk_index=i % 30,
                start_position=i * 40,
                end_position=(i + 1) * 40,
                metadata={"category": f"cat-{i % 10}"},
                embedding=np.random.random(384).tolist()
            )
            chunks.append(chunk)
        
        index.add_chunks(chunks)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            index_path = os.path.join(temp_dir, "large_index")
            
            # Test save performance
            start_time = time.time()
            index.save_index(index_path)
            save_time = time.time() - start_time
            
            # Check file sizes
            index_file_size = os.path.getsize(f"{index_path}.index") / 1024 / 1024  # MB
            metadata_file_size = os.path.getsize(f"{index_path}.metadata") / 1024 / 1024  # MB
            
            print(f"Save performance:")
            print(f"  Time: {save_time:.2f} seconds")
            print(f"  Index file: {index_file_size:.1f} MB")
            print(f"  Metadata file: {metadata_file_size:.1f} MB")
            
            # Test load performance
            new_index = VectorSearchIndex(dimension=384)
            start_time = time.time()
            new_index.load_index(index_path)
            load_time = time.time() - start_time
            
            print(f"Load performance:")
            print(f"  Time: {load_time:.2f} seconds")
            
            # Verify loaded index
            assert new_index.index.ntotal == num_chunks
            assert len(new_index.chunk_metadata) == num_chunks
            assert len(new_index.chunk_ids) == num_chunks
            
            # Performance assertions
            assert save_time < 30, f"Save operation too slow: {save_time:.2f} seconds"
            assert load_time < 30, f"Load operation too slow: {load_time:.2f} seconds"
            
            # Test that loaded index works correctly
            query_embedding = np.random.random(384).tolist()
            start_time = time.time()
            scores, results = new_index.search(query_embedding, top_k=10)
            search_time = time.time() - start_time
            
            assert len(results) > 0
            assert search_time < 0.1, f"Search on loaded index too slow: {search_time*1000:.2f} ms"
    
    @pytest.mark.parametrize("batch_size", [100, 500, 1000, 2000])
    def test_batch_addition_performance(self, batch_size):
        """Test performance of adding chunks in different batch sizes."""
        index = VectorSearchIndex(dimension=384)
        
        total_chunks = 5000
        num_batches = total_chunks // batch_size
        
        batch_times = []
        
        for batch_num in range(num_batches):
            chunks = []
            for i in range(batch_size):
                chunk_id = batch_num * batch_size + i
                chunk = DocumentChunk(
                    id=f"chunk-{chunk_id}",
                    document_id=f"doc-{chunk_id // 50}",
                    content=f"Batch content {chunk_id}",
                    chunk_index=chunk_id % 50,
                    start_position=chunk_id * 30,
                    end_position=(chunk_id + 1) * 30,
                    metadata={"batch": batch_num},
                    embedding=np.random.random(384).tolist()
                )
                chunks.append(chunk)
            
            start_time = time.time()
            index.add_chunks(chunks)
            batch_time = time.time() - start_time
            batch_times.append(batch_time)
        
        avg_batch_time = np.mean(batch_times)
        chunks_per_second = batch_size / avg_batch_time
        
        print(f"Batch size {batch_size}:")
        print(f"  Average batch time: {avg_batch_time:.3f} seconds")
        print(f"  Chunks per second: {chunks_per_second:.1f}")
        
        # Verify final index state
        expected_total = num_batches * batch_size
        assert index.index.ntotal == expected_total
        
        # Performance should be reasonable
        assert chunks_per_second > 100, f"Throughput too low: {chunks_per_second:.1f} chunks/sec"
        
        # Larger batches should generally be more efficient
        if batch_size >= 1000:
            assert chunks_per_second > 500, f"Large batch inefficient: {chunks_per_second:.1f} chunks/sec"