"""
Test suite for the DocumentStore class.

Tests both MongoDB and ChromaDB integration, data consistency,
and various query patterns.
"""

import os
import shutil
import tempfile
import time
import unittest
from datetime import datetime
from typing import List

import numpy as np
from document_store import DocumentStore, DocumentChunk, ScoringResult


class TestDocumentStore(unittest.TestCase):
    """Test cases for DocumentStore functionality."""
    
    def setUp(self):
        """Set up test environment with temporary databases."""
        # Create temporary directory for ChromaDB
        self.temp_dir = tempfile.mkdtemp()
        self.chroma_path = os.path.join(self.temp_dir, "test_chroma")
        
        # Initialize DocumentStore with test databases
        self.store = DocumentStore(
            mongo_uri="mongodb://localhost:27017",
            mongo_db_name="test_document_store",
            chroma_persist_directory=self.chroma_path
        )
        
        # Clean up any existing test data
        self.store.mongo_db.chunks.delete_many({})
        self.store.mongo_db.scores.delete_many({})
        
        # Clear ChromaDB collection
        try:
            self.store.chroma_collection.delete()
        except Exception as e:
            from ingestion_engine.exception_telemetry import log_structured_exception
            log_structured_exception(
                type(e), e, e.__traceback__,
                context={
                    "collection_available": hasattr(self.store, 'chroma_collection'),
                    "store_available": hasattr(self, 'store')
                },
                component="test_document_store",
                operation="clear_chroma_collection"
            )
    
    def tearDown(self):
        """Clean up test environment."""
        # Clean up test data
        self.store.mongo_db.chunks.delete_many({})
        self.store.mongo_db.scores.delete_many({})
        
        # Close connections
        self.store.close()
        
        # Remove temporary directory
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_store_document_chunk(self):
        """Test storing document chunks."""
        chunk_id = self.store.store_document_chunk(
            document_id="doc1",
            chunk_index=0,
            content="This is a test document chunk.",
            metadata={"source": "test", "category": "example"}
        )
        
        self.assertIsInstance(chunk_id, str)
        
        # Verify storage in MongoDB
        mongo_doc = self.store.chunks_collection.find_one({"id": chunk_id})
        self.assertIsNotNone(mongo_doc)
        self.assertEqual(mongo_doc["document_id"], "doc1")
        self.assertEqual(mongo_doc["content"], "This is a test document chunk.")
        
        # Verify storage in ChromaDB
        chroma_results = self.store.chroma_collection.get(ids=[chunk_id])
        self.assertEqual(len(chroma_results["ids"]), 1)
        self.assertEqual(chroma_results["documents"][0], "This is a test document chunk.")
    
    def test_store_multiple_chunks(self):
        """Test storing multiple chunks for the same document."""
        chunks_data = [
            ("First chunk of the document.", {"section": "intro"}),
            ("Second chunk with more content.", {"section": "body"}),
            ("Final chunk of the document.", {"section": "conclusion"})
        ]
        
        chunk_ids = []
        for i, (content, metadata) in enumerate(chunks_data):
            chunk_id = self.store.store_document_chunk(
                document_id="doc2",
                chunk_index=i,
                content=content,
                metadata=metadata
            )
            chunk_ids.append(chunk_id)
        
        self.assertEqual(len(chunk_ids), 3)
        
        # Verify retrieval by document ID
        chunks = self.store.get_document_chunks("doc2")
        self.assertEqual(len(chunks), 3)
        
        # Verify order is maintained
        for i, chunk in enumerate(chunks):
            self.assertEqual(chunk.chunk_index, i)
            self.assertEqual(chunk.content, chunks_data[i][0])
    
    def test_store_scoring_result(self):
        """Test storing scoring results."""
        # First store a chunk
        chunk_id = self.store.store_document_chunk(
            document_id="doc3",
            chunk_index=0,
            content="Content for scoring test."
        )
        
        # Store scoring result
        score_id = self.store.store_scoring_result(
            document_id="doc3",
            chunk_id=chunk_id,
            score_type="relevance",
            score_value=0.85,
            dimensions={"precision": 0.9, "recall": 0.8},
            evidence_classification="empirical",
            normative_references=["ref1", "ref2"]
        )
        
        self.assertIsInstance(score_id, str)
        
        # Verify storage
        stored_score = self.store.scores_collection.find_one({"id": score_id})
        self.assertIsNotNone(stored_score)
        self.assertEqual(stored_score["score_value"], 0.85)
        self.assertEqual(stored_score["evidence_classification"], "empirical")
        self.assertEqual(len(stored_score["normative_references"]), 2)
    
    def test_semantic_search(self):
        """Test semantic search functionality."""
        # Store test documents
        test_docs = [
            "Machine learning is a subset of artificial intelligence.",
            "Deep learning uses neural networks with multiple layers.",
            "Natural language processing helps computers understand text.",
            "Computer vision enables machines to interpret visual information."
        ]
        
        chunk_ids = []
        for i, content in enumerate(test_docs):
            chunk_id = self.store.store_document_chunk(
                document_id=f"doc_{i}",
                chunk_index=0,
                content=content,
                metadata={"topic": "AI" if i < 2 else "NLP"}
            )
            chunk_ids.append(chunk_id)
        
        # Wait a moment for ChromaDB indexing
        time.sleep(1)
        
        # Perform semantic search
        results_ids, documents, metadatas, distances = self.store.semantic_search(
            query="artificial intelligence and neural networks",
            n_results=2
        )
        
        self.assertEqual(len(results_ids), 2)
        self.assertEqual(len(documents), 2)
        self.assertIsNotNone(distances)
        
        # Results should be ordered by similarity
        self.assertTrue(distances[0] <= distances[1])
    
    def test_metadata_filtering(self):
        """Test semantic search with metadata filtering."""
        # Store documents with different metadata
        docs_with_metadata = [
            ("AI content about machine learning", {"category": "AI", "level": "basic"}),
            ("Advanced AI research paper", {"category": "AI", "level": "advanced"}),
            ("Basic programming tutorial", {"category": "programming", "level": "basic"}),
            ("Advanced programming concepts", {"category": "programming", "level": "advanced"})
        ]
        
        for i, (content, metadata) in enumerate(docs_with_metadata):
            self.store.store_document_chunk(
                document_id=f"filtered_doc_{i}",
                chunk_index=0,
                content=content,
                metadata=metadata
            )
        
        time.sleep(1)
        
        # Search with metadata filter
        results_ids, documents, metadatas, _ = self.store.semantic_search(
            query="programming",
            where={"category": "programming"},
            n_results=5
        )
        
        # Should only return programming-related documents
        for metadata in metadatas:
            self.assertEqual(metadata["category"], "programming")
    
    def test_get_scoring_results(self):
        """Test querying scoring results."""
        # Setup test data
        chunk_id1 = self.store.store_document_chunk("doc4", 0, "Test content 1")
        chunk_id2 = self.store.store_document_chunk("doc4", 1, "Test content 2")
        
        # Store various scoring results
        self.store.store_scoring_result(
            "doc4", chunk_id1, "relevance", 0.9,
            evidence_classification="empirical"
        )
        self.store.store_scoring_result(
            "doc4", chunk_id2, "relevance", 0.7,
            evidence_classification="theoretical"
        )
        self.store.store_scoring_result(
            "doc4", chunk_id1, "quality", 0.8,
            evidence_classification="empirical"
        )
        
        # Test various queries
        all_results = self.store.get_scoring_results(document_id="doc4")
        self.assertEqual(len(all_results), 3)
        
        relevance_results = self.store.get_scoring_results(
            document_id="doc4", 
            score_type="relevance"
        )
        self.assertEqual(len(relevance_results), 2)
        
        high_score_results = self.store.get_scoring_results(
            document_id="doc4", 
            min_score=0.85
        )
        self.assertEqual(len(high_score_results), 1)
        
        empirical_results = self.store.get_scoring_results(
            document_id="doc4", 
            evidence_classification="empirical"
        )
        self.assertEqual(len(empirical_results), 2)
    
    def test_complex_query(self):
        """Test complex queries combining semantic search and scoring filters."""
        # Setup comprehensive test data
        test_data = [
            {
                "content": "Machine learning algorithms for data analysis",
                "metadata": {"domain": "ML"},
                "scores": [
                    ("relevance", 0.95, "empirical", ["ref1"]),
                    ("quality", 0.88, "empirical", ["ref1", "ref2"])
                ]
            },
            {
                "content": "Statistical methods in machine learning",
                "metadata": {"domain": "ML"},
                "scores": [
                    ("relevance", 0.75, "theoretical", ["ref3"]),
                    ("quality", 0.92, "theoretical", ["ref3"])
                ]
            },
            {
                "content": "Deep learning neural network architectures",
                "metadata": {"domain": "DL"},
                "scores": [
                    ("relevance", 0.85, "empirical", ["ref2"]),
                ]
            }
        ]
        
        # Store test data
        for i, data in enumerate(test_data):
            doc_id = f"complex_doc_{i}"
            chunk_id = self.store.store_document_chunk(
                document_id=doc_id,
                chunk_index=0,
                content=data["content"],
                metadata=data["metadata"]
            )
            
            for score_type, score_value, evidence_class, norm_refs in data["scores"]:
                self.store.store_scoring_result(
                    document_id=doc_id,
                    chunk_id=chunk_id,
                    score_type=score_type,
                    score_value=score_value,
                    evidence_classification=evidence_class,
                    normative_references=norm_refs
                )
        
        time.sleep(1)
        
        # Perform complex query
        results = self.store.complex_query(
            semantic_query="machine learning",
            evidence_classifications=["empirical"],
            min_score=0.85,
            limit=10
        )
        
        self.assertGreater(len(results), 0)
        
        # Verify results structure
        for result in results:
            self.assertIn("chunk", result)
            self.assertIn("scoring", result)
            self.assertGreaterEqual(result["scoring"]["score_value"], 0.85)
            self.assertEqual(result["scoring"]["evidence_classification"], "empirical")
    
    def test_update_chunk_metadata(self):
        """Test updating chunk metadata in both databases."""
        # Store initial chunk
        chunk_id = self.store.store_document_chunk(
            document_id="doc5",
            chunk_index=0,
            content="Content to be updated",
            metadata={"version": 1, "status": "draft"}
        )
        
        time.sleep(1)
        
        # Update metadata
        new_metadata = {"version": 2, "status": "published", "author": "test"}
        success = self.store.update_chunk_metadata(chunk_id, new_metadata)
        self.assertTrue(success)
        
        # Verify MongoDB update
        mongo_doc = self.store.chunks_collection.find_one({"id": chunk_id})
        self.assertEqual(mongo_doc["metadata"], new_metadata)
        
        # Verify ChromaDB update
        chroma_results = self.store.chroma_collection.get(
            ids=[chunk_id],
            include=["metadatas"]
        )
        chroma_metadata = chroma_results["metadatas"][0]
        self.assertEqual(chroma_metadata["version"], "2")  # ChromaDB converts to string
        self.assertEqual(chroma_metadata["status"], "published")
        self.assertEqual(chroma_metadata["author"], "test")
    
    def test_delete_document(self):
        """Test document deletion from both databases."""
        # Store test document with multiple chunks and scores
        doc_id = "doc_to_delete"
        chunk_ids = []
        
        for i in range(3):
            chunk_id = self.store.store_document_chunk(
                document_id=doc_id,
                chunk_index=i,
                content=f"Chunk {i} content"
            )
            chunk_ids.append(chunk_id)
            
            # Add scoring result
            self.store.store_scoring_result(
                document_id=doc_id,
                chunk_id=chunk_id,
                score_type="relevance",
                score_value=0.8
            )
        
        # Verify data exists
        self.assertEqual(len(self.store.get_document_chunks(doc_id)), 3)
        self.assertEqual(len(self.store.get_scoring_results(document_id=doc_id)), 3)
        
        # Delete document
        deletion_stats = self.store.delete_document(doc_id)
        self.assertEqual(deletion_stats["chunks_deleted"], 3)
        self.assertEqual(deletion_stats["scores_deleted"], 3)
        
        # Verify deletion
        self.assertEqual(len(self.store.get_document_chunks(doc_id)), 0)
        self.assertEqual(len(self.store.get_scoring_results(document_id=doc_id)), 0)
        
        # Verify ChromaDB deletion
        chroma_results = self.store.chroma_collection.get(ids=chunk_ids)
        self.assertEqual(len(chroma_results["ids"]), 0)
    
    def test_collection_stats(self):
        """Test collection statistics."""
        # Store some test data
        for i in range(5):
            chunk_id = self.store.store_document_chunk(
                document_id=f"stats_doc_{i // 2}",  # Create 3 unique documents
                chunk_index=i % 2,
                content=f"Stats test content {i}"
            )
            
            self.store.store_scoring_result(
                document_id=f"stats_doc_{i // 2}",
                chunk_id=chunk_id,
                score_type="test",
                score_value=0.5
            )
        
        stats = self.store.get_collection_stats()
        
        self.assertEqual(stats["total_chunks"], 5)
        self.assertEqual(stats["total_scores"], 5)
        self.assertEqual(stats["unique_documents"], 3)
        self.assertEqual(stats["chroma_collection_count"], 5)
    
    def test_data_consistency(self):
        """Test data consistency between MongoDB and ChromaDB."""
        # Store a chunk
        chunk_id = self.store.store_document_chunk(
            document_id="consistency_doc",
            chunk_index=0,
            content="Testing data consistency",
            metadata={"test": "consistency"}
        )
        
        # Retrieve from MongoDB
        mongo_chunk = self.store.get_chunk_by_id(chunk_id)
        self.assertIsNotNone(mongo_chunk)
        
        # Retrieve from ChromaDB
        chroma_results = self.store.chroma_collection.get(
            ids=[chunk_id],
            include=["documents", "metadatas"]
        )
        
        # Verify consistency
        self.assertEqual(len(chroma_results["ids"]), 1)
        self.assertEqual(chroma_results["documents"][0], mongo_chunk.content)
        self.assertEqual(chroma_results["metadatas"][0]["document_id"], mongo_chunk.document_id)


if __name__ == "__main__":
    unittest.main()