"""
Tests for ReportCompiler functionality.
"""

import pytest
import uuid
from datetime import datetime
from typing import Dict, List, Any

from nlp_engine.report_compiler import (
    ReportCompiler, ReportData, ReportType, ReportSection, NarrativeGenerator,
    create_report_compiler, CitedEvidence, ConvergenceDivergenceAssessment
)
from nlp_engine.data_models import ScoreResult
from nlp_engine.models.evidence import Evidence, EvidenceCluster, EvidenceResponse, EvidenceType
from models.normative_reference import (
    NormativeReference, DecalogoPoint, DecalogoReference, 
    ReferenceType, AlignmentStrength
)


class TestNarrativeGenerator:
    """Test the narrative generation capabilities."""
    
    def test_narrative_generator_initialization(self):
        """Test that NarrativeGenerator initializes properly."""
        generator = NarrativeGenerator()
        
        assert generator.clarity_patterns is not None
        assert generator.engagement_patterns is not None
        assert generator.seo_keywords is not None
        assert "transition_phrases" in generator.clarity_patterns
        assert "storytelling_elements" in generator.engagement_patterns
        assert "planning" in generator.seo_keywords
    
    def test_generate_engaging_text_basic(self):
        """Test basic text transformation."""
        generator = NarrativeGenerator()
        
        technical_text = "The analysis shows score 0.78 for completeness criterion."
        result = generator.generate_engaging_text(technical_text)
        
        assert len(result) > len(technical_text)
        assert isinstance(result, str)
        assert "0.78" in result or "78%" in result
    
    def test_generate_engaging_text_empty_input(self):
        """Test handling of empty input."""
        generator = NarrativeGenerator()
        
        result = generator.generate_engaging_text("")
        assert isinstance(result, str)
    
    def test_seo_optimization(self):
        """Test SEO keyword integration."""
        generator = NarrativeGenerator()
        
        basic_text = "The plan analysis reveals several findings."
        result = generator.generate_engaging_text(basic_text, audience="non-technical")
        
        # Should contain some planning-related keywords
        planning_keywords = generator.seo_keywords["planning"]
        has_keywords = any(keyword.lower() in result.lower() for keyword in planning_keywords)
        assert has_keywords or len(result) > len(basic_text)


class TestReportData:
    """Test ReportData structure and validation."""
    
    def create_minimal_report_data(self) -> ReportData:
        """Create minimal report data for testing."""
        return ReportData(
            plan_name="Test Plan",
            analysis_results={},
            evidence_responses=[],
            scoring_outputs={},
            normative_references=[]
        )
    
    def test_report_data_creation(self):
        """Test basic ReportData creation."""
        report_data = self.create_minimal_report_data()
        
        assert report_data.plan_name == "Test Plan"
        assert isinstance(report_data.analysis_results, dict)
        assert isinstance(report_data.evidence_responses, list)
        assert isinstance(report_data.scoring_outputs, dict)
        assert isinstance(report_data.normative_references, list)
    
    def test_report_data_with_metadata(self):
        """Test ReportData with metadata."""
        report_data = ReportData(
            plan_name="Test Plan",
            analysis_results={},
            evidence_responses=[],
            scoring_outputs={},
            normative_references=[],
            metadata={"test_key": "test_value"}
        )
        
        assert report_data.metadata["test_key"] == "test_value"


class TestReportCompiler:
    """Test the main ReportCompiler functionality."""
    
    def create_sample_evidence(self) -> Evidence:
        """Create sample evidence for testing."""
        return Evidence(
            id=str(uuid.uuid4()),
            content="Sample evidence content for testing purposes.",
            source_document_id="doc_001",
            source_chunk_id="chunk_001", 
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.85,
            relevance_score=0.90,
            start_position=100,
            end_position=200,
            context="Sample context",
            metadata={"page": 10}
        )
    
    def create_sample_score_result(self) -> ScoreResult:
        """Create sample score result for testing."""
        return ScoreResult(
            document_id="test_doc",
            total_score=0.75,
            criteria_scores={"criterion1": 0.8, "criterion2": 0.7},
            evidence=["Evidence 1", "Evidence 2"],
            confidence=0.85
        )
    
    def create_sample_decalogo_reference(self) -> DecalogoReference:
        """Create sample Decalogo reference."""
        return DecalogoReference(
            point=DecalogoPoint.POINT_1,
            reference_type=ReferenceType.DIRECT_CITATION,
            alignment_strength=AlignmentStrength.STRONG,
            relevance_score=0.88,
            confidence_score=0.82,
            completeness_score=0.79,
            text_excerpts=["Sample text excerpt"]
        )
    
    def create_sample_normative_reference(self) -> NormativeReference:
        """Create sample normative reference."""
        decalogo_ref = self.create_sample_decalogo_reference()
        
        return NormativeReference(
            evidence_id=uuid.uuid4(),
            decalogo_references=[decalogo_ref],
            dnp_references=[],
            overall_alignment_score=0.85,
            normative_completeness=0.80,
            consistency_score=0.78
        )
    
    def create_complete_report_data(self) -> ReportData:
        """Create complete report data for testing."""
        evidence = self.create_sample_evidence()
        evidence_cluster = EvidenceCluster(
            id=str(uuid.uuid4()),
            evidence_list=[evidence],
            cluster_score=0.85,
            topic="Test Topic",
            summary="Test summary",
            metadata={}
        )
        evidence_response = EvidenceResponse(
            query="Test query",
            evidence_clusters=[evidence_cluster],
            total_evidence_count=1,
            execution_time=1.0,
            confidence_threshold=0.5,
            metadata={}
        )
        
        return ReportData(
            plan_name="Comprehensive Test Plan",
            analysis_results={"test_analysis": {"score": 0.8}},
            evidence_responses=[evidence_response],
            scoring_outputs={"test_criterion": self.create_sample_score_result()},
            normative_references=[self.create_sample_normative_reference()]
        )
    
    def test_report_compiler_initialization(self):
        """Test ReportCompiler initialization."""
        compiler = ReportCompiler()
        
        assert compiler.narrative_generator is not None
        assert compiler.multi_criteria_scorer is not None
        
        # Test factory function
        factory_compiler = create_report_compiler()
        assert isinstance(factory_compiler, ReportCompiler)
    
    def test_compile_macro_report(self):
        """Test compilation of MACRO level report."""
        compiler = ReportCompiler()
        report_data = self.create_complete_report_data()
        
        report = compiler.compile_report(report_data, ReportType.MACRO)
        
        assert report.report_type == ReportType.MACRO
        assert report.plan_name == "Comprehensive Test Plan"
        assert isinstance(report.report_id, str)
        assert isinstance(report.sections, dict)
        assert isinstance(report.cited_evidence, list)
        assert isinstance(report.convergence_assessments, list)
        assert 0 <= report.overall_score <= 1
        assert isinstance(report.created_at, datetime)
    
    def test_compile_meso_report(self):
        """Test compilation of MESO level report."""
        compiler = ReportCompiler()
        report_data = self.create_complete_report_data()
        
        report = compiler.compile_report(report_data, ReportType.MESO)
        
        assert report.report_type == ReportType.MESO
        assert ReportSection.EXECUTIVE_SUMMARY in report.sections
        assert ReportSection.MANAGEMENT_RISKS in report.sections
    
    def test_compile_micro_report(self):
        """Test compilation of MICRO level report."""
        compiler = ReportCompiler()
        report_data = self.create_complete_report_data()
        
        report = compiler.compile_report(report_data, ReportType.MICRO)
        
        assert report.report_type == ReportType.MICRO
        assert ReportSection.APPENDIX in report.sections
        assert len(report.sections) >= 6  # MICRO should have most sections
    
    def test_custom_sections_selection(self):
        """Test custom section selection for reports."""
        compiler = ReportCompiler()
        report_data = self.create_complete_report_data()
        
        custom_sections = [ReportSection.EXECUTIVE_SUMMARY, ReportSection.STRENGTHS]
        report = compiler.compile_report(
            report_data, 
            ReportType.MACRO, 
            include_sections=custom_sections
        )
        
        assert len(report.sections) == 2
        assert ReportSection.EXECUTIVE_SUMMARY in report.sections
        assert ReportSection.STRENGTHS in report.sections
        assert ReportSection.WEAKNESSES not in report.sections
    
    def test_cited_evidence_extraction(self):
        """Test extraction of cited evidence."""
        compiler = ReportCompiler()
        report_data = self.create_complete_report_data()
        
        report = compiler.compile_report(report_data, ReportType.MACRO)
        
        assert len(report.cited_evidence) > 0
        for cited_evidence in report.cited_evidence:
            assert isinstance(cited_evidence, CitedEvidence)
            assert cited_evidence.evidence is not None
            assert cited_evidence.page_reference is not None
            assert cited_evidence.citation_text is not None
            assert cited_evidence.confidence_level in ["Very Low", "Low", "Medium", "High"]
    
    def test_convergence_assessments(self):
        """Test Decalogo convergence/divergence assessments."""
        compiler = ReportCompiler()
        report_data = self.create_complete_report_data()
        
        report = compiler.compile_report(report_data, ReportType.MACRO)
        
        assert len(report.convergence_assessments) > 0
        for assessment in report.convergence_assessments:
            assert isinstance(assessment, ConvergenceDivergenceAssessment)
            assert assessment.decalogo_point is not None
            assert assessment.alignment_type in ["convergent", "divergent", "neutral"]
            assert isinstance(assessment.score, float)
            assert 0 <= assessment.score <= 1
    
    def test_section_generation(self):
        """Test individual section generation."""
        compiler = ReportCompiler()
        report_data = self.create_complete_report_data()
        
        # Test executive summary generation
        summary = compiler._generate_section(
            ReportSection.EXECUTIVE_SUMMARY, 
            report_data, 
            ReportType.MACRO
        )
        assert isinstance(summary, str)
        assert len(summary) > 0
        
        # Test strengths section generation
        strengths = compiler._generate_section(
            ReportSection.STRENGTHS,
            report_data, 
            ReportType.MACRO
        )
        assert isinstance(strengths, str)
    
    def test_overall_score_calculation(self):
        """Test overall score calculation."""
        compiler = ReportCompiler()
        
        scoring_outputs = {
            "criterion1": self.create_sample_score_result(),
            "criterion2": self.create_sample_score_result()
        }
        
        convergence_assessments = [
            ConvergenceDivergenceAssessment(
                decalogo_point=DecalogoPoint.POINT_1,
                alignment_type="convergent",
                alignment_strength=AlignmentStrength.STRONG,
                evidence_supporting=[],
                narrative_explanation="Test explanation",
                score=0.85
            )
        ]
        
        score = compiler._calculate_overall_score(scoring_outputs, convergence_assessments)
        
        assert isinstance(score, float)
        assert 0 <= score <= 1
    
    def test_empty_data_handling(self):
        """Test handling of minimal/empty data."""
        compiler = ReportCompiler()
        
        minimal_data = ReportData(
            plan_name="Minimal Plan",
            analysis_results={},
            evidence_responses=[],
            scoring_outputs={},
            normative_references=[]
        )
        
        report = compiler.compile_report(minimal_data, ReportType.MACRO)
        
        assert report is not None
        assert report.plan_name == "Minimal Plan"
        assert isinstance(report.sections, dict)
        assert len(report.cited_evidence) == 0
        assert len(report.convergence_assessments) == 0
    
    def test_metadata_generation(self):
        """Test generation metadata tracking."""
        compiler = ReportCompiler()
        report_data = self.create_complete_report_data()
        
        report = compiler.compile_report(report_data, ReportType.MACRO)
        
        metadata = report.generation_metadata
        assert "generation_time" in metadata
        assert "evidence_count" in metadata
        assert "assessment_count" in metadata
        assert "sections_generated" in metadata
        assert "report_type" in metadata
        assert "compilation_method" in metadata
        
        assert isinstance(metadata["generation_time"], float)
        assert metadata["generation_time"] >= 0
        assert metadata["report_type"] == "macro"


class TestReportTypes:
    """Test different report type behaviors."""
    
    def test_report_type_enum(self):
        """Test ReportType enumeration."""
        assert ReportType.MACRO.value == "macro"
        assert ReportType.MESO.value == "meso" 
        assert ReportType.MICRO.value == "micro"
    
    def test_report_section_enum(self):
        """Test ReportSection enumeration."""
        expected_sections = [
            "executive_summary", "strengths", "weaknesses",
            "management_risks", "policy_effects", "decalogo_alignment",
            "recommendations", "appendix"
        ]
        
        for section in ReportSection:
            assert section.value in expected_sections


if __name__ == "__main__":
    pytest.main([__file__])