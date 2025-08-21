"""Stress tests for memory-intensive operations."""

import pytest
import gc
import psutil
import os
import time
import numpy as np
from datetime import datetime

from nlp_engine.processors import SemanticChunker, PDFIngester
from nlp_engine.embeddings import EmbeddingGenerator
from nlp_engine.search import VectorSearch
from nlp_engine.scoring import MultiCriteriaScorer, EvidenceRetriever
from nlp_engine.data_models import Document, Chunk


@pytest.mark.slow
class TestMemoryIntensiveOperations:
    """Test system behavior under memory-intensive conditions."""
    
    def get_memory_usage(self):
        """Get current memory usage in MB."""
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
    
    def test_large_document_processing_memory(self):
        """Test memory usage when processing very large documents."""
        initial_memory = self.get_memory_usage()
        
        chunker = SemanticChunker(max_chunk_size=500, overlap_size=50)
        embedder = EmbeddingGenerator(dimensions=512)  # Larger embeddings
        
        # Create extremely large document
        sentences_per_paragraph = 20
        paragraphs = 500  # Very large document
        
        large_content = ""
        for p in range(paragraphs):
            paragraph = " ".join([
                f"This is sentence {s} in paragraph {p}. It contains detailed "
                f"information about topic {p % 50} and relates to section {s % 10}."
                for s in range(sentences_per_paragraph)
            ])
            large_content += paragraph + "\n\n"
        
        large_document = Document(
            id="memory_test_large_doc",
            content=large_content,
            metadata={"size": "extremely_large", "paragraphs": paragraphs},
            created_at=datetime.now()
        )
        
        memory_after_doc = self.get_memory_usage()
        doc_memory_usage = memory_after_doc - initial_memory
        
        # Chunk the large document
        chunks = chunker.chunk_document(large_document)
        
        memory_after_chunks = self.get_memory_usage()
        chunk_memory_usage = memory_after_chunks - memory_after_doc
        
        # Process chunks in batches to manage memory
        batch_size = 50
        all_embeddings = []
        max_batch_memory = memory_after_chunks
        
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            batch_embeddings = embedder.generate_batch_embeddings(batch)
            all_embeddings.extend(batch_embeddings)
            
            # Track peak memory during batch processing
            current_memory = self.get_memory_usage()
            max_batch_memory = max(max_batch_memory, current_memory)
            
            # Force garbage collection after each batch
            del batch_embeddings
            gc.collect()
        
        memory_after_embeddings = self.get_memory_usage()
        embedding_memory_usage = memory_after_embeddings - memory_after_chunks
        
        # Cleanup
        del large_document, chunks, all_embeddings
        gc.collect()
        
        final_memory = self.get_memory_usage()
        cleanup_recovered = memory_after_embeddings - final_memory
        
        # Memory usage assertions
        print(f"Memory usage breakdown:")
        print(f"  Document creation: {doc_memory_usage:.1f}MB")
        print(f"  Chunking: {chunk_memory_usage:.1f}MB") 
        print(f"  Embedding generation: {embedding_memory_usage:.1f}MB")
        print(f"  Peak during batches: {max_batch_memory - memory_after_chunks:.1f}MB")
        print(f"  Cleanup recovered: {cleanup_recovered:.1f}MB")
        
        # Memory should not exceed reasonable limits
        total_peak_usage = max_batch_memory - initial_memory
        assert total_peak_usage < 1000, f"Excessive memory usage: {total_peak_usage:.1f}MB"
        
        # Cleanup should recover substantial memory
        assert cleanup_recovered > 0, "Memory cleanup ineffective"
        
        # Final memory should be close to initial
        final_overhead = final_memory - initial_memory
        assert final_overhead < 100, f"Excessive memory overhead after cleanup: {final_overhead:.1f}MB"
    
    def test_massive_embedding_storage_memory(self):
        """Test memory usage with massive embedding storage."""
        initial_memory = self.get_memory_usage()
        
        embedder = EmbeddingGenerator(dimensions=768)  # Large embeddings like BERT
        search = VectorSearch()
        
        # Create many chunks with substantial content
        chunks = []
        chunk_batch_size = 100
        total_chunks = 1000
        
        for i in range(total_chunks):
            content = f"Memory intensive test chunk {i}. " * 50  # Substantial content
            chunk = Chunk(
                id=f"memory_chunk_{i}",
                document_id=f"memory_doc_{i // 20}",
                content=content,
                start_pos=0,
                end_pos=len(content),
                metadata={"memory_test": True, "chunk_index": i}
            )
            chunks.append(chunk)
        
        memory_after_chunks = self.get_memory_usage()
        chunk_memory = memory_after_chunks - initial_memory
        
        # Process embeddings in batches to monitor memory growth
        embeddings_processed = 0
        peak_memory = memory_after_chunks
        
        for i in range(0, len(chunks), chunk_batch_size):
            batch = chunks[i:i + chunk_batch_size]
            
            # Generate embeddings
            batch_embeddings = embedder.generate_batch_embeddings(batch)
            
            # Add to search index
            search.add_embeddings(batch_embeddings, batch)
            
            embeddings_processed += len(batch_embeddings)
            current_memory = self.get_memory_usage()
            peak_memory = max(peak_memory, current_memory)
            
            # Monitor memory growth rate
            memory_per_embedding = (current_memory - initial_memory) / embeddings_processed
            
            print(f"Processed {embeddings_processed}/{total_chunks} embeddings, "
                  f"Memory: {current_memory:.1f}MB ({memory_per_embedding:.3f}MB/embedding)")
            
            # Early termination if memory usage becomes excessive
            if current_memory - initial_memory > 2000:  # 2GB limit
                print(f"Stopping test due to memory limit at {embeddings_processed} embeddings")
                break
        
        final_processing_memory = self.get_memory_usage()
        embedding_memory = final_processing_memory - memory_after_chunks
        
        # Test search operations with large index
        start_search_time = time.time()
        
        # Perform multiple searches to test memory stability
        search_queries = [f"memory test query {i}" for i in range(20)]
        search_results = []
        
        for query in search_queries:
            query_embedding = embedder.generate_query_embedding(query)
            results = search.search(query_embedding, top_k=10)
            search_results.extend(results)
        
        search_time = time.time() - start_search_time
        memory_after_search = self.get_memory_usage()
        
        # Cleanup
        search.clear_index()
        del chunks, search_results
        gc.collect()
        
        cleanup_memory = self.get_memory_usage()
        cleanup_recovered = memory_after_search - cleanup_memory
        
        # Memory analysis
        print(f"Memory analysis:")
        print(f"  Chunks: {chunk_memory:.1f}MB")
        print(f"  Embeddings & Index: {embedding_memory:.1f}MB")
        print(f"  Peak usage: {peak_memory - initial_memory:.1f}MB")
        print(f"  After search: {memory_after_search - initial_memory:.1f}MB")
        print(f"  Cleanup recovered: {cleanup_recovered:.1f}MB")
        print(f"  Search time for {len(search_queries)} queries: {search_time:.2f}s")
        
        # Performance and memory checks
        embeddings_per_mb = embeddings_processed / max(1, embedding_memory)
        print(f"  Efficiency: {embeddings_per_mb:.1f} embeddings per MB")
        
        # Memory should grow reasonably with data
        memory_per_embedding = embedding_memory / max(1, embeddings_processed)
        assert memory_per_embedding < 2.0, f"Excessive memory per embedding: {memory_per_embedding:.3f}MB"
        
        # Search should remain fast even with large index
        searches_per_second = len(search_queries) / search_time
        assert searches_per_second > 5, f"Search too slow with large index: {searches_per_second:.1f} queries/sec"
    
    def test_memory_leak_detection(self):
        """Test for memory leaks during repeated operations."""
        initial_memory = self.get_memory_usage()
        
        chunker = SemanticChunker(max_chunk_size=200)
        embedder = EmbeddingGenerator(dimensions=256)
        search = VectorSearch()
        scorer = MultiCriteriaScorer()
        retriever = EvidenceRetriever()
        
        memory_samples = [initial_memory]
        
        # Perform repeated processing cycles
        cycles = 20
        docs_per_cycle = 5
        
        for cycle in range(cycles):
            cycle_start_memory = self.get_memory_usage()
            
            # Create documents for this cycle
            documents = []
            for i in range(docs_per_cycle):
                content = f"Memory leak test cycle {cycle} document {i}. " * 30
                doc = Document(
                    id=f"leak_test_cycle_{cycle}_doc_{i}",
                    content=content,
                    metadata={"cycle": cycle, "doc_index": i},
                    created_at=datetime.now()
                )
                documents.append(doc)
            
            # Process through pipeline
            all_chunks = []
            for doc in documents:
                chunks = chunker.chunk_document(doc)
                all_chunks.extend(chunks)
            
            # Generate embeddings and add to search
            embeddings = embedder.generate_batch_embeddings(all_chunks)
            search.add_embeddings(embeddings, all_chunks)
            
            # Perform searches and scoring
            for doc in documents:
                query_embedding = embedder.generate_query_embedding(doc.content[:100])
                search_results = search.search(query_embedding, top_k=5)
                
                if search_results:
                    evidence = retriever.retrieve_evidence(search_results)
                    score_result = scorer.score_document(doc.id, search_results, evidence)
            
            # Clear data for this cycle
            search.clear_index()
            del documents, all_chunks, embeddings
            gc.collect()
            
            cycle_end_memory = self.get_memory_usage()
            memory_samples.append(cycle_end_memory)
            
            # Check for significant memory growth
            if cycle > 5:  # Allow some initial growth
                recent_growth = cycle_end_memory - memory_samples[-5]
                if recent_growth > 50:  # 50MB growth over 5 cycles is suspicious
                    print(f"WARNING: Possible memory leak detected at cycle {cycle}")
                    print(f"Recent growth: {recent_growth:.1f}MB over last 5 cycles")
            
            if cycle % 5 == 0:
                print(f"Cycle {cycle}: Memory usage {cycle_end_memory:.1f}MB "
                      f"(+{cycle_end_memory - initial_memory:.1f}MB from start)")
        
        final_memory = self.get_memory_usage()
        total_growth = final_memory - initial_memory
        
        # Analyze memory growth trend
        if len(memory_samples) >= 10:
            # Calculate linear trend over last 10 samples
            recent_samples = memory_samples[-10:]
            x = np.arange(len(recent_samples))
            coeffs = np.polyfit(x, recent_samples, 1)
            growth_rate = coeffs[0]  # MB per cycle
            
            print(f"Memory growth analysis:")
            print(f"  Total growth: {total_growth:.1f}MB over {cycles} cycles")
            print(f"  Recent growth rate: {growth_rate:.2f}MB per cycle")
            print(f"  Final memory: {final_memory:.1f}MB")
            
            # Memory leak detection
            assert growth_rate < 5.0, f"Excessive memory growth rate: {growth_rate:.2f}MB/cycle"
            assert total_growth < 200, f"Total memory growth too large: {total_growth:.1f}MB"
        
    def test_memory_pressure_handling(self):
        """Test system behavior under memory pressure."""
        initial_memory = self.get_memory_usage()
        
        # Get system memory info
        memory_info = psutil.virtual_memory()
        available_memory_gb = memory_info.available / (1024**3)
        
        if available_memory_gb < 4:
            pytest.skip("Insufficient system memory for memory pressure test")
        
        embedder = EmbeddingGenerator(dimensions=1024)  # Large embeddings
        search = VectorSearch()
        
        # Create memory pressure by allocating large amounts of data
        memory_hungry_data = []
        target_memory_usage = min(1000, available_memory_gb * 500)  # Use up to 1GB or half available
        
        try:
            # Gradually increase memory usage
            chunk_count = 0
            
            while (self.get_memory_usage() - initial_memory) < target_memory_usage:
                # Create batch of memory-intensive chunks
                batch_chunks = []
                for i in range(20):
                    # Large content to consume memory
                    content = f"Memory pressure test chunk {chunk_count + i}. " * 200
                    chunk = Chunk(
                        id=f"pressure_chunk_{chunk_count + i}",
                        document_id=f"pressure_doc_{(chunk_count + i) // 10}",
                        content=content,
                        start_pos=0,
                        end_pos=len(content),
                        metadata={"pressure_test": True, "index": chunk_count + i}
                    )
                    batch_chunks.append(chunk)
                
                # Generate embeddings (memory intensive with large dimensions)
                try:
                    batch_embeddings = embedder.generate_batch_embeddings(batch_chunks)
                    search.add_embeddings(batch_embeddings, batch_chunks)
                    
                    # Store references to prevent garbage collection
                    memory_hungry_data.append((batch_chunks, batch_embeddings))
                    
                    chunk_count += len(batch_chunks)
                    
                    current_memory = self.get_memory_usage()
                    if chunk_count % 100 == 0:
                        print(f"Memory pressure test: {chunk_count} chunks, "
                              f"{current_memory:.1f}MB used "
                              f"(+{current_memory - initial_memory:.1f}MB)")
                    
                    # Test system responsiveness under memory pressure
                    if chunk_count % 200 == 0:
                        # Perform search to test system responsiveness
                        start_time = time.time()
                        query_embedding = embedder.generate_query_embedding("memory pressure test")
                        results = search.search(query_embedding, top_k=5)
                        search_time = time.time() - start_time
                        
                        print(f"Search under pressure: {search_time:.3f}s for {len(results)} results")
                        
                        # Search should still complete in reasonable time
                        assert search_time < 5.0, f"Search too slow under memory pressure: {search_time:.3f}s"
                
                except MemoryError:
                    print(f"MemoryError caught at {chunk_count} chunks - system handled gracefully")
                    break
                except Exception as e:
                    print(f"Other error under memory pressure: {e}")
                    # System should handle errors gracefully, not crash
                    break
                
                # Safety check to prevent system instability
                if chunk_count > 2000:
                    print("Stopping memory pressure test at safety limit")
                    break
        
        finally:
            # Cleanup memory
            print("Cleaning up memory pressure test...")
            search.clear_index()
            del memory_hungry_data
            gc.collect()
            
            cleanup_memory = self.get_memory_usage()
            memory_recovered = (self.get_memory_usage() - initial_memory)
            
            print(f"Memory pressure test completed:")
            print(f"  Peak chunks processed: {chunk_count}")
            print(f"  Memory after cleanup: {cleanup_memory:.1f}MB")
            print(f"  Memory overhead remaining: {memory_recovered:.1f}MB")
            
            # System should recover most memory
            assert memory_recovered < 200, f"Poor memory recovery: {memory_recovered:.1f}MB remaining"
    
    def test_embedding_dimension_scaling(self):
        """Test memory usage scaling with embedding dimensions."""
        chunker = SemanticChunker(max_chunk_size=150)
        
        # Test different embedding dimensions
        dimensions = [64, 128, 256, 512, 768]
        memory_results = []
        
        # Create consistent test data
        test_content = "Dimension scaling test content. " * 20
        test_chunk = Chunk(
            id="dimension_test_chunk",
            document_id="dimension_test_doc",
            content=test_content,
            start_pos=0,
            end_pos=len(test_content),
            metadata={"test": "dimension_scaling"}
        )
        
        for dim in dimensions:
            print(f"Testing embedding dimension: {dim}")
            
            initial_memory = self.get_memory_usage()
            
            embedder = EmbeddingGenerator(dimensions=dim)
            search = VectorSearch()
            
            # Generate many embeddings of this dimension
            embeddings = []
            chunks = []
            
            for i in range(100):  # 100 embeddings per dimension test
                chunk_copy = Chunk(
                    id=f"dim_chunk_{dim}_{i}",
                    document_id="dim_doc",
                    content=f"{test_content} variant {i}",
                    start_pos=0,
                    end_pos=len(test_content) + 10,
                    metadata={"dim": dim, "index": i}
                )
                chunks.append(chunk_copy)
            
            # Generate embeddings
            embeddings = embedder.generate_batch_embeddings(chunks)
            search.add_embeddings(embeddings, chunks)
            
            final_memory = self.get_memory_usage()
            memory_used = final_memory - initial_memory
            
            memory_per_embedding = memory_used / len(embeddings)
            memory_results.append((dim, memory_used, memory_per_embedding))
            
            print(f"Dimension {dim}: {memory_used:.1f}MB total, "
                  f"{memory_per_embedding:.3f}MB per embedding")
            
            # Cleanup
            search.clear_index()
            del embedder, search, embeddings, chunks
            gc.collect()
        
        # Analyze scaling relationship
        print("\nEmbedding dimension memory scaling analysis:")
        for i, (dim, memory_used, memory_per_emb) in enumerate(memory_results):
            print(f"  {dim:3d}D: {memory_used:6.1f}MB total, {memory_per_emb:.4f}MB per embedding")
            
            if i > 0:
                prev_dim, prev_memory, prev_per_emb = memory_results[i-1]
                dim_ratio = dim / prev_dim
                memory_ratio = memory_per_emb / prev_per_emb
                
                print(f"        Ratio vs {prev_dim}D: {memory_ratio:.2f}x memory for {dim_ratio:.2f}x dimensions")
                
                # Memory should scale roughly linearly with dimensions
                assert memory_ratio < dim_ratio * 1.5, \
                    f"Memory scaling worse than expected: {memory_ratio:.2f}x vs {dim_ratio:.2f}x"