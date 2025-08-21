"""Stress tests for high-volume document processing."""

import pytest
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import gc
import psutil
import os

from nlp_engine.processors import PDFIngester, SemanticChunker
from nlp_engine.embeddings import EmbeddingGenerator  
from nlp_engine.search import VectorSearch
from nlp_engine.scoring import MultiCriteriaScorer, EvidenceRetriever
from nlp_engine.data_models import Document


@pytest.mark.slow
class TestHighVolumeProcessing:
    """Test system under high-volume processing conditions."""
    
    @pytest.fixture
    def large_documents(self):
        """Generate large documents for testing."""
        documents = []
        for i in range(50):
            # Create documents with varying sizes
            sentence_count = 100 + i * 10  # 100 to 590 sentences
            content = " ".join([
                f"This is sentence number {j} in document {i}. "
                f"It contains relevant information about topic {j % 10}."
                for j in range(sentence_count)
            ])
            
            documents.append(Document(
                id=f"large_doc_{i}",
                content=content,
                metadata={
                    "size": "large",
                    "sentence_count": sentence_count,
                    "doc_index": i
                },
                created_at=datetime.now(),
                file_path=f"/stress_test/doc_{i}.pdf"
            ))
        
        return documents
    
    def test_massive_document_ingestion(self):
        """Test ingesting hundreds of documents."""
        ingester = PDFIngester()
        start_time = time.time()
        
        documents = []
        for i in range(200):
            doc = ingester.ingest_pdf(
                f"/stress_test/volume_doc_{i}.pdf",
                {"batch": "stress_test", "index": i}
            )
            documents.append(doc)
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Verify all documents processed
        assert len(documents) == 200
        assert all(doc.id for doc in documents)
        
        # Performance benchmark (should process at reasonable speed)
        docs_per_second = len(documents) / processing_time
        assert docs_per_second > 10, f"Processing too slow: {docs_per_second} docs/sec"
        
        print(f"Processed {len(documents)} documents in {processing_time:.2f}s "
              f"({docs_per_second:.1f} docs/sec)")
    
    def test_massive_chunking_operation(self, large_documents):
        """Test chunking many large documents."""
        chunker = SemanticChunker(max_chunk_size=300, overlap_size=30)
        
        start_time = time.time()
        all_chunks = []
        
        for document in large_documents:
            chunks = chunker.chunk_document(document)
            all_chunks.extend(chunks)
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Verify chunking results
        assert len(all_chunks) > len(large_documents)  # Should have more chunks than docs
        assert all(chunk.content.strip() for chunk in all_chunks)
        
        # Check chunk distribution
        chunks_per_doc = len(all_chunks) / len(large_documents)
        assert chunks_per_doc > 2, "Documents should produce multiple chunks"
        
        # Performance check
        chunks_per_second = len(all_chunks) / processing_time
        assert chunks_per_second > 50, f"Chunking too slow: {chunks_per_second} chunks/sec"
        
        print(f"Created {len(all_chunks)} chunks from {len(large_documents)} documents "
              f"in {processing_time:.2f}s ({chunks_per_second:.1f} chunks/sec)")
    
    def test_massive_embedding_generation(self, large_documents):
        """Test generating embeddings for thousands of chunks."""
        chunker = SemanticChunker(max_chunk_size=200)
        embedder = EmbeddingGenerator(dimensions=384)
        
        # Prepare chunks
        all_chunks = []
        for document in large_documents[:20]:  # Limit to 20 docs for memory
            chunks = chunker.chunk_document(document)
            all_chunks.extend(chunks)
        
        start_time = time.time()
        
        # Generate embeddings in batches to manage memory
        batch_size = 100
        all_embeddings = []
        
        for i in range(0, len(all_chunks), batch_size):
            batch = all_chunks[i:i+batch_size]
            embeddings = embedder.generate_batch_embeddings(batch)
            all_embeddings.extend(embeddings)
            
            # Force garbage collection to manage memory
            if i % (batch_size * 5) == 0:
                gc.collect()
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Verify embeddings
        assert len(all_embeddings) == len(all_chunks)
        assert all(emb.embedding.shape == (384,) for emb in all_embeddings)
        
        # Performance check
        embeddings_per_second = len(all_embeddings) / processing_time
        assert embeddings_per_second > 5, f"Embedding generation too slow: {embeddings_per_second} emb/sec"
        
        print(f"Generated {len(all_embeddings)} embeddings in {processing_time:.2f}s "
              f"({embeddings_per_second:.1f} emb/sec)")
    
    def test_large_scale_vector_search(self):
        """Test vector search with large index."""
        embedder = EmbeddingGenerator(dimensions=128)  # Smaller dims for memory
        search = VectorSearch()
        
        # Create large number of chunks
        chunks = []
        for i in range(1000):
            chunk_content = f"Search test content for item {i}. " + \
                           f"This contains information about category {i % 20}. " * 3
            chunks.append(
                type('Chunk', (), {
                    'id': f'search_chunk_{i}',
                    'document_id': f'search_doc_{i // 10}',
                    'content': chunk_content,
                    'start_pos': 0,
                    'end_pos': len(chunk_content),
                    'metadata': {'category': i % 20, 'index': i}
                })()
            )
        
        # Convert to proper Chunk objects
        from nlp_engine.data_models import Chunk
        proper_chunks = []
        for chunk in chunks:
            proper_chunks.append(Chunk(
                id=chunk.id,
                document_id=chunk.document_id,
                content=chunk.content,
                start_pos=chunk.start_pos,
                end_pos=chunk.end_pos,
                metadata=chunk.metadata
            ))
        
        # Generate embeddings and build index
        start_time = time.time()
        embeddings = embedder.generate_batch_embeddings(proper_chunks)
        search.add_embeddings(embeddings, proper_chunks)
        index_time = time.time() - start_time
        
        # Perform many searches
        start_time = time.time()
        search_queries = [
            "search test content",
            "information category",
            "item data processing",
            "category classification",
            "content analysis"
        ]
        
        all_results = []
        for query in search_queries:
            query_embedding = embedder.generate_query_embedding(query)
            results = search.search(query_embedding, top_k=20)
            all_results.extend(results)
        
        search_time = time.time() - start_time
        
        # Verify search performance
        assert len(all_results) > 0
        searches_per_second = len(search_queries) / search_time
        assert searches_per_second > 1, f"Search too slow: {searches_per_second} queries/sec"
        
        print(f"Built index of {len(proper_chunks)} chunks in {index_time:.2f}s")
        print(f"Executed {len(search_queries)} searches in {search_time:.2f}s "
              f"({searches_per_second:.1f} queries/sec)")
    
    def test_memory_usage_under_load(self):
        """Test memory usage during high-volume processing."""
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Process moderate amount of data
        ingester = PDFIngester()
        chunker = SemanticChunker(max_chunk_size=250)
        embedder = EmbeddingGenerator(dimensions=128)
        search = VectorSearch()
        
        documents = []
        for i in range(50):
            doc = ingester.ingest_pdf(f"/memory_test/doc_{i}.pdf")
            documents.append(doc)
        
        memory_after_docs = process.memory_info().rss / 1024 / 1024
        
        # Chunk documents
        all_chunks = []
        for doc in documents:
            chunks = chunker.chunk_document(doc)
            all_chunks.extend(chunks)
        
        memory_after_chunks = process.memory_info().rss / 1024 / 1024
        
        # Generate embeddings
        embeddings = embedder.generate_batch_embeddings(all_chunks)
        search.add_embeddings(embeddings, all_chunks)
        
        memory_after_embeddings = process.memory_info().rss / 1024 / 1024
        
        # Clean up
        search.clear_index()
        del documents, all_chunks, embeddings
        gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024
        
        # Memory usage checks
        doc_memory_growth = memory_after_docs - initial_memory
        chunk_memory_growth = memory_after_chunks - memory_after_docs
        embedding_memory_growth = memory_after_embeddings - memory_after_chunks
        memory_cleanup = memory_after_embeddings - final_memory
        
        print(f"Memory usage: Initial: {initial_memory:.1f}MB, "
              f"After docs: {memory_after_docs:.1f}MB (+{doc_memory_growth:.1f}MB), "
              f"After chunks: {memory_after_chunks:.1f}MB (+{chunk_memory_growth:.1f}MB), "
              f"After embeddings: {memory_after_embeddings:.1f}MB (+{embedding_memory_growth:.1f}MB), "
              f"After cleanup: {final_memory:.1f}MB (-{memory_cleanup:.1f}MB)")
        
        # Memory should not grow excessively
        total_growth = memory_after_embeddings - initial_memory
        assert total_growth < 500, f"Excessive memory usage: {total_growth:.1f}MB growth"
        
        # Cleanup should free significant memory
        assert memory_cleanup > 0, "Memory cleanup ineffective"
    
    def test_processing_time_scalability(self):
        """Test that processing time scales reasonably with input size."""
        chunker = SemanticChunker(max_chunk_size=200)
        embedder = EmbeddingGenerator(dimensions=64)
        
        # Test with different document sizes
        sizes = [10, 50, 100, 200]
        times = []
        
        for size in sizes:
            # Create documents
            documents = []
            for i in range(size):
                content = f"Scalability test content {i}. " * 20
                documents.append(Document(
                    id=f"scale_doc_{i}",
                    content=content,
                    metadata={"size": size, "index": i},
                    created_at=datetime.now()
                ))
            
            # Time the processing
            start_time = time.time()
            
            for doc in documents:
                chunks = chunker.chunk_document(doc)
                if chunks:
                    embeddings = embedder.generate_batch_embeddings(chunks[:5])  # Limit to 5 chunks
            
            end_time = time.time()
            processing_time = end_time - start_time
            times.append(processing_time)
            
            print(f"Processed {size} documents in {processing_time:.2f}s")
        
        # Check that time growth is reasonable (should be roughly linear)
        for i in range(1, len(times)):
            size_ratio = sizes[i] / sizes[i-1]
            time_ratio = times[i] / times[i-1]
            
            # Time ratio should not exceed size ratio by too much
            assert time_ratio < size_ratio * 2, f"Processing time scaling poorly: {time_ratio}x for {size_ratio}x data"