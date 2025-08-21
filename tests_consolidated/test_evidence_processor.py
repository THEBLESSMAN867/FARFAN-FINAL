"""
Test suite for the evidence processing system.
"""

import unittest
from datetime import datetime
from evidence_processor import (
    EvidenceProcessor, CitationFormatter, EvidenceScoringSystem,
    StructuredEvidence, EvidenceChunk, SourceMetadata, Citation,
    EvidenceType, ConfidenceLevel, ScoringMetrics
)


class TestEvidenceChunk(unittest.TestCase):
    """Test cases for EvidenceChunk class."""
    
    def test_evidence_chunk_creation(self):
        chunk = EvidenceChunk(
            chunk_id="test_001",
            text="This is a test evidence chunk.",
            context_before="Before context",
            context_after="After context"
        )
        
        self.assertEqual(chunk.chunk_id, "test_001")
        self.assertEqual(chunk.text, "This is a test evidence chunk.")
        self.assertEqual(chunk.context_before, "Before context")
        self.assertEqual(chunk.context_after, "After context")


class TestSourceMetadata(unittest.TestCase):
    """Test cases for SourceMetadata class."""
    
    def test_source_metadata_creation(self):
        metadata = SourceMetadata(
            document_id="doc_001",
            title="Test Document",
            author="Test Author",
            publication_date=datetime(2023, 1, 1),
            page_number=10
        )
        
        self.assertEqual(metadata.document_id, "doc_001")
        self.assertEqual(metadata.title, "Test Document")
        self.assertEqual(metadata.author, "Test Author")
        self.assertEqual(metadata.page_number, 10)


class TestCitationFormatter(unittest.TestCase):
    """Test cases for CitationFormatter class."""
    
    def setUp(self):
        self.formatter = CitationFormatter()
        self.sample_metadata = SourceMetadata(
            document_id="doc_001",
            title="Sample Document",
            author="John Doe",
            publication_date=datetime(2023, 5, 15),
            page_number=25,
            section_header="Introduction"
        )
    
    def test_create_citation(self):
        citation = self.formatter.create_citation(self.sample_metadata)
        
        self.assertIsInstance(citation, Citation)
        self.assertTrue(citation.citation_id.startswith("cite_"))
        self.assertIn("John Doe", citation.formatted_reference)
        self.assertIn("Sample Document", citation.formatted_reference)
    
    def test_apa_format(self):
        citation = self.formatter.create_citation(self.sample_metadata)
        apa = citation.to_apa_format()
        
        self.assertIn("John Doe", apa)
        self.assertIn("(2023)", apa)
        self.assertIn("Sample Document", apa)
    
    def test_mla_format(self):
        citation = self.formatter.create_citation(self.sample_metadata)
        mla = citation.to_mla_format()
        
        self.assertIn("John Doe", mla)
        self.assertIn("Sample Document", mla)
        self.assertIn("2023", mla)
    
    def test_inline_citation(self):
        citation = self.formatter.create_citation(self.sample_metadata)
        
        self.assertEqual(citation.inline_citation, "(Doe, 2023, p. 25)")
    
    def test_short_reference(self):
        citation = self.formatter.create_citation(self.sample_metadata)
        
        self.assertEqual(citation.short_reference, "Doe 2023, p. 25")


class TestEvidenceScoringSystem(unittest.TestCase):
    """Test cases for EvidenceScoringSystem class."""
    
    def setUp(self):
        self.scoring_system = EvidenceScoringSystem()
        self.sample_chunk = EvidenceChunk(
            chunk_id="test_001",
            text="Machine learning accuracy has improved significantly with recent advances.",
            context_before="In recent studies",
            context_after="compared to traditional methods"
        )
        self.sample_metadata = SourceMetadata(
            document_id="doc_001",
            title="AI Research Journal",
            author="Dr. Jane Smith",
            publication_date=datetime(2023, 1, 1),
            document_type="academic_journal",
            doi="10.1234/test"
        )
    
    def test_score_evidence(self):
        scoring = self.scoring_system.score_evidence(
            self.sample_chunk,
            self.sample_metadata,
            "q_001",
            "accuracy"
        )
        
        self.assertIsInstance(scoring, ScoringMetrics)
        self.assertGreaterEqual(scoring.overall_score, 0.0)
        self.assertLessEqual(scoring.overall_score, 1.0)
        self.assertIn(scoring.confidence_level, [ConfidenceLevel.HIGH, ConfidenceLevel.MEDIUM, ConfidenceLevel.LOW])
    
    def test_relevance_score_calculation(self):
        score = self.scoring_system._calculate_relevance_score(
            "This text mentions accuracy metrics",
            "q_001",
            "accuracy"
        )
        
        self.assertGreater(score, 0.5)  # Should be higher due to keyword match
    
    def test_credibility_score_calculation(self):
        score = self.scoring_system._calculate_credibility_score(self.sample_metadata)
        
        self.assertGreater(score, 0.5)  # Should be higher due to DOI and author
    
    def test_recency_score_calculation(self):
        recent_date = datetime(2023, 12, 1)
        old_date = datetime(2010, 1, 1)
        
        recent_score = self.scoring_system._calculate_recency_score(recent_date)
        old_score = self.scoring_system._calculate_recency_score(old_date)
        
        self.assertGreater(recent_score, old_score)
    
    def test_classify_evidence(self):
        labels = self.scoring_system._classify_evidence(
            "Statistics show 95% accuracy in this study",
            "accuracy"
        )
        
        self.assertIn("quantitative", labels)
        self.assertIn("accuracy", labels)


class TestEvidenceProcessor(unittest.TestCase):
    """Test cases for EvidenceProcessor class."""
    
    def setUp(self):
        self.processor = EvidenceProcessor()
        self.sample_chunks = [
            EvidenceChunk(
                chunk_id="chunk_001",
                text="AI systems demonstrate high accuracy in classification tasks.",
                context_before="Recent evaluations show that",
                context_after="across multiple datasets."
            ),
            EvidenceChunk(
                chunk_id="chunk_002",
                text="Machine learning models require extensive validation.",
                context_before="It is important to note that",
                context_after="before deployment in production."
            )
        ]
        
        self.sample_metadata = [
            SourceMetadata(
                document_id="doc_001",
                title="AI Classification Systems",
                author="Dr. Alice Johnson",
                publication_date=datetime(2023, 3, 15),
                page_number=12
            ),
            SourceMetadata(
                document_id="doc_002",
                title="ML Validation Techniques",
                author="Prof. Bob Smith",
                publication_date=datetime(2023, 4, 20),
                page_number=8
            )
        ]
    
    def test_process_evidence_chunks(self):
        evidence_list = self.processor.process_evidence_chunks(
            chunks=self.sample_chunks,
            metadata_list=self.sample_metadata,
            question_id="q_test",
            dimension="accuracy",
            evidence_type=EvidenceType.DIRECT_QUOTE
        )
        
        self.assertEqual(len(evidence_list), 2)
        
        for evidence in evidence_list:
            self.assertIsInstance(evidence, StructuredEvidence)
            self.assertEqual(evidence.question_id, "q_test")
            self.assertEqual(evidence.dimension, "accuracy")
            self.assertEqual(evidence.evidence_type, EvidenceType.DIRECT_QUOTE)
            self.assertTrue(evidence.evidence_id.startswith("ev_"))
            self.assertIsInstance(evidence.citation, Citation)
            self.assertIsInstance(evidence.scoring, ScoringMetrics)
            self.assertGreater(len(evidence.audit_trail), 0)
    
    def test_mismatched_chunks_metadata_raises_error(self):
        with self.assertRaises(ValueError):
            self.processor.process_evidence_chunks(
                chunks=self.sample_chunks,
                metadata_list=[self.sample_metadata[0]],  # Only one metadata for two chunks
                question_id="q_test",
                dimension="accuracy"
            )
    
    def test_build_context_text(self):
        chunk = self.sample_chunks[0]
        context = self.processor._build_context_text(chunk)
        
        self.assertIn("Recent evaluations show that", context)
        self.assertIn("**AI systems demonstrate high accuracy in classification tasks.**", context)
        self.assertIn("across multiple datasets.", context)
    
    def test_aggregate_evidence_by_dimension(self):
        evidence_list = self.processor.process_evidence_chunks(
            chunks=self.sample_chunks,
            metadata_list=self.sample_metadata,
            question_id="q_test",
            dimension="accuracy"
        )
        
        # Add evidence with different dimension
        different_evidence = self.processor.process_evidence_chunks(
            chunks=[self.sample_chunks[0]],
            metadata_list=[self.sample_metadata[0]],
            question_id="q_test",
            dimension="reliability"
        )
        
        all_evidence = evidence_list + different_evidence
        aggregated = self.processor.aggregate_evidence_by_dimension(all_evidence)
        
        self.assertEqual(len(aggregated["accuracy"]), 2)
        self.assertEqual(len(aggregated["reliability"]), 1)
    
    def test_generate_evidence_summary(self):
        evidence_list = self.processor.process_evidence_chunks(
            chunks=self.sample_chunks,
            metadata_list=self.sample_metadata,
            question_id="q_test",
            dimension="accuracy"
        )
        
        summary = self.processor.generate_evidence_summary(evidence_list)
        
        self.assertEqual(summary["total_evidence"], 2)
        self.assertIn("accuracy", summary["dimensions_covered"])
        self.assertIn("direct_quote", summary["evidence_types"])
        self.assertGreaterEqual(summary["average_overall_score"], 0.0)
        self.assertLessEqual(summary["average_overall_score"], 1.0)
        self.assertEqual(summary["unique_sources"], 2)


class TestStructuredEvidence(unittest.TestCase):
    """Test cases for StructuredEvidence class."""
    
    def setUp(self):
        self.chunk = EvidenceChunk(
            chunk_id="chunk_test",
            text="Test evidence text"
        )
        
        self.metadata = SourceMetadata(
            document_id="doc_test",
            title="Test Document"
        )
        
        self.citation = Citation(
            citation_id="cite_test",
            formatted_reference="Test Reference",
            short_reference="Test 2023",
            inline_citation="(Test, 2023)",
            metadata=self.metadata
        )
        
        self.scoring = ScoringMetrics(
            overall_score=0.75,
            confidence_level=ConfidenceLevel.HIGH
        )
        
        self.evidence = StructuredEvidence(
            evidence_id="ev_test",
            question_id="q_test",
            dimension="test_dimension",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            chunk=self.chunk,
            citation=self.citation,
            scoring=self.scoring,
            exact_text="Test evidence text",
            context_text="Context for test evidence text"
        )
    
    def test_add_audit_entry(self):
        initial_count = len(self.evidence.audit_trail)
        
        self.evidence.add_audit_entry("test_action", {"detail": "test_detail"})
        
        self.assertEqual(len(self.evidence.audit_trail), initial_count + 1)
        
        latest_entry = self.evidence.audit_trail[-1]
        self.assertEqual(latest_entry["action"], "test_action")
        self.assertEqual(latest_entry["details"]["detail"], "test_detail")
        self.assertIn("timestamp", latest_entry)
    
    def test_get_traceability_path(self):
        path = self.evidence.get_traceability_path()
        
        expected_path = {
            "document_id": "doc_test",
            "chunk_id": "chunk_test",
            "evidence_id": "ev_test",
            "question_id": "q_test",
            "dimension": "test_dimension"
        }
        
        self.assertEqual(path, expected_path)


class TestIntegration(unittest.TestCase):
    """Integration tests for the complete evidence processing pipeline."""
    
    def test_end_to_end_processing(self):
        """Test the complete pipeline from chunks to structured evidence."""
        processor = EvidenceProcessor()
        
        # Create test data
        chunks = [
            EvidenceChunk(
                chunk_id="integration_001",
                text="Statistical analysis reveals 92% effectiveness rate.",
                context_before="The comprehensive study conducted over 12 months",
                context_after="when compared to existing methodologies."
            )
        ]
        
        metadata_list = [
            SourceMetadata(
                document_id="integration_doc_001",
                title="Comprehensive Statistical Analysis of Methodologies",
                author="Dr. Research Team",
                publication_date=datetime(2023, 8, 1),
                page_number=145,
                section_header="Results",
                subsection_header="Effectiveness Metrics",
                document_type="academic_journal",
                doi="10.1234/integration.test"
            )
        ]
        
        # Process evidence
        evidence_list = processor.process_evidence_chunks(
            chunks=chunks,
            metadata_list=metadata_list,
            question_id="integration_q_001",
            dimension="effectiveness",
            evidence_type=EvidenceType.STATISTICAL
        )
        
        # Verify complete processing
        self.assertEqual(len(evidence_list), 1)
        
        evidence = evidence_list[0]
        
        # Check all components are properly created
        self.assertIsInstance(evidence.citation, Citation)
        self.assertIsInstance(evidence.scoring, ScoringMetrics)
        self.assertEqual(evidence.evidence_type, EvidenceType.STATISTICAL)
        
        # Check citation formatting
        self.assertIn("Dr. Research Team", evidence.citation.formatted_reference)
        self.assertIn("2023", evidence.citation.formatted_reference)
        
        # Check scoring
        self.assertGreater(evidence.scoring.overall_score, 0)
        self.assertIn("quantitative", evidence.scoring.classification_labels)
        
        # Check traceability
        path = evidence.get_traceability_path()
        self.assertEqual(path["document_id"], "integration_doc_001")
        self.assertEqual(path["question_id"], "integration_q_001")
        
        # Check audit trail
        self.assertGreater(len(evidence.audit_trail), 0)
        self.assertEqual(evidence.audit_trail[0]["action"], "created")


if __name__ == "__main__":
    unittest.main()