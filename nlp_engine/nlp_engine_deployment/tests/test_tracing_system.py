#!/usr/bin/env python3
"""
Test suite for the comprehensive tracing system.
"""

import unittest
import tempfile
import os
import json
from pathlib import Path
from typing import Dict, Any

from farfan.microservices.tracing import TraceManager, TraceEventType, TraceEvent, DataLineage
from farfan.adapters.processing import (
    DocumentProcessor,
    ChunkExtractor, 
    EmbeddingGenerator,
    EvidenceRetriever,
    Scorer,
    ReportCompiler
)


class TestTraceManager(unittest.TestCase):
    """Test cases for TraceManager functionality."""
    
    def setUp(self):
        """Set up test environment."""
        # Clear any existing traces
        self.trace_manager = TraceManager()
        self.trace_manager.clear_traces()
    
    def test_singleton_pattern(self):
        """Test that TraceManager follows singleton pattern."""
        tm1 = TraceManager()
        tm2 = TraceManager()
        self.assertIs(tm1, tm2, "TraceManager should be singleton")
    
    def test_trace_lifecycle(self):
        """Test basic trace creation and completion."""
        trace_id = self.trace_manager.start_trace(
            TraceEventType.DOCUMENT_INGESTION,
            metadata={"test": "data"}
        )
        
        self.assertIsNotNone(trace_id)
        self.assertTrue(len(trace_id) > 0)
        
        # End trace
        self.trace_manager.end_trace(trace_id, "success")
        
        # Verify trace was recorded
        events = self.trace_manager._events
        self.assertIn(trace_id, events)
        
        event = events[trace_id]
        self.assertEqual(event.status, "success")
        self.assertEqual(event.event_type, TraceEventType.DOCUMENT_INGESTION)
        self.assertEqual(event.metadata["test"], "data")
    
    def test_trace_context_manager(self):
        """Test trace context manager functionality."""
        with self.trace_manager.trace_context(
            TraceEventType.CHUNK_EXTRACTION,
            metadata={"chunks": 5}
        ) as trace_id:
            self.assertIsNotNone(trace_id)
            # Verify trace is active
            self.assertEqual(self.trace_manager.get_current_trace_id(), trace_id)
        
        # Verify trace was completed
        event = self.trace_manager._events[trace_id]
        self.assertEqual(event.status, "success")
    
    def test_parent_child_relationships(self):
        """Test parent-child trace relationships."""
        parent_id = self.trace_manager.start_trace(TraceEventType.DOCUMENT_INGESTION)
        child_id = self.trace_manager.start_trace(
            TraceEventType.CHUNK_EXTRACTION, 
            parent_trace_id=parent_id
        )
        
        self.trace_manager.end_trace(child_id, "success")
        self.trace_manager.end_trace(parent_id, "success")
        
        # Verify relationship
        self.assertIn(parent_id, self.trace_manager._parent_child_map)
        self.assertIn(child_id, self.trace_manager._parent_child_map[parent_id])
    
    def test_lineage_creation_and_updates(self):
        """Test data lineage tracking."""
        trace_id = self.trace_manager.start_trace(TraceEventType.DOCUMENT_INGESTION)
        
        # Create lineage
        self.trace_manager.create_lineage(
            trace_id, 
            "test_document.txt", 
            "introduction"
        )
        
        # Update lineage
        self.trace_manager.update_lineage(
            trace_id,
            chunk_ids=["chunk_1", "chunk_2"],
            embedding_ids=["embed_1"]
        )
        
        # Verify lineage
        lineage = self.trace_manager.get_lineage(trace_id)
        self.assertIsNotNone(lineage)
        self.assertEqual(lineage.source_document, "test_document.txt")
        self.assertEqual(lineage.document_section, "introduction")
        self.assertEqual(len(lineage.chunk_ids), 2)
        self.assertEqual(len(lineage.embedding_ids), 1)
        
        self.trace_manager.end_trace(trace_id, "success")
    
    def test_trace_export(self):
        """Test trace data export functionality."""
        trace_id = self.trace_manager.start_trace(
            TraceEventType.SCORING_CALCULATION,
            metadata={"score": 0.85}
        )
        self.trace_manager.create_lineage(trace_id, "test.txt", "results")
        self.trace_manager.end_trace(trace_id, "success")
        
        # Export traces
        export_data = self.trace_manager.export_traces("json")
        self.assertIsInstance(export_data, str)
        
        # Verify export is valid JSON
        parsed_data = json.loads(export_data)
        self.assertIn("events", parsed_data)
        self.assertIn("lineage", parsed_data)
        self.assertIn("parent_child_map", parsed_data)


class TestProcessingModulesTracing(unittest.TestCase):
    """Test tracing integration in processing modules."""
    
    def setUp(self):
        """Set up test environment."""
        self.trace_manager = TraceManager()
        self.trace_manager.clear_traces()
        
        # Create temporary test document
        self.temp_dir = Path(tempfile.mkdtemp())
        self.test_doc_path = self.temp_dir / "test_document.txt"
        
        with open(self.test_doc_path, 'w') as f:
            f.write("""
            Executive Summary
            This is a test document for tracing validation.
            It contains multiple sections for comprehensive testing.
            
            Introduction
            The document will be processed through the complete pipeline.
            Each stage should generate proper trace events.
            
            Results
            Expected results include proper lineage tracking.
            All processing stages should be traced.
            """)
    
    def tearDown(self):
        """Clean up test environment."""
        # Remove temporary files
        if self.temp_dir.exists():
            for file in self.temp_dir.iterdir():
                file.unlink()
            self.temp_dir.rmdir()
    
    def test_document_processor_tracing(self):
        """Test document processor trace integration."""
        processor = DocumentProcessor()
        
        # Test single document ingestion
        result = processor.ingest_document(str(self.test_doc_path))
        
        self.assertIn("trace_id", result)
        trace_id = result["trace_id"]
        self.assertIsNotNone(trace_id)
        
        # Verify trace was created
        events = self.trace_manager._events
        self.assertIn(trace_id, events)
        
        event = events[trace_id]
        self.assertEqual(event.event_type, TraceEventType.DOCUMENT_INGESTION)
        
        # Verify lineage was created
        lineage = self.trace_manager.get_lineage(trace_id)
        self.assertIsNotNone(lineage)
        self.assertEqual(lineage.document_section, "full_document")
    
    def test_section_processing_tracing(self):
        """Test section-specific processing trace integration."""
        processor = DocumentProcessor()
        
        sections = ["Executive Summary", "Introduction", "Results"]
        results = processor.ingest_document_sections(str(self.test_doc_path), sections)
        
        self.assertEqual(len(results), len(sections))
        
        for i, result in enumerate(results):
            self.assertIn("trace_id", result)
            self.assertEqual(result["section"], sections[i])
            
            # Verify lineage
            lineage = self.trace_manager.get_lineage(result["trace_id"])
            self.assertIsNotNone(lineage)
            self.assertEqual(lineage.document_section, sections[i])
    
    def test_chunk_extraction_tracing(self):
        """Test chunk extraction trace integration."""
        processor = DocumentProcessor()
        extractor = ChunkExtractor(default_chunk_size=100, overlap=20)
        
        # First ingest document
        document = processor.ingest_document(str(self.test_doc_path))
        
        # Extract chunks
        chunks = extractor.extract_chunks(document, chunk_size=150)
        
        self.assertGreater(len(chunks), 0)
        
        for chunk in chunks:
            self.assertIn("trace_id", chunk)
            self.assertIn("source_trace_id", chunk)
            
            # Verify trace exists
            trace_id = chunk["trace_id"]
            self.assertIn(trace_id, self.trace_manager._events)
            
            event = self.trace_manager._events[trace_id]
            self.assertEqual(event.event_type, TraceEventType.CHUNK_EXTRACTION)
    
    def test_embedding_generation_tracing(self):
        """Test embedding generation trace integration."""
        processor = DocumentProcessor()
        extractor = ChunkExtractor(default_chunk_size=100)
        generator = EmbeddingGenerator(embedding_dim=128)
        
        # Process document through pipeline
        document = processor.ingest_document(str(self.test_doc_path))
        chunks = extractor.extract_chunks(document)
        embeddings = generator.generate_embeddings(chunks[:3])  # Test first 3 chunks
        
        self.assertEqual(len(embeddings), 3)
        
        for embedding in embeddings:
            self.assertIn("trace_id", embedding)
            self.assertIn("embedding_id", embedding)
            self.assertIn("embedding", embedding)
            
            # Verify trace
            trace_id = embedding["trace_id"]
            event = self.trace_manager._events[trace_id]
            self.assertEqual(event.event_type, TraceEventType.EMBEDDING_GENERATION)
    
    def test_evidence_retrieval_tracing(self):
        """Test evidence retrieval trace integration."""
        processor = DocumentProcessor()
        extractor = ChunkExtractor(default_chunk_size=100)
        generator = EmbeddingGenerator(embedding_dim=128)
        retriever = EvidenceRetriever(top_k=5, similarity_threshold=0.5)
        
        # Process through pipeline
        document = processor.ingest_document(str(self.test_doc_path))
        chunks = extractor.extract_chunks(document)
        embeddings = generator.generate_embeddings(chunks)
        query_embedding = generator.generate_query_embedding("test query")
        
        # Retrieve evidence
        evidence = retriever.retrieve_evidence(query_embedding, embeddings)
        
        self.assertGreater(len(evidence), 0)
        
        for evidence_item in evidence:
            self.assertIn("trace_id", evidence_item)
            self.assertIn("evidence_id", evidence_item)
            self.assertIn("similarity_score", evidence_item)
            
            # Verify trace
            trace_id = evidence_item["trace_id"]
            event = self.trace_manager._events[trace_id]
            self.assertEqual(event.event_type, TraceEventType.EVIDENCE_RETRIEVAL)
    
    def test_scoring_tracing(self):
        """Test scoring calculation trace integration."""
        # Set up data pipeline
        processor = DocumentProcessor()
        extractor = ChunkExtractor(default_chunk_size=100)
        generator = EmbeddingGenerator(embedding_dim=128)
        retriever = EvidenceRetriever(top_k=5, similarity_threshold=0.5)
        scorer = Scorer()
        
        # Process through pipeline
        document = processor.ingest_document(str(self.test_doc_path))
        chunks = extractor.extract_chunks(document)
        embeddings = generator.generate_embeddings(chunks)
        query_embedding = generator.generate_query_embedding("test performance query")
        evidence = retriever.retrieve_evidence(query_embedding, embeddings)
        
        # Score evidence
        scored_evidence = scorer.calculate_relevance_scores(
            evidence,
            {"query": "test performance query"},
            scoring_method="weighted"
        )
        
        self.assertEqual(len(scored_evidence), len(evidence))
        
        for scored_item in scored_evidence:
            self.assertIn("score_trace_id", scored_item)
            self.assertIn("score_id", scored_item)
            self.assertIn("relevance_score", scored_item)
            
            # Verify trace
            trace_id = scored_item["score_trace_id"]
            event = self.trace_manager._events[trace_id]
            self.assertEqual(event.event_type, TraceEventType.SCORING_CALCULATION)
    
    def test_report_compilation_tracing(self):
        """Test report compilation trace integration."""
        # Set up complete pipeline
        processor = DocumentProcessor()
        extractor = ChunkExtractor(default_chunk_size=100)
        generator = EmbeddingGenerator(embedding_dim=128)
        retriever = EvidenceRetriever(top_k=5, similarity_threshold=0.5)
        scorer = Scorer()
        compiler = ReportCompiler()
        
        # Process through pipeline
        document = processor.ingest_document(str(self.test_doc_path))
        chunks = extractor.extract_chunks(document)
        embeddings = generator.generate_embeddings(chunks)
        query_embedding = generator.generate_query_embedding("test query")
        evidence = retriever.retrieve_evidence(query_embedding, embeddings)
        scored_evidence = scorer.calculate_relevance_scores(evidence, {"query": "test query"})
        aggregate_scores = scorer.calculate_aggregate_scores(scored_evidence)
        
        # Compile report
        report = compiler.compile_final_report(
            scored_evidence,
            aggregate_scores,
            {"query": "test query"},
            {"include_lineage": True}
        )
        
        self.assertIn("trace_id", report)
        self.assertIn("report_id", report)
        self.assertIn("lineage_trace", report)
        
        # Verify trace
        trace_id = report["trace_id"]
        event = self.trace_manager._events[trace_id]
        self.assertEqual(event.event_type, TraceEventType.REPORT_COMPILATION)
        
        # Verify lineage was created
        lineage = self.trace_manager.get_lineage(trace_id)
        self.assertIsNotNone(lineage)


class TestEndToEndLineageTracking(unittest.TestCase):
    """Test complete end-to-end lineage tracking through the pipeline."""
    
    def setUp(self):
        """Set up test environment."""
        self.trace_manager = TraceManager()
        self.trace_manager.clear_traces()
        
        # Create test documents
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Document 1
        self.doc1_path = self.temp_dir / "doc1.txt"
        with open(self.doc1_path, 'w') as f:
            f.write("""
            Executive Summary
            Performance improvements are critical for system success.
            Current response time is 500ms, target is 200ms.
            
            Results
            Performance testing shows 40% improvement with new architecture.
            Response time reduced from 500ms to 300ms in initial tests.
            """)
        
        # Document 2
        self.doc2_path = self.temp_dir / "doc2.txt"
        with open(self.doc2_path, 'w') as f:
            f.write("""
            Executive Summary
            System requirements specify high performance standards.
            
            Results
            Requirements include sub-200ms response time.
            Scalability target is 10,000 concurrent users.
            """)
    
    def tearDown(self):
        """Clean up test environment."""
        if self.temp_dir.exists():
            for file in self.temp_dir.iterdir():
                file.unlink()
            self.temp_dir.rmdir()
    
    def test_complete_pipeline_lineage(self):
        """Test complete lineage tracking through entire pipeline."""
        # Initialize all components
        processor = DocumentProcessor()
        extractor = ChunkExtractor(default_chunk_size=200, overlap=50)
        generator = EmbeddingGenerator(embedding_dim=256)
        retriever = EvidenceRetriever(top_k=8, similarity_threshold=0.6)
        scorer = Scorer()
        compiler = ReportCompiler()
        
        # Process documents
        doc_paths = [str(self.doc1_path), str(self.doc2_path)]
        documents = []
        
        for path in doc_paths:
            doc_sections = processor.ingest_document_sections(
                path, ["Executive Summary", "Results"]
            )
            documents.extend(doc_sections)
        
        # Extract chunks
        all_chunks = []
        for document in documents:
            chunks = extractor.extract_chunks(document)
            all_chunks.extend(chunks)
        
        # Generate embeddings
        embeddings = generator.generate_embeddings(all_chunks)
        query_embedding = generator.generate_query_embedding("performance requirements response time")
        
        # Retrieve evidence
        evidence = retriever.retrieve_evidence(query_embedding, embeddings)
        
        # Score evidence
        scored_evidence = scorer.calculate_relevance_scores(
            evidence, 
            {"query": "performance requirements response time"}
        )
        aggregate_scores = scorer.calculate_aggregate_scores(scored_evidence)
        
        # Compile final report
        final_report = compiler.compile_final_report(
            scored_evidence,
            aggregate_scores,
            {"query": "performance requirements response time"},
            {"include_lineage": True, "include_statistics": True}
        )
        
        # Verify complete lineage
        self.assertIn("lineage_trace", final_report)
        lineage_info = final_report["lineage_trace"]
        
        # Should have traces for all processing stages
        expected_stages = [
            "document_ingestion",
            "chunk_extraction", 
            "embedding_generation",
            "evidence_retrieval",
            "scoring_calculation",
            "report_compilation"
        ]
        
        processing_stages = lineage_info.get("processing_stages", [])
        for stage in expected_stages:
            self.assertIn(stage, processing_stages, f"Missing processing stage: {stage}")
        
        # Verify source lineage
        report_trace_id = final_report["trace_id"]
        source_lineage = self.trace_manager.get_source_lineage(report_trace_id)
        
        self.assertGreater(len(source_lineage), 0, "Source lineage should not be empty")
        
        # Verify we can trace back to original documents
        source_documents = set()
        for step in source_lineage:
            if step.get("source_document"):
                source_documents.add(step["source_document"])
        
        # Should include both test documents
        self.assertGreater(len(source_documents), 0, "Should trace back to source documents")
        
        # Verify evidence can be traced to sources
        evidence_details = final_report["detailed_findings"]["evidence_details"]
        self.assertGreater(len(evidence_details), 0, "Should have evidence details")
        
        for evidence_item in evidence_details:
            self.assertIn("evidence_id", evidence_item)
            self.assertIn("source_document", evidence_item)
            self.assertIsNotNone(evidence_item["source_document"])
        
        # Test trace tree structure
        trace_tree = self.trace_manager.get_trace_tree(report_trace_id)
        self.assertIn("event", trace_tree)
        self.assertIn("children", trace_tree)
        
        # Verify processing statistics
        processing_stats = final_report["processing_stats"]
        self.assertIn("unique_chunks", processing_stats)
        self.assertIn("unique_embeddings", processing_stats)
        self.assertIn("unique_evidence", processing_stats)
        self.assertIn("unique_scores", processing_stats)
        
        self.assertGreater(processing_stats["unique_chunks"], 0)
        self.assertGreater(processing_stats["unique_embeddings"], 0)
        self.assertGreater(processing_stats["unique_evidence"], 0)
        self.assertGreater(processing_stats["unique_scores"], 0)


if __name__ == "__main__":
    # Run all tests
    unittest.main(verbosity=2)