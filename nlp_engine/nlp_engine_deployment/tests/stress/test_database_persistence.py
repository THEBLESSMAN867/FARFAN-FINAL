"""Stress tests for database persistence layers."""
import pytest
import time
import asyncio
import tempfile
import os
import sqlite3
from unittest.mock import patch, Mock
import numpy as np
import psutil
from concurrent.futures import ThreadPoolExecutor
from nlp_engine.models.document import Document, DocumentChunk
from nlp_engine.models.evidence import Evidence, EvidenceType


class MockDatabase:
    """Mock database for testing persistence operations."""
    
    def __init__(self, db_path=":memory:"):
        self.db_path = db_path
        self.connection = sqlite3.connect(db_path, check_same_thread=False)
        self.connection.execute("PRAGMA journal_mode=WAL")  # Enable WAL mode for better concurrency
        self._create_tables()
    
    def _create_tables(self):
        """Create database tables."""
        cursor = self.connection.cursor()
        
        # Documents table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                content TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                mime_type TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL,
                processed_at TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # Chunks table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                content TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                start_position INTEGER NOT NULL,
                end_position INTEGER NOT NULL,
                embedding BLOB,
                metadata TEXT,
                FOREIGN KEY (document_id) REFERENCES documents (id)
            )
        """)
        
        # Evidence table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS evidence (
                id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                source_document_id TEXT NOT NULL,
                source_chunk_id TEXT NOT NULL,
                evidence_type TEXT NOT NULL,
                confidence_score REAL NOT NULL,
                relevance_score REAL NOT NULL,
                start_position INTEGER NOT NULL,
                end_position INTEGER NOT NULL,
                context TEXT,
                metadata TEXT
            )
        """)
        
        # Create indexes for better performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_chunks_document_id ON chunks(document_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_evidence_document_id ON evidence(source_document_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_evidence_chunk_id ON evidence(source_chunk_id)")
        
        self.connection.commit()
    
    def insert_document(self, document: Document) -> None:
        """Insert document into database."""
        cursor = self.connection.cursor()
        cursor.execute("""
            INSERT INTO documents (id, filename, content, file_path, file_size, mime_type, created_at, processed_at, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            document.id, document.filename, document.content, document.file_path,
            document.file_size, document.mime_type, document.created_at,
            document.processed_at, str(document.metadata or {})
        ))
        self.connection.commit()
    
    def insert_chunks(self, chunks: list) -> None:
        """Insert chunks into database."""
        cursor = self.connection.cursor()
        chunk_data = []
        for chunk in chunks:
            embedding_blob = None
            if chunk.embedding:
                embedding_blob = np.array(chunk.embedding, dtype=np.float32).tobytes()
            
            chunk_data.append((
                chunk.id, chunk.document_id, chunk.content, chunk.chunk_index,
                chunk.start_position, chunk.end_position, embedding_blob,
                str(chunk.metadata or {})
            ))
        
        cursor.executemany("""
            INSERT INTO chunks (id, document_id, content, chunk_index, start_position, end_position, embedding, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, chunk_data)
        self.connection.commit()
    
    def get_documents(self, limit: int = None) -> list:
        """Retrieve documents from database."""
        cursor = self.connection.cursor()
        query = "SELECT * FROM documents"
        if limit:
            query += f" LIMIT {limit}"
        
        cursor.execute(query)
        return cursor.fetchall()
    
    def get_chunks_by_document(self, document_id: str) -> list:
        """Retrieve chunks for a specific document."""
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM chunks WHERE document_id = ?", (document_id,))
        return cursor.fetchall()
    
    def search_chunks_by_content(self, search_term: str, limit: int = 10) -> list:
        """Search chunks by content."""
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT * FROM chunks 
            WHERE content LIKE ? 
            LIMIT ?
        """, (f"%{search_term}%", limit))
        return cursor.fetchall()
    
    def delete_document(self, document_id: str) -> None:
        """Delete document and related chunks."""
        cursor = self.connection.cursor()
        cursor.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
        cursor.execute("DELETE FROM documents WHERE id = ?", (document_id,))
        self.connection.commit()
    
    def close(self):
        """Close database connection."""
        self.connection.close()


class TestDatabasePersistenceStress:
    """Stress tests for database persistence performance."""
    
    def test_bulk_document_insertion(self):
        """Test bulk insertion of documents."""
        db = MockDatabase()
        
        try:
            num_documents = 1000
            documents = []
            
            # Generate test documents
            start_time = time.time()
            for i in range(num_documents):
                doc = Document(
                    id=f"doc-{i}",
                    filename=f"test_{i}.pdf",
                    content=f"Document {i} content " * 100,  # Make content substantial
                    file_path=f"/path/to/test_{i}.pdf",
                    file_size=1000 + i,
                    mime_type="application/pdf",
                    created_at=pytest.importorskip("datetime").datetime.now(),
                    metadata={"test": f"value_{i}", "batch": i // 100}
                )
                documents.append(doc)
            
            generation_time = time.time() - start_time
            
            # Measure insertion performance
            start_time = time.time()
            memory_before = psutil.Process().memory_info().rss / 1024 / 1024
            
            for doc in documents:
                db.insert_document(doc)
            
            insertion_time = time.time() - start_time
            memory_after = psutil.Process().memory_info().rss / 1024 / 1024
            
            print(f"Bulk document insertion:")
            print(f"  Documents: {num_documents}")
            print(f"  Generation time: {generation_time:.2f} seconds")
            print(f"  Insertion time: {insertion_time:.2f} seconds")
            print(f"  Insertion rate: {num_documents / insertion_time:.1f} docs/sec")
            print(f"  Memory growth: {memory_after - memory_before:.1f} MB")
            
            # Verify all documents were inserted
            stored_docs = db.get_documents()
            assert len(stored_docs) == num_documents
            
            # Performance assertions
            assert insertion_time < 60, f"Insertion too slow: {insertion_time:.2f} seconds"
            docs_per_second = num_documents / insertion_time
            assert docs_per_second > 10, f"Low insertion rate: {docs_per_second:.1f} docs/sec"
            
        finally:
            db.close()
    
    def test_bulk_chunk_insertion(self):
        """Test bulk insertion of document chunks."""
        db = MockDatabase()
        
        try:
            # First create a document
            doc = Document(
                id="test-doc",
                filename="test.pdf",
                content="Test document content",
                file_path="/test.pdf",
                file_size=1000,
                mime_type="application/pdf",
                created_at=pytest.importorskip("datetime").datetime.now()
            )
            db.insert_document(doc)
            
            # Generate many chunks
            num_chunks = 5000
            chunks = []
            
            start_time = time.time()
            for i in range(num_chunks):
                chunk = DocumentChunk(
                    id=f"chunk-{i}",
                    document_id="test-doc",
                    content=f"Chunk {i} content with substantial text for testing purposes",
                    chunk_index=i,
                    start_position=i * 100,
                    end_position=(i + 1) * 100,
                    metadata={"sequence": i, "category": f"cat_{i % 10}"},
                    embedding=np.random.random(384).tolist()
                )
                chunks.append(chunk)
            
            generation_time = time.time() - start_time
            
            # Test different batch sizes
            batch_sizes = [1, 10, 100, 500, 1000]
            
            for batch_size in batch_sizes:
                # Clear existing chunks
                db.connection.execute("DELETE FROM chunks")
                db.connection.commit()
                
                start_time = time.time()
                
                # Insert in batches
                for i in range(0, len(chunks), batch_size):
                    batch = chunks[i:i + batch_size]
                    db.insert_chunks(batch)
                
                insertion_time = time.time() - start_time
                chunks_per_second = len(chunks) / insertion_time
                
                print(f"Batch size {batch_size}:")
                print(f"  Insertion time: {insertion_time:.2f} seconds")
                print(f"  Chunks per second: {chunks_per_second:.1f}")
                
                # Verify all chunks were inserted
                stored_chunks = db.connection.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
                assert stored_chunks == len(chunks)
                
                # Larger batches should generally be more efficient
                if batch_size >= 100:
                    assert chunks_per_second > 50, f"Low throughput for batch size {batch_size}"
            
        finally:
            db.close()
    
    def test_concurrent_database_operations(self):
        """Test concurrent database read/write operations."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp_db:
            db_path = tmp_db.name
        
        try:
            # Test concurrent writes
            def concurrent_write_worker(worker_id, num_operations):
                """Worker function for concurrent writes."""
                db = MockDatabase(db_path)
                results = []
                
                try:
                    for i in range(num_operations):
                        doc = Document(
                            id=f"doc-{worker_id}-{i}",
                            filename=f"worker_{worker_id}_doc_{i}.pdf",
                            content=f"Worker {worker_id} document {i} content",
                            file_path=f"/path/worker_{worker_id}_doc_{i}.pdf",
                            file_size=1000,
                            mime_type="application/pdf",
                            created_at=pytest.importorskip("datetime").datetime.now()
                        )
                        
                        start_time = time.time()
                        db.insert_document(doc)
                        operation_time = time.time() - start_time
                        
                        results.append(operation_time)
                    
                    return worker_id, results
                
                finally:
                    db.close()
            
            def concurrent_read_worker(worker_id, num_operations):
                """Worker function for concurrent reads."""
                db = MockDatabase(db_path)
                results = []
                
                try:
                    for i in range(num_operations):
                        start_time = time.time()
                        docs = db.get_documents(limit=10)
                        operation_time = time.time() - start_time
                        
                        results.append((operation_time, len(docs)))
                    
                    return worker_id, results
                
                finally:
                    db.close()
            
            # Test with different concurrency levels
            concurrency_levels = [1, 2, 4, 8]
            
            for num_workers in concurrency_levels:
                # Initialize database
                db = MockDatabase(db_path)
                db.close()
                
                operations_per_worker = 50
                
                start_time = time.time()
                
                with ThreadPoolExecutor(max_workers=num_workers) as executor:
                    # Submit write tasks
                    write_futures = [
                        executor.submit(concurrent_write_worker, i, operations_per_worker)
                        for i in range(num_workers)
                    ]
                    
                    # Submit read tasks (after some writes have happened)
                    time.sleep(0.1)
                    read_futures = [
                        executor.submit(concurrent_read_worker, i + num_workers, operations_per_worker // 2)
                        for i in range(min(2, num_workers))  # Fewer read workers
                    ]
                    
                    # Collect results
                    write_results = [future.result() for future in write_futures]
                    read_results = [future.result() for future in read_futures]
                
                total_time = time.time() - start_time
                
                # Analyze write performance
                all_write_times = []
                for worker_id, times in write_results:
                    all_write_times.extend(times)
                
                avg_write_time = np.mean(all_write_times)
                max_write_time = np.max(all_write_times)
                total_writes = len(all_write_times)
                
                # Analyze read performance
                all_read_times = []
                total_reads = 0
                for worker_id, results in read_results:
                    for read_time, doc_count in results:
                        all_read_times.append(read_time)
                        total_reads += 1
                
                avg_read_time = np.mean(all_read_times) if all_read_times else 0
                
                print(f"Concurrency level {num_workers}:")
                print(f"  Total time: {total_time:.2f} seconds")
                print(f"  Write operations: {total_writes}")
                print(f"  Read operations: {total_reads}")
                print(f"  Avg write time: {avg_write_time*1000:.2f} ms")
                print(f"  Max write time: {max_write_time*1000:.2f} ms")
                print(f"  Avg read time: {avg_read_time*1000:.2f} ms")
                print(f"  Total throughput: {(total_writes + total_reads) / total_time:.1f} ops/sec")
                
                # Verify data integrity
                final_db = MockDatabase(db_path)
                try:
                    final_docs = final_db.get_documents()
                    assert len(final_docs) == total_writes
                finally:
                    final_db.close()
                
                # Performance assertions
                assert avg_write_time < 0.1, f"Write operations too slow: {avg_write_time*1000:.2f} ms"
                if all_read_times:
                    assert avg_read_time < 0.05, f"Read operations too slow: {avg_read_time*1000:.2f} ms"
        
        finally:
            if os.path.exists(db_path):
                os.unlink(db_path)
    
    def test_database_growth_and_maintenance(self):
        """Test database performance as it grows in size."""
        db = MockDatabase()
        
        try:
            growth_phases = [1000, 2000, 4000, 8000]
            
            for target_size in growth_phases:
                current_size = len(db.get_documents())
                docs_to_add = target_size - current_size
                
                if docs_to_add <= 0:
                    continue
                
                print(f"Growing database to {target_size} documents...")
                
                # Add documents
                start_time = time.time()
                for i in range(docs_to_add):
                    doc_id = current_size + i
                    doc = Document(
                        id=f"doc-{doc_id}",
                        filename=f"test_{doc_id}.pdf",
                        content=f"Document {doc_id} content " * 50,
                        file_path=f"/path/to/test_{doc_id}.pdf",
                        file_size=1000 + doc_id,
                        mime_type="application/pdf",
                        created_at=pytest.importorskip("datetime").datetime.now(),
                        metadata={"phase": len(growth_phases), "index": doc_id}
                    )
                    db.insert_document(doc)
                
                growth_time = time.time() - start_time
                
                # Test search performance at this size
                search_times = []
                for _ in range(10):
                    start_time = time.time()
                    results = db.search_chunks_by_content("content", limit=20)
                    search_time = time.time() - start_time
                    search_times.append(search_time)
                
                avg_search_time = np.mean(search_times)
                
                # Test retrieval performance
                retrieval_times = []
                for _ in range(10):
                    start_time = time.time()
                    docs = db.get_documents(limit=100)
                    retrieval_time = time.time() - start_time
                    retrieval_times.append(retrieval_time)
                
                avg_retrieval_time = np.mean(retrieval_times)
                
                print(f"Database size {target_size}:")
                print(f"  Growth time: {growth_time:.2f} seconds")
                print(f"  Avg search time: {avg_search_time*1000:.2f} ms")
                print(f"  Avg retrieval time: {avg_retrieval_time*1000:.2f} ms")
                
                # Performance should not degrade significantly
                assert avg_search_time < 0.1, f"Search too slow at size {target_size}: {avg_search_time*1000:.2f} ms"
                assert avg_retrieval_time < 0.05, f"Retrieval too slow at size {target_size}: {avg_retrieval_time*1000:.2f} ms"
                
                # Growth time should remain reasonable
                if docs_to_add > 0:
                    growth_rate = docs_to_add / growth_time
                    assert growth_rate > 10, f"Growth rate too slow at size {target_size}: {growth_rate:.1f} docs/sec"
        
        finally:
            db.close()
    
    def test_database_memory_usage(self):
        """Test database memory usage patterns."""
        db = MockDatabase()
        
        try:
            memory_measurements = []
            initial_memory = psutil.Process().memory_info().rss / 1024 / 1024
            memory_measurements.append((0, initial_memory))
            
            batch_size = 1000
            num_batches = 5
            
            for batch in range(num_batches):
                # Add documents
                for i in range(batch_size):
                    doc_id = batch * batch_size + i
                    doc = Document(
                        id=f"doc-{doc_id}",
                        filename=f"memory_test_{doc_id}.pdf",
                        content=f"Large document content " * 100,  # Substantial content
                        file_path=f"/path/memory_test_{doc_id}.pdf",
                        file_size=5000,
                        mime_type="application/pdf",
                        created_at=pytest.importorskip("datetime").datetime.now(),
                        metadata={"batch": batch, "large_field": "x" * 1000}
                    )
                    db.insert_document(doc)
                
                # Measure memory after batch
                current_memory = psutil.Process().memory_info().rss / 1024 / 1024
                total_docs = (batch + 1) * batch_size
                memory_measurements.append((total_docs, current_memory))
                
                memory_growth = current_memory - initial_memory
                memory_per_doc = memory_growth / total_docs
                
                print(f"After {total_docs} documents:")
                print(f"  Current memory: {current_memory:.1f} MB")
                print(f"  Memory growth: {memory_growth:.1f} MB")
                print(f"  Memory per document: {memory_per_doc*1000:.2f} KB")
                
                # Memory usage should be reasonable
                assert memory_per_doc < 0.01, f"Excessive memory per document: {memory_per_doc*1000:.2f} KB"
                
                # Test that querying doesn't cause memory spikes
                query_memory_before = psutil.Process().memory_info().rss / 1024 / 1024
                
                # Perform multiple queries
                for _ in range(10):
                    docs = db.get_documents(limit=50)
                    assert len(docs) > 0
                
                query_memory_after = psutil.Process().memory_info().rss / 1024 / 1024
                query_memory_growth = query_memory_after - query_memory_before
                
                print(f"  Query memory growth: {query_memory_growth:.1f} MB")
                
                # Queries shouldn't cause significant memory growth
                assert query_memory_growth < 10, f"Query memory leak: {query_memory_growth:.1f} MB"
        
        finally:
            db.close()
    
    def test_database_transaction_performance(self):
        """Test transaction performance under load."""
        db = MockDatabase()
        
        try:
            # Test single vs batch transactions
            num_operations = 1000
            
            # Test 1: Individual transactions (slow)
            start_time = time.time()
            for i in range(num_operations // 10):  # Fewer operations for individual mode
                doc = Document(
                    id=f"individual-{i}",
                    filename=f"individual_{i}.pdf",
                    content=f"Individual transaction document {i}",
                    file_path=f"/path/individual_{i}.pdf",
                    file_size=1000,
                    mime_type="application/pdf",
                    created_at=pytest.importorskip("datetime").datetime.now()
                )
                db.insert_document(doc)  # Each insert commits individually
            
            individual_time = time.time() - start_time
            individual_rate = (num_operations // 10) / individual_time
            
            # Test 2: Batch transaction (fast)
            cursor = db.connection.cursor()
            start_time = time.time()
            
            cursor.execute("BEGIN TRANSACTION")
            try:
                for i in range(num_operations):
                    doc_data = (
                        f"batch-{i}", f"batch_{i}.pdf", f"Batch transaction document {i}",
                        f"/path/batch_{i}.pdf", 1000, "application/pdf",
                        pytest.importorskip("datetime").datetime.now(), None, "{}"
                    )
                    cursor.execute("""
                        INSERT INTO documents (id, filename, content, file_path, file_size, mime_type, created_at, processed_at, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, doc_data)
                cursor.execute("COMMIT")
            except Exception:
                cursor.execute("ROLLBACK")
                raise
            
            batch_time = time.time() - start_time
            batch_rate = num_operations / batch_time
            
            print(f"Transaction performance:")
            print(f"  Individual transactions: {individual_rate:.1f} ops/sec")
            print(f"  Batch transaction: {batch_rate:.1f} ops/sec")
            print(f"  Speedup: {batch_rate / individual_rate:.1f}x")
            
            # Batch transactions should be significantly faster
            assert batch_rate > individual_rate * 5, "Batch transactions not sufficiently faster"
            assert batch_rate > 100, f"Batch transaction rate too low: {batch_rate:.1f} ops/sec"
            
            # Verify data integrity
            total_docs = db.connection.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            expected_total = (num_operations // 10) + num_operations
            assert total_docs == expected_total, f"Data integrity issue: {total_docs} != {expected_total}"
        
        finally:
            db.close()
    
    def test_database_cleanup_and_maintenance(self):
        """Test database cleanup operations."""
        db = MockDatabase()
        
        try:
            # Add test data
            num_docs = 1000
            for i in range(num_docs):
                doc = Document(
                    id=f"cleanup-doc-{i}",
                    filename=f"cleanup_{i}.pdf",
                    content=f"Document {i} for cleanup testing",
                    file_path=f"/path/cleanup_{i}.pdf",
                    file_size=1000,
                    mime_type="application/pdf",
                    created_at=pytest.importorskip("datetime").datetime.now()
                )
                db.insert_document(doc)
                
                # Add chunks for some documents
                if i % 10 == 0:
                    chunks = []
                    for j in range(5):
                        chunk = DocumentChunk(
                            id=f"cleanup-chunk-{i}-{j}",
                            document_id=f"cleanup-doc-{i}",
                            content=f"Chunk {j} of document {i}",
                            chunk_index=j,
                            start_position=j * 50,
                            end_position=(j + 1) * 50,
                            metadata={}
                        )
                        chunks.append(chunk)
                    db.insert_chunks(chunks)
            
            initial_doc_count = len(db.get_documents())
            initial_chunk_count = db.connection.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            
            print(f"Initial state:")
            print(f"  Documents: {initial_doc_count}")
            print(f"  Chunks: {initial_chunk_count}")
            
            # Test bulk deletion performance
            docs_to_delete = [f"cleanup-doc-{i}" for i in range(0, num_docs, 2)]  # Delete every other doc
            
            start_time = time.time()
            for doc_id in docs_to_delete:
                db.delete_document(doc_id)
            
            deletion_time = time.time() - start_time
            deletion_rate = len(docs_to_delete) / deletion_time
            
            final_doc_count = len(db.get_documents())
            final_chunk_count = db.connection.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            
            print(f"After deletion:")
            print(f"  Documents: {final_doc_count}")
            print(f"  Chunks: {final_chunk_count}")
            print(f"  Deletion time: {deletion_time:.2f} seconds")
            print(f"  Deletion rate: {deletion_rate:.1f} docs/sec")
            
            # Verify correct number of documents remain
            expected_remaining = initial_doc_count - len(docs_to_delete)
            assert final_doc_count == expected_remaining
            
            # Verify orphaned chunks were also deleted
            expected_remaining_chunks = initial_chunk_count // 2  # Rough estimate
            assert final_chunk_count <= expected_remaining_chunks
            
            # Performance should be reasonable
            assert deletion_rate > 10, f"Deletion too slow: {deletion_rate:.1f} docs/sec"
            
            # Test database size after cleanup
            db_size_query = "SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()"
            db_size = db.connection.execute(db_size_query).fetchone()[0] / 1024 / 1024  # MB
            
            print(f"Database size after cleanup: {db_size:.1f} MB")
            
            # Database should not be excessively large
            max_expected_size = 50  # MB
            assert db_size < max_expected_size, f"Database too large: {db_size:.1f} MB"
        
        finally:
            db.close()