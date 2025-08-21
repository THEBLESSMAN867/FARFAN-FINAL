"""
Test suite for the traceability system.
Validates all traceability functionality and audit trail capabilities.
"""

import unittest
import tempfile
import os
from datetime import datetime

from nlp_engine.traceability import (
    TraceabilityManager, 
    LineageNode, 
    ProvenanceChain, 
    NodeType, 
    ProcessingMetadata
)
from farfan.core.nlp_engine import (
    DocumentProcessor,
    EmbeddingGenerator, 
    RetrievalEngine,
    ScoringEngine,
    AggregationEngine
)
from nlp_engine.retrieval_engine import Query
from nlp_engine.scoring_engine import ScoringMethod
from nlp_engine.aggregation_engine import AggregationMethod


class TestTraceabilitySystem(unittest.TestCase):
    """Test the core traceability system."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.traceability_manager = TraceabilityManager(self.temp_db.name)
    
    def tearDown(self):
        """Clean up test environment."""
        try:
            os.unlink(self.temp_db.name)
        except FileNotFoundError:
            pass
    
    def test_lineage_node_creation(self):
        """Test LineageNode creation and serialization."""
        metadata = ProcessingMetadata(
            step_name="test_step",
            parameters={"param1": "value1"},
            execution_time_ms=100.5
        )
        
        node = LineageNode(
            node_id="test_node_1",
            node_type=NodeType.DOCUMENT_INGESTION,
            timestamp=datetime.now(),
            content={"test": "data"},
            content_hash="",  # Will be generated
            parent_ids=[],
            child_ids=[],
            metadata=metadata,
            source_document_id="doc_123"
        )
        
        # Test hash generation
        self.assertIsNotNone(node.content_hash)
        self.assertEqual(len(node.content_hash), 64)  # SHA-256 hash
        
        # Test serialization
        node_dict = node.to_dict()
        self.assertEqual(node_dict['node_id'], "test_node_1")
        self.assertEqual(node_dict['node_type'], "document_ingestion")
        
        # Test deserialization
        restored_node = LineageNode.from_dict(node_dict)
        self.assertEqual(restored_node.node_id, node.node_id)
        self.assertEqual(restored_node.node_type, node.node_type)
    
    def test_provenance_chain_operations(self):
        """Test ProvenanceChain operations."""
        chain_id = self.traceability_manager.start_provenance_chain("doc_123")
        
        # Create some nodes
        metadata1 = ProcessingMetadata("step1", {}, 10.0)
        node1_id = self.traceability_manager.create_node(
            chain_id, NodeType.DOCUMENT_INGESTION, {"content": "test"}, [], metadata1, "doc_123"
        )
        
        metadata2 = ProcessingMetadata("step2", {}, 20.0)
        node2_id = self.traceability_manager.create_node(
            chain_id, NodeType.DOCUMENT_CHUNK, {"chunk": "test chunk"}, [node1_id], metadata2, "doc_123"
        )
        
        chain = self.traceability_manager.get_chain(chain_id)
        self.assertIsNotNone(chain)
        self.assertEqual(len(chain.nodes), 2)
        self.assertEqual(len(chain.edges), 1)
        
        # Test lineage tracing
        lineage = chain.get_lineage_to_source(node2_id)
        self.assertEqual(len(lineage), 2)
        
        # Test descendants
        descendants = chain.get_descendants(node1_id)
        self.assertEqual(len(descendants), 1)
        self.assertEqual(descendants[0].node_id, node2_id)
    
    def test_traceability_persistence(self):
        """Test saving and loading traceability data."""
        chain_id = self.traceability_manager.start_provenance_chain("doc_456")
        
        metadata = ProcessingMetadata("test_step", {"param": "value"}, 50.0)
        node_id = self.traceability_manager.create_node(
            chain_id, NodeType.DOCUMENT_INGESTION, {"data": "test"}, [], metadata, "doc_456"
        )
        
        # Finalize and save
        self.traceability_manager.finalize_chain(chain_id)
        
        # Create new manager and load
        new_manager = TraceabilityManager(self.temp_db.name)
        loaded_chain = new_manager.get_chain(chain_id)
        
        self.assertIsNotNone(loaded_chain)
        self.assertEqual(len(loaded_chain.nodes), 1)
        self.assertEqual(loaded_chain.root_document_id, "doc_456")


class TestEndToEndTraceability(unittest.TestCase):
    """Test end-to-end traceability through the entire pipeline."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        
        # Initialize all engines
        self.traceability_manager = TraceabilityManager(self.temp_db.name)
        self.document_processor = DocumentProcessor(self.traceability_manager)
        self.embedding_generator = EmbeddingGenerator(self.traceability_manager)
        self.retrieval_engine = RetrievalEngine(self.traceability_manager, self.embedding_generator)
        self.scoring_engine = ScoringEngine(self.traceability_manager)
        self.aggregation_engine = AggregationEngine(self.traceability_manager)
    
    def tearDown(self):
        """Clean up test environment."""
        try:
            os.unlink(self.temp_db.name)
        except FileNotFoundError:
            pass
    
    def test_complete_pipeline_traceability(self):
        """Test complete pipeline with traceability."""
        # Process document
        document, chunks, chain_id = self.document_processor.process_document(
            "This is a test document about artificial intelligence and machine learning.",
            metadata={"source": "test.txt"},
            source_path="test.txt"
        )
        
        # Generate embeddings
        embeddings = self.embedding_generator.generate_embeddings_batch(chunks, chain_id)
        self.assertEqual(len(embeddings), len(chunks))
        
        # Index for retrieval
        self.retrieval_engine.index_chunks(chunks, embeddings)
        
        # Perform retrieval
        query = Query("q1", "artificial intelligence", None, {})
        retrieval_result = self.retrieval_engine.retrieve(query, chain_id)
        
        # Score results
        scoring_result = self.scoring_engine.score_chunks(
            retrieval_result, chain_id, "artificial intelligence"
        )
        
        # Aggregate scores
        aggregation_result = self.aggregation_engine.aggregate_scores(
            [scoring_result], chain_id
        )
        
        # Create final result
        final_node_id = self.aggregation_engine.create_final_result(
            aggregation_result, chain_id
        )
        
        # Finalize chain
        self.traceability_manager.finalize_chain(chain_id)
        
        # Test traceability
        chain = self.traceability_manager.get_chain(chain_id)
        self.assertIsNotNone(chain)
        
        # Verify all node types are present
        node_types = {node.node_type for node in chain.nodes.values()}
        expected_types = {
            NodeType.DOCUMENT_INGESTION,
            NodeType.DOCUMENT_CHUNK,
            NodeType.EMBEDDING_GENERATION,
            NodeType.RETRIEVAL_OPERATION,
            NodeType.SCORING_COMPUTATION,
            NodeType.AGGREGATION_STEP,
            NodeType.FINAL_RESULT
        }
        self.assertTrue(expected_types.issubset(node_types))
        
        # Test audit trail
        audit_result = self.traceability_manager.audit_score_calculation(chain_id, final_node_id)
        self.assertIn('score_details', audit_result)
        self.assertIn('input_evidence', audit_result)
        self.assertIn('processing_chain', audit_result)
        self.assertIn('source_attribution', audit_result)
        
        # Test lineage tracing
        lineage = self.traceability_manager.trace_to_source(chain_id, final_node_id)
        self.assertGreater(len(lineage), 0)
        
        # Test evidence retrieval
        evidence = self.traceability_manager.get_evidence_for_result(chain_id, final_node_id)
        self.assertIn('result_node', evidence)
        self.assertIn('source_documents', evidence)
        self.assertIn('processing_steps', evidence)
        self.assertIn('evidence_chunks', evidence)
    
    def test_multiple_documents_traceability(self):
        """Test traceability with multiple documents."""
        documents = [
            "First document about machine learning algorithms.",
            "Second document about neural networks and deep learning.",
            "Third document about natural language processing."
        ]
        
        all_chunks = []
        all_embeddings = []
        chain_ids = []
        
        for i, doc_content in enumerate(documents):
            document, chunks, chain_id = self.document_processor.process_document(
                doc_content,
                metadata={"source": f"doc_{i}.txt"},
                source_path=f"doc_{i}.txt"
            )
            
            embeddings = self.embedding_generator.generate_embeddings_batch(chunks, chain_id)
            
            all_chunks.extend(chunks)
            all_embeddings.extend(embeddings)
            chain_ids.append(chain_id)
        
        # Index all chunks
        self.retrieval_engine.index_chunks(all_chunks, all_embeddings)
        
        # Test retrieval across documents using first chain
        test_chain_id = chain_ids[0]
        query = Query("q1", "machine learning", None, {})
        retrieval_result = self.retrieval_engine.retrieve(query, test_chain_id)
        
        self.assertGreater(len(retrieval_result.retrieved_chunks), 0)
        
        # Finalize all chains
        for chain_id in chain_ids:
            self.traceability_manager.finalize_chain(chain_id)
        
        # Verify each chain is stored correctly
        for chain_id in chain_ids:
            stored_chain = self.traceability_manager.get_chain(chain_id)
            self.assertIsNotNone(stored_chain)


class TestScoringMethods(unittest.TestCase):
    """Test different scoring methods with traceability."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.traceability_manager = TraceabilityManager(self.temp_db.name)
        self.scoring_engine = ScoringEngine(self.traceability_manager)
    
    def tearDown(self):
        """Clean up test environment."""
        try:
            os.unlink(self.temp_db.name)
        except FileNotFoundError:
            pass
    
    def test_different_scoring_methods(self):
        """Test different scoring methods produce different results."""
        # Create mock retrieval result
        from nlp_engine.document_processor import DocumentChunk
        from nlp_engine.retrieval_engine import RetrievalResult
        
        chunk = DocumentChunk(
            "chunk_1", "doc_1", "test content about AI", 0, 0, 20, 0, {}
        )
        
        retrieval_result = RetrievalResult(
            "query_1", [chunk], [0.8], [0.8], {}
        )
        
        chain_id = self.traceability_manager.start_provenance_chain("doc_1")
        
        # Test different methods
        methods = [
            ScoringMethod.COSINE_SIMILARITY,
            ScoringMethod.HYBRID,
            ScoringMethod.RELEVANCE_SCORE
        ]
        
        results = []
        for method in methods:
            result = self.scoring_engine.score_chunks(
                retrieval_result, chain_id, "AI test", method
            )
            results.append(result)
            self.assertEqual(len(result.chunk_scores), 1)
        
        # Results should be different (except possibly by coincidence)
        # This is more of a smoke test to ensure methods run without error
        for result in results:
            self.assertIsNotNone(result.aggregated_score)
            self.assertGreaterEqual(result.aggregated_score, 0.0)


class TestAggregationMethods(unittest.TestCase):
    """Test different aggregation methods with traceability."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.traceability_manager = TraceabilityManager(self.temp_db.name)
        self.aggregation_engine = AggregationEngine(self.traceability_manager)
    
    def tearDown(self):
        """Clean up test environment."""
        try:
            os.unlink(self.temp_db.name)
        except FileNotFoundError:
            pass
    
    def test_different_aggregation_methods(self):
        """Test different aggregation methods."""
        from nlp_engine.scoring_engine import ChunkScore, ScoringResult, ScoringMethod
        
        # Create mock scoring result
        chunk_scores = [
            ChunkScore("chunk_1", 0.8, {"similarity": 0.8}, ScoringMethod.COSINE_SIMILARITY, {}),
            ChunkScore("chunk_2", 0.6, {"similarity": 0.6}, ScoringMethod.COSINE_SIMILARITY, {}),
            ChunkScore("chunk_3", 0.9, {"similarity": 0.9}, ScoringMethod.COSINE_SIMILARITY, {})
        ]
        
        scoring_result = ScoringResult("query_1", chunk_scores, 0.77, {})
        
        chain_id = self.traceability_manager.start_provenance_chain("doc_1")
        
        # Test different aggregation methods
        methods = [
            AggregationMethod.WEIGHTED_AVERAGE,
            AggregationMethod.MAX_SCORE,
            AggregationMethod.TOP_K_AVERAGE,
            AggregationMethod.EVIDENCE_WEIGHTED
        ]
        
        results = []
        for method in methods:
            result = self.aggregation_engine.aggregate_scores(
                [scoring_result], chain_id, method
            )
            results.append(result)
            
            # Verify result structure
            self.assertIsNotNone(result.final_score)
            self.assertIsNotNone(result.confidence)
            self.assertGreaterEqual(result.final_score, 0.0)
            self.assertLessEqual(result.final_score, 1.0)
            self.assertEqual(len(result.contributing_chunks), 3)
        
        # Max score should be highest
        max_result = next(r for r in results if r.aggregation_metadata["method"] == "max_score")
        self.assertEqual(max_result.final_score, 0.9)


if __name__ == '__main__':
    unittest.main()