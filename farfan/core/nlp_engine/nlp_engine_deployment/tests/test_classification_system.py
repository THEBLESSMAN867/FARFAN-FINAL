"""
Test suite for the evidence classification system.
"""

import unittest
from datetime import datetime

from src.models.evidence import (
    Evidence, EvidenceQuestion, ClassificationMetadata,
    EvidenceDimension, DecaloguePoint, DNPStandard
)
from src.classification.classifier import EvidenceClassifier
from src.classification.rules import ClassificationRuleEngine
from src.classification.repository import EvidenceRepository


class TestClassificationSystem(unittest.TestCase):
    """Test cases for the evidence classification system."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.classifier = EvidenceClassifier()
        self.repository = EvidenceRepository()
        
        # Sample questions
        self.sample_questions = [
            EvidenceQuestion(
                id="fin_001",
                category="financial",
                text="What is the revenue impact?",
                dimension=EvidenceDimension.FINANCIAL,
                priority=1,
                tags=["revenue", "impact", "financial"]
            ),
            EvidenceQuestion(
                id="risk_001", 
                category="risk",
                text="What are the security risks?",
                dimension=EvidenceDimension.RISK_MANAGEMENT,
                priority=2,
                tags=["security", "risk", "threat"]
            ),
            EvidenceQuestion(
                id="sust_001",
                category="sustainability",
                text="What is the environmental impact?",
                dimension=EvidenceDimension.SUSTAINABILITY,
                priority=1,
                tags=["environmental", "sustainability", "impact"]
            )
        ]
        
        for question in self.sample_questions:
            self.classifier.register_question(question)
            self.repository.add_question(question)
        
        # Sample evidence
        self.sample_evidence = [
            Evidence(
                id="ev_001",
                title="Q3 Financial Results",
                content="Revenue increased by 15% to $500 million. Profit margins improved due to operational efficiency gains.",
                source="Financial Report",
                evidence_type="report"
            ),
            Evidence(
                id="ev_002", 
                title="Security Audit Findings",
                content="The security audit revealed vulnerabilities in the authentication system. Risk mitigation strategies are needed.",
                source="Security Team",
                evidence_type="audit"
            ),
            Evidence(
                id="ev_003",
                title="Sustainability Initiative",
                content="Our carbon reduction program achieved 25% emission reduction. Environmental impact assessment shows positive results.",
                source="ESG Report",
                evidence_type="report"
            ),
            Evidence(
                id="ev_004",
                title="Innovation Strategy",
                content="Investment in AI and machine learning technologies will drive digital transformation and competitive advantage.",
                source="Strategy Document",
                evidence_type="strategy"
            )
        ]
    
    def test_evidence_classification(self):
        """Test classification of evidence across all dimensions."""
        evidence = self.sample_evidence[0]  # Financial results
        classification = self.classifier.classify_evidence(evidence)
        
        # Check that financial dimension is detected
        self.assertIn(EvidenceDimension.FINANCIAL, classification.dimensions)
        self.assertIn(EvidenceDimension.OPERATIONAL, classification.dimensions)
        
        # Check confidence score
        self.assertGreater(classification.confidence_score, 0.0)
        self.assertLessEqual(classification.confidence_score, 1.0)
        
        # Check classification date is recent
        self.assertIsInstance(classification.classification_date, datetime)
    
    def test_dimension_classification(self):
        """Test classification across all dimensions."""
        test_cases = [
            (self.sample_evidence[0], [EvidenceDimension.FINANCIAL, EvidenceDimension.OPERATIONAL]),
            (self.sample_evidence[1], [EvidenceDimension.RISK_MANAGEMENT, EvidenceDimension.COMPLIANCE]),
            (self.sample_evidence[2], [EvidenceDimension.SUSTAINABILITY]),
            (self.sample_evidence[3], [EvidenceDimension.INNOVATION, EvidenceDimension.STRATEGIC])
        ]
        
        for evidence, expected_dimensions in test_cases:
            classification = self.classifier.classify_evidence(evidence)
            for expected_dim in expected_dimensions:
                self.assertIn(expected_dim, classification.dimensions, 
                            f"Expected {expected_dim} in classification for {evidence.title}")
    
    def test_decalogue_point_classification(self):
        """Test Decalogue point classification."""
        # Test transparency
        transparency_evidence = Evidence(
            id="test_transparency",
            title="Transparency Report",
            content="We publish transparent financial reports with full disclosure of all material information.",
            source="Public Report",
            evidence_type="report"
        )
        
        classification = self.classifier.classify_evidence(transparency_evidence)
        self.assertIn(DecaloguePoint.TRANSPARENCY, classification.decalogue_points)
        
        # Test sustainability
        sustainability_evidence = self.sample_evidence[2]
        classification = self.classifier.classify_evidence(sustainability_evidence)
        self.assertIn(DecaloguePoint.SUSTAINABILITY, classification.decalogue_points)
    
    def test_dnp_standard_classification(self):
        """Test DNP standard classification."""
        # Test governance
        governance_evidence = Evidence(
            id="test_governance",
            title="Board Oversight Report",
            content="The board of directors provides governance and oversight of management decisions and strategic direction.",
            source="Governance Report",
            evidence_type="report"
        )
        
        classification = self.classifier.classify_evidence(governance_evidence)
        self.assertIn(DNPStandard.GOVERNANCE, classification.dnp_standards)
        
        # Test metrics
        metrics_evidence = Evidence(
            id="test_metrics",
            title="KPI Dashboard",
            content="Key performance indicators show target achievement of 95% across all metrics measured.",
            source="Performance Report", 
            evidence_type="dashboard"
        )
        
        classification = self.classifier.classify_evidence(metrics_evidence)
        self.assertIn(DNPStandard.METRICS_TARGETS, classification.dnp_standards)
    
    def test_question_matching(self):
        """Test question matching logic."""
        evidence = self.sample_evidence[0]  # Financial results
        classification = self.classifier.classify_evidence(evidence)
        
        # Should match financial question
        self.assertIn("fin_001", classification.questions)
    
    def test_repository_storage_and_retrieval(self):
        """Test evidence storage and retrieval in repository."""
        evidence = self.sample_evidence[0]
        classified_evidence = self.classifier.reclassify_evidence(evidence)
        
        # Add to repository
        self.repository.add_evidence(classified_evidence)
        
        # Retrieve by ID
        retrieved = self.repository.get_evidence(evidence.id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.id, evidence.id)
        
        # Filter by dimension
        financial_evidence = self.repository.filter_by_dimension(EvidenceDimension.FINANCIAL)
        self.assertTrue(len(financial_evidence) > 0)
        self.assertIn(classified_evidence, financial_evidence)
    
    def test_multi_criteria_filtering(self):
        """Test filtering by multiple criteria."""
        # Classify and add all sample evidence
        for evidence in self.sample_evidence:
            classified = self.classifier.reclassify_evidence(evidence)
            self.repository.add_evidence(classified)
        
        # Filter by multiple dimensions with AND
        results = self.repository.filter_by_multiple_criteria(
            dimensions=[EvidenceDimension.FINANCIAL, EvidenceDimension.OPERATIONAL],
            operator='AND'
        )
        
        # Should find evidence that has both dimensions
        self.assertTrue(len(results) > 0)
        for evidence in results:
            self.assertIn(EvidenceDimension.FINANCIAL, evidence.classification.dimensions)
            self.assertIn(EvidenceDimension.OPERATIONAL, evidence.classification.dimensions)
        
        # Filter with OR
        results_or = self.repository.filter_by_multiple_criteria(
            dimensions=[EvidenceDimension.SUSTAINABILITY, EvidenceDimension.INNOVATION],
            operator='OR'
        )
        
        # Should find evidence with either dimension
        self.assertTrue(len(results_or) >= len(results))
    
    def test_search_functionality(self):
        """Test text search functionality."""
        # Add all evidence to repository
        for evidence in self.sample_evidence:
            classified = self.classifier.reclassify_evidence(evidence)
            self.repository.add_evidence(classified)
        
        # Search for financial terms
        results = self.repository.search_evidence("revenue")
        self.assertTrue(len(results) > 0)
        
        # Verify results contain the search term
        for evidence in results:
            self.assertTrue("revenue" in evidence.title.lower() or "revenue" in evidence.content.lower())
    
    def test_classification_statistics(self):
        """Test classification statistics generation."""
        # Add all evidence to repository
        for evidence in self.sample_evidence:
            classified = self.classifier.reclassify_evidence(evidence)
            self.repository.add_evidence(classified)
        
        stats = self.repository.get_classification_statistics()
        
        # Check basic stats
        self.assertEqual(stats['total_evidence'], len(self.sample_evidence))
        self.assertEqual(stats['total_questions'], len(self.sample_questions))
        
        # Check dimension counts
        self.assertIn('dimensions', stats)
        self.assertTrue(len(stats['dimensions']) > 0)
        
        # Check Decalogue points
        self.assertIn('decalogue_points', stats)
        
        # Check DNP standards
        self.assertIn('dnp_standards', stats)
    
    def test_evidence_serialization(self):
        """Test evidence serialization and deserialization."""
        evidence = self.sample_evidence[0]
        classified = self.classifier.reclassify_evidence(evidence)
        
        # Convert to dict
        evidence_dict = classified.to_dict()
        
        # Verify structure
        self.assertIn('id', evidence_dict)
        self.assertIn('classification', evidence_dict)
        self.assertIn('dimensions', evidence_dict['classification'])
        self.assertIn('questions', evidence_dict['classification'])
        self.assertIn('decalogue_points', evidence_dict['classification'])
        self.assertIn('dnp_standards', evidence_dict['classification'])
        
        # Convert back from dict
        reconstructed = Evidence.from_dict(evidence_dict)
        
        # Verify reconstruction
        self.assertEqual(reconstructed.id, classified.id)
        self.assertEqual(reconstructed.title, classified.title)
        self.assertEqual(len(reconstructed.classification.dimensions), 
                        len(classified.classification.dimensions))
    
    def test_rule_engine_patterns(self):
        """Test rule engine pattern matching."""
        rule_engine = ClassificationRuleEngine()
        
        # Test financial patterns
        financial_text = "The company reported revenue of $500 million with strong profit margins."
        self.assertTrue(rule_engine.matches_financial_criteria(financial_text, ["revenue", "profit"]))
        
        # Test risk patterns
        risk_text = "Security vulnerabilities pose significant risk to our systems."
        self.assertTrue(rule_engine.matches_risk_criteria(risk_text, ["risk", "vulnerability"]))
        
        # Test sustainability patterns
        sustainability_text = "Our carbon reduction initiatives demonstrate environmental sustainability."
        self.assertTrue(rule_engine.matches_sustainability_criteria(sustainability_text, []))


class TestRuleEngine(unittest.TestCase):
    """Test cases specifically for the rule engine."""
    
    def setUp(self):
        self.rule_engine = ClassificationRuleEngine()
    
    def test_dimension_rules(self):
        """Test dimension classification rules."""
        test_cases = [
            ("Financial performance with revenue growth", ["revenue"], "financial"),
            ("Operational efficiency improvements", ["process"], "operational"),
            ("Strategic planning for market expansion", [], "strategic"),
            ("Compliance with regulatory requirements", ["audit"], "compliance"),
            ("Risk assessment and mitigation", ["risk"], "risk"),
            ("Stakeholder engagement program", [], "stakeholder"),
            ("Sustainability and environmental impact", [], "sustainability"),
            ("Innovation through technology advancement", [], "innovation")
        ]
        
        for text, keywords, expected_type in test_cases:
            with self.subTest(expected_type=expected_type):
                if expected_type == "financial":
                    self.assertTrue(self.rule_engine.matches_financial_criteria(text, keywords))
                elif expected_type == "operational":
                    self.assertTrue(self.rule_engine.matches_operational_criteria(text, keywords))
                elif expected_type == "strategic":
                    self.assertTrue(self.rule_engine.matches_strategic_criteria(text, keywords))
                elif expected_type == "compliance":
                    self.assertTrue(self.rule_engine.matches_compliance_criteria(text, keywords))
                elif expected_type == "risk":
                    self.assertTrue(self.rule_engine.matches_risk_criteria(text, keywords))
                elif expected_type == "stakeholder":
                    self.assertTrue(self.rule_engine.matches_stakeholder_criteria(text, keywords))
                elif expected_type == "sustainability":
                    self.assertTrue(self.rule_engine.matches_sustainability_criteria(text, keywords))
                elif expected_type == "innovation":
                    self.assertTrue(self.rule_engine.matches_innovation_criteria(text, keywords))


if __name__ == '__main__':
    unittest.main()