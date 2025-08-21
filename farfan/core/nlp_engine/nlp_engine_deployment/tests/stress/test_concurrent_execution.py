"""Stress tests for concurrent pipeline execution."""

import pytest
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed, ProcessPoolExecutor
import multiprocessing as mp
from datetime import datetime
import random
import queue

from nlp_engine.processors import PDFIngester, SemanticChunker
from nlp_engine.embeddings import EmbeddingGenerator
from nlp_engine.search import VectorSearch
from nlp_engine.scoring import MultiCriteriaScorer, EvidenceRetriever
from nlp_engine.data_models import Document


@pytest.mark.slow
class TestConcurrentExecution:
    """Test concurrent pipeline execution scenarios."""
    
    @pytest.fixture
    def shared_search_index(self):
        """Create a shared search index for concurrent testing."""
        embedder = EmbeddingGenerator(dimensions=128)
        search = VectorSearch()
        chunker = SemanticChunker(max_chunk_size=150)
        
        # Pre-populate with some data
        documents = []
        all_chunks = []
        
        for i in range(20):
            content = f"Shared index content for document {i}. " * 10
            doc = Document(
                id=f"shared_doc_{i}",
                content=content,
                metadata={"type": "shared", "index": i},
                created_at=datetime.now()
            )
            documents.append(doc)
            
            chunks = chunker.chunk_document(doc)
            all_chunks.extend(chunks)
        
        embeddings = embedder.generate_batch_embeddings(all_chunks)
        search.add_embeddings(embeddings, all_chunks)
        
        return {
            'search': search,
            'embedder': embedder,
            'documents': documents,
            'chunks': all_chunks
        }
    
    def test_concurrent_document_processing(self):
        """Test multiple threads processing documents simultaneously."""
        ingester = PDFIngester()
        chunker = SemanticChunker(max_chunk_size=200)
        
        results = queue.Queue()
        errors = queue.Queue()
        
        def process_document_batch(batch_id, doc_count):
            try:
                batch_results = []
                for i in range(doc_count):
                    doc_id = f"concurrent_doc_{batch_id}_{i}"
                    doc = ingester.ingest_pdf(f"/concurrent/{doc_id}.pdf", 
                                            {"batch": batch_id, "index": i})
                    chunks = chunker.chunk_document(doc)
                    batch_results.append((doc, chunks))
                
                results.put((batch_id, batch_results))
            except Exception as e:
                errors.put((batch_id, e))
        
        # Launch concurrent processing
        threads = []
        batch_configs = [(i, 10) for i in range(8)]  # 8 batches of 10 docs each
        
        start_time = time.time()
        
        for batch_id, doc_count in batch_configs:
            thread = threading.Thread(
                target=process_document_batch,
                args=(batch_id, doc_count)
            )
            threads.append(thread)
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Verify results
        assert errors.empty(), f"Processing errors: {list(errors.queue)}"
        
        total_docs = 0
        total_chunks = 0
        
        while not results.empty():
            batch_id, batch_results = results.get()
            total_docs += len(batch_results)
            total_chunks += sum(len(chunks) for _, chunks in batch_results)
        
        expected_docs = sum(count for _, count in batch_configs)
        assert total_docs == expected_docs
        assert total_chunks > total_docs  # Should have more chunks than docs
        
        docs_per_second = total_docs / total_time
        print(f"Processed {total_docs} documents concurrently in {total_time:.2f}s "
              f"({docs_per_second:.1f} docs/sec)")
    
    def test_concurrent_embedding_generation(self):
        """Test concurrent embedding generation."""
        embedder = EmbeddingGenerator(dimensions=256)
        chunker = SemanticChunker(max_chunk_size=100)
        
        # Prepare test chunks
        test_documents = []
        for i in range(30):
            content = f"Concurrent embedding test content {i}. " * 15
            doc = Document(
                id=f"embed_doc_{i}",
                content=content,
                metadata={"thread_test": True},
                created_at=datetime.now()
            )
            test_documents.append(doc)
        
        all_chunks = []
        for doc in test_documents:
            chunks = chunker.chunk_document(doc)
            all_chunks.extend(chunks)
        
        # Test concurrent embedding generation
        def generate_embeddings_batch(chunk_batch, batch_id, result_queue, error_queue):
            try:
                start_time = time.time()
                embeddings = embedder.generate_batch_embeddings(chunk_batch)
                end_time = time.time()
                result_queue.put((batch_id, embeddings, end_time - start_time))
            except Exception as e:
                error_queue.put((batch_id, e))
        
        # Split chunks into batches for concurrent processing
        batch_size = len(all_chunks) // 6  # 6 concurrent batches
        chunk_batches = [
            all_chunks[i:i + batch_size] 
            for i in range(0, len(all_chunks), batch_size)
        ]
        
        result_queue = queue.Queue()
        error_queue = queue.Queue()
        threads = []
        
        start_time = time.time()
        
        for i, batch in enumerate(chunk_batches):
            thread = threading.Thread(
                target=generate_embeddings_batch,
                args=(batch, i, result_queue, error_queue)
            )
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        total_time = time.time() - start_time
        
        # Verify results
        assert error_queue.empty(), f"Embedding errors: {list(error_queue.queue)}"
        
        all_embeddings = []
        batch_times = []
        
        while not result_queue.empty():
            batch_id, embeddings, batch_time = result_queue.get()
            all_embeddings.extend(embeddings)
            batch_times.append(batch_time)
        
        assert len(all_embeddings) == len(all_chunks)
        
        # Check that concurrent processing was faster than sequential would be
        max_batch_time = max(batch_times)
        assert total_time <= max_batch_time * 1.5, "Concurrent processing not efficient"
        
        print(f"Generated {len(all_embeddings)} embeddings concurrently in {total_time:.2f}s "
              f"(max batch time: {max_batch_time:.2f}s)")
    
    def test_concurrent_vector_search(self, shared_search_index):
        """Test concurrent vector search operations."""
        search = shared_search_index['search']
        embedder = shared_search_index['embedder']
        
        search_queries = [
            "shared index content",
            "document information",
            "test data analysis",
            "content processing",
            "information retrieval",
            "vector search test",
            "concurrent query processing",
            "shared document content"
        ]
        
        results = queue.Queue()
        errors = queue.Queue()
        
        def perform_searches(query_batch, thread_id):
            try:
                thread_results = []
                for query in query_batch:
                    query_embedding = embedder.generate_query_embedding(query)
                    search_results = search.search(query_embedding, top_k=5)
                    thread_results.append((query, search_results))
                
                results.put((thread_id, thread_results))
            except Exception as e:
                errors.put((thread_id, e))
        
        # Split queries across threads
        queries_per_thread = 2
        query_batches = [
            search_queries[i:i + queries_per_thread]
            for i in range(0, len(search_queries), queries_per_thread)
        ]
        
        start_time = time.time()
        
        threads = []
        for i, query_batch in enumerate(query_batches):
            thread = threading.Thread(
                target=perform_searches,
                args=(query_batch, i)
            )
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Verify no errors
        assert errors.empty(), f"Search errors: {list(errors.queue)}"
        
        # Collect and verify results
        total_queries = 0
        total_results = 0
        
        while not results.empty():
            thread_id, thread_results = results.get()
            total_queries += len(thread_results)
            for query, search_results in thread_results:
                total_results += len(search_results)
                # Verify search result quality
                for result in search_results:
                    assert 0 <= result.similarity_score <= 1
                    assert result.content.strip()
        
        assert total_queries == len(search_queries)
        
        queries_per_second = total_queries / total_time
        print(f"Executed {total_queries} concurrent searches in {total_time:.2f}s "
              f"({queries_per_second:.1f} queries/sec)")
    
    def test_concurrent_scoring_operations(self, shared_search_index):
        """Test concurrent multi-criteria scoring."""
        search = shared_search_index['search']
        embedder = shared_search_index['embedder']
        documents = shared_search_index['documents']
        
        scorer = MultiCriteriaScorer()
        retriever = EvidenceRetriever()
        
        def score_document_concurrent(doc, thread_id, result_queue, error_queue):
            try:
                # Perform search for this document
                query_embedding = embedder.generate_query_embedding(doc.content[:100])
                search_results = search.search(query_embedding, top_k=10)
                
                # Filter results for this document
                doc_results = [r for r in search_results if r.document_id == doc.id]
                
                if doc_results:
                    evidence = retriever.retrieve_evidence(doc_results)
                    score_result = scorer.score_document(doc.id, doc_results, evidence)
                    result_queue.put((thread_id, doc.id, score_result))
                else:
                    result_queue.put((thread_id, doc.id, None))
                
            except Exception as e:
                error_queue.put((thread_id, doc.id, e))
        
        # Score documents concurrently
        result_queue = queue.Queue()
        error_queue = queue.Queue()
        threads = []
        
        start_time = time.time()
        
        # Use subset of documents to avoid overwhelming
        test_docs = documents[:12]
        
        for i, doc in enumerate(test_docs):
            thread = threading.Thread(
                target=score_document_concurrent,
                args=(doc, i, result_queue, error_queue)
            )
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Verify results
        assert error_queue.empty(), f"Scoring errors: {list(error_queue.queue)}"
        
        scored_docs = 0
        while not result_queue.empty():
            thread_id, doc_id, score_result = result_queue.get()
            if score_result:
                assert 0 <= score_result.total_score <= 1
                assert 0 <= score_result.confidence <= 1
                scored_docs += 1
        
        docs_per_second = len(test_docs) / total_time
        print(f"Scored {scored_docs}/{len(test_docs)} documents concurrently in {total_time:.2f}s "
              f"({docs_per_second:.1f} docs/sec)")
    
    def test_thread_safety_with_shared_resources(self, shared_search_index):
        """Test thread safety when multiple threads access shared resources."""
        search = shared_search_index['search']
        embedder = shared_search_index['embedder']
        
        # Track operations and results
        operation_counts = {'searches': 0, 'additions': 0}
        operation_lock = threading.Lock()
        errors = []
        
        def mixed_operations(thread_id, iterations):
            try:
                for i in range(iterations):
                    operation = random.choice(['search', 'add'])
                    
                    if operation == 'search':
                        query = f"thread {thread_id} search {i}"
                        query_embedding = embedder.generate_query_embedding(query)
                        results = search.search(query_embedding, top_k=3)
                        
                        with operation_lock:
                            operation_counts['searches'] += 1
                    
                    elif operation == 'add':
                        # Add new chunk to index
                        from nlp_engine.data_models import Chunk, EmbeddingResult
                        
                        new_chunk = Chunk(
                            id=f"thread_{thread_id}_chunk_{i}",
                            document_id=f"thread_doc_{thread_id}",
                            content=f"Thread {thread_id} added content {i}",
                            start_pos=0,
                            end_pos=30,
                            metadata={"thread": thread_id, "iter": i}
                        )
                        
                        embedding = embedder.generate_embedding(new_chunk)
                        search.add_embeddings([embedding], [new_chunk])
                        
                        with operation_lock:
                            operation_counts['additions'] += 1
                    
                    # Small delay to increase chance of race conditions
                    time.sleep(0.001)
                    
            except Exception as e:
                errors.append((thread_id, e))
        
        # Run mixed operations concurrently
        threads = []
        iterations_per_thread = 20
        num_threads = 6
        
        start_time = time.time()
        
        for i in range(num_threads):
            thread = threading.Thread(
                target=mixed_operations,
                args=(i, iterations_per_thread)
            )
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Verify thread safety
        assert len(errors) == 0, f"Thread safety errors: {errors}"
        
        total_operations = operation_counts['searches'] + operation_counts['additions']
        expected_operations = num_threads * iterations_per_thread
        
        assert total_operations == expected_operations, \
            f"Operation count mismatch: {total_operations} vs {expected_operations}"
        
        # Verify index integrity
        final_index_size = search.get_index_size()
        expected_additions = operation_counts['additions']
        expected_final_size = len(shared_search_index['chunks']) + expected_additions
        
        assert final_index_size == expected_final_size, \
            f"Index size inconsistent: {final_index_size} vs {expected_final_size}"
        
        ops_per_second = total_operations / total_time
        print(f"Executed {total_operations} mixed operations safely in {total_time:.2f}s "
              f"({ops_per_second:.1f} ops/sec)")
        print(f"Operations: {operation_counts['searches']} searches, "
              f"{operation_counts['additions']} additions")
    
    def test_deadlock_prevention(self):
        """Test that concurrent operations don't cause deadlocks."""
        embedder1 = EmbeddingGenerator(dimensions=64)
        embedder2 = EmbeddingGenerator(dimensions=64)
        search1 = VectorSearch()
        search2 = VectorSearch()
        
        # Setup that could potentially cause deadlocks
        def cross_resource_operations(thread_id):
            try:
                for i in range(10):
                    # Alternate which resources are used first
                    if i % 2 == 0:
                        # Use embedder1 -> search1 -> embedder2 -> search2
                        query1 = f"thread {thread_id} query {i} part 1"
                        emb1 = embedder1.generate_query_embedding(query1)
                        results1 = search1.search(emb1, top_k=1)
                        
                        query2 = f"thread {thread_id} query {i} part 2"
                        emb2 = embedder2.generate_query_embedding(query2)
                        results2 = search2.search(emb2, top_k=1)
                    else:
                        # Use embedder2 -> search2 -> embedder1 -> search1
                        query2 = f"thread {thread_id} query {i} part 2"
                        emb2 = embedder2.generate_query_embedding(query2)
                        results2 = search2.search(emb2, top_k=1)
                        
                        query1 = f"thread {thread_id} query {i} part 1"  
                        emb1 = embedder1.generate_query_embedding(query1)
                        results1 = search1.search(emb1, top_k=1)
                    
                    time.sleep(0.001)  # Small delay
                
                return thread_id, "success"
                
            except Exception as e:
                return thread_id, f"error: {e}"
        
        # Run operations that could deadlock
        with ThreadPoolExecutor(max_workers=8) as executor:
            start_time = time.time()
            
            # Submit potentially conflicting operations
            futures = [
                executor.submit(cross_resource_operations, i)
                for i in range(8)
            ]
            
            # Wait for completion with timeout to detect deadlocks
            results = []
            for future in as_completed(futures, timeout=30):  # 30 second timeout
                results.append(future.result())
            
            end_time = time.time()
        
        # Verify all operations completed successfully
        assert len(results) == 8
        for thread_id, result in results:
            assert result == "success", f"Thread {thread_id} failed: {result}"
        
        total_time = end_time - start_time
        print(f"Completed deadlock test in {total_time:.2f}s without hanging")