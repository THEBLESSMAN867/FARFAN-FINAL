"""
Report compilation engine for generating hierarchical qualitative reports.

This module provides sophisticated report generation capabilities that transform 
technical analysis into SEO-optimized, engaging prose suitable for non-technical 
audiences while maintaining rigorous traceability to evidence.
"""

from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
import uuid
from datetime import datetime
import re

from .data_models import ScoreResult
from .models.evidence import Evidence, EvidenceCluster, EvidenceResponse
from .scoring import MultiCriteriaScorer, QualityDimension
from ..models.normative_reference import (
    NormativeReference, DecalogoPoint, DNPValueChainElement,
    DecalogoReference, DNPReference, AlignmentStrength
)


class ReportType(Enum):
    """Hierarchical report types with different granularity levels."""
    MACRO = "macro"      # High-level strategic overview
    MESO = "meso"        # Mid-level operational analysis  
    MICRO = "micro"      # Detailed technical assessment


class ReportSection(Enum):
    """Standard sections included in reports."""
    EXECUTIVE_SUMMARY = "executive_summary"
    STRENGTHS = "strengths"
    WEAKNESSES = "weaknesses"
    MANAGEMENT_RISKS = "management_risks"
    POLICY_EFFECTS = "policy_effects"
    DECALOGO_ALIGNMENT = "decalogo_alignment"
    RECOMMENDATIONS = "recommendations"
    APPENDIX = "appendix"


@dataclass
class CitedEvidence:
    """Evidence with proper citation and page references."""
    evidence: Evidence
    page_reference: str
    citation_text: str
    confidence_level: str
    context_snippet: str
    

@dataclass
class ConvergenceDivergenceAssessment:
    """Assessment of alignment with Decalogo framework."""
    decalogo_point: DecalogoPoint
    alignment_type: str  # "convergent", "divergent", "neutral"
    alignment_strength: AlignmentStrength
    evidence_supporting: List[CitedEvidence]
    narrative_explanation: str
    score: float


@dataclass  
class ReportData:
    """Input data for report compilation."""
    plan_name: str
    analysis_results: Dict[str, Any]
    evidence_responses: List[EvidenceResponse]
    scoring_outputs: Dict[str, ScoreResult]
    normative_references: List[NormativeReference]
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CompiledReport:
    """Generated report with all sections and metadata."""
    report_id: str
    report_type: ReportType
    plan_name: str
    sections: Dict[ReportSection, str]
    cited_evidence: List[CitedEvidence]
    convergence_assessments: List[ConvergenceDivergenceAssessment]
    overall_score: float
    generation_metadata: Dict[str, Any]
    created_at: datetime


class NarrativeGenerator:
    """Sophisticated narrative generation for engaging prose."""
    
    def __init__(self):
        self.clarity_patterns = self._init_clarity_patterns()
        self.engagement_patterns = self._init_engagement_patterns()
        self.seo_keywords = self._init_seo_keywords()
        
    def _init_clarity_patterns(self) -> Dict[str, List[str]]:
        """Initialize grammatical patterns for clarity."""
        return {
            "transition_phrases": [
                "Furthermore", "Additionally", "Moreover", "In contrast",
                "However", "Nevertheless", "Consequently", "As a result"
            ],
            "explanation_starters": [
                "This indicates that", "The evidence suggests", "Analysis reveals",
                "Key findings show", "It is important to note that"
            ],
            "emphasis_patterns": [
                "Notably", "Significantly", "Critically", "Most importantly"
            ]
        }
    
    def _init_engagement_patterns(self) -> Dict[str, List[str]]:
        """Initialize patterns for memorability and engagement."""
        return {
            "storytelling_elements": [
                "scenario", "case study", "real-world example", "practical application"
            ],
            "compelling_openers": [
                "Imagine a scenario where", "Consider the implications of",
                "What if we told you that", "The data reveals a surprising truth:"
            ],
            "memorable_closers": [
                "The bottom line is", "What this means for you is",
                "Moving forward, the key takeaway is", "In practical terms"
            ]
        }
    
    def _init_seo_keywords(self) -> Dict[str, List[str]]:
        """Initialize SEO-optimized keyword sets."""
        return {
            "planning": ["strategic planning", "policy development", "governance",
                        "institutional framework", "management efficiency"],
            "analysis": ["comprehensive analysis", "evidence-based assessment",
                        "data-driven insights", "performance evaluation"],
            "quality": ["quality assurance", "best practices", "continuous improvement",
                       "excellence standards", "effectiveness measures"]
        }
    
    def generate_engaging_text(self, 
                             technical_content: str,
                             target_audience: str = "non-technical",
                             tone: str = "professional") -> str:
        """Transform technical analysis into engaging prose."""
        
        # Parse technical content
        sentences = self._split_into_sentences(technical_content)
        
        # Apply narrative transformation
        transformed_sentences = []
        for i, sentence in enumerate(sentences):
            transformed = self._transform_sentence(sentence, i, len(sentences), tone)
            transformed_sentences.append(transformed)
        
        # Add transitions and flow
        narrative_text = self._add_narrative_flow(transformed_sentences)
        
        # Optimize for SEO
        seo_optimized = self._optimize_for_seo(narrative_text, target_audience)
        
        return seo_optimized
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences for processing."""
        # Basic sentence splitting - could be enhanced with NLP
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _transform_sentence(self, sentence: str, position: int, total: int, tone: str) -> str:
        """Transform a technical sentence into engaging prose."""
        # Add engaging opener for first sentence
        if position == 0:
            opener = self._select_pattern("compelling_openers")
            sentence = f"{opener} {sentence.lower()}"
        
        # Add emphasis for important points
        if any(word in sentence.lower() for word in ["critical", "important", "significant"]):
            emphasis = self._select_pattern("emphasis_patterns")
            sentence = f"{emphasis}, {sentence.lower()}"
        
        # Add memorable closer for last sentence
        if position == total - 1:
            closer = self._select_pattern("memorable_closers")
            sentence = f"{sentence}. {closer}."
        
        return sentence
    
    def _add_narrative_flow(self, sentences: List[str]) -> str:
        """Add transitions and improve narrative flow."""
        if not sentences:
            return ""
        
        narrative_parts = [sentences[0]]
        
        for i in range(1, len(sentences)):
            # Add appropriate transition
            transition = self._select_appropriate_transition(sentences[i-1], sentences[i])
            narrative_parts.append(f"{transition}, {sentences[i]}")
        
        return " ".join(narrative_parts)
    
    def _select_appropriate_transition(self, prev_sentence: str, current_sentence: str) -> str:
        """Select appropriate transition based on sentence content."""
        # Simple heuristic - could be enhanced with semantic analysis
        if any(word in current_sentence.lower() for word in ["however", "but", "although"]):
            return self._select_pattern("transition_phrases", filter_type="contrast")
        elif any(word in current_sentence.lower() for word in ["because", "since", "therefore"]):
            return self._select_pattern("transition_phrases", filter_type="causal")
        else:
            return self._select_pattern("transition_phrases", filter_type="additive")
    
    def _optimize_for_seo(self, text: str, audience: str) -> str:
        """Optimize text for SEO while maintaining readability."""
        # Insert relevant keywords naturally
        for category, keywords in self.seo_keywords.items():
            for keyword in keywords[:2]:  # Limit to avoid keyword stuffing
                if keyword.lower() not in text.lower():
                    # Find appropriate insertion point
                    insertion_point = self._find_keyword_insertion_point(text, keyword)
                    if insertion_point:
                        text = text.replace(insertion_point, f"{insertion_point} {keyword}")
        
        return text
    
    def _find_keyword_insertion_point(self, text: str, keyword: str) -> Optional[str]:
        """Find natural insertion point for SEO keywords."""
        sentences = self._split_into_sentences(text)
        # Simple heuristic - insert in middle sentences
        mid_sentences = sentences[len(sentences)//3:2*len(sentences)//3]
        if mid_sentences:
            return mid_sentences[0]
        return None
    
    def _select_pattern(self, pattern_type: str, filter_type: str = None) -> str:
        """Select pattern from available options."""
        patterns = self.clarity_patterns.get(pattern_type, [])
        if not patterns:
            patterns = self.engagement_patterns.get(pattern_type, [])
        
        if filter_type and pattern_type == "transition_phrases":
            filtered_patterns = {
                "contrast": ["However", "In contrast", "Nevertheless"],
                "causal": ["Consequently", "As a result"],
                "additive": ["Furthermore", "Additionally", "Moreover"]
            }
            patterns = filtered_patterns.get(filter_type, patterns)
        
        return patterns[0] if patterns else ""


class ReportCompiler:
    """Main report compilation engine."""
    
    def __init__(self):
        self.narrative_generator = NarrativeGenerator()
        self.multi_criteria_scorer = MultiCriteriaScorer()
        
    def compile_report(self, 
                      report_data: ReportData,
                      report_type: ReportType,
                      include_sections: Optional[List[ReportSection]] = None) -> CompiledReport:
        """Compile a complete hierarchical report."""
        
        report_id = str(uuid.uuid4())
        start_time = datetime.now()
        
        # Default sections based on report type
        if include_sections is None:
            include_sections = self._get_default_sections(report_type)
        
        # Generate all report sections
        sections = {}
        for section in include_sections:
            sections[section] = self._generate_section(
                section, report_data, report_type
            )
        
        # Extract and cite evidence
        cited_evidence = self._extract_cited_evidence(report_data, report_type)
        
        # Generate convergence/divergence assessments
        convergence_assessments = self._assess_decalogo_alignment(
            report_data, cited_evidence
        )
        
        # Calculate overall score
        overall_score = self._calculate_overall_score(
            report_data.scoring_outputs, convergence_assessments
        )
        
        # Compile metadata
        generation_metadata = {
            "generation_time": (datetime.now() - start_time).total_seconds(),
            "evidence_count": len(cited_evidence),
            "assessment_count": len(convergence_assessments),
            "sections_generated": len(sections),
            "report_type": report_type.value,
            "compilation_method": "hierarchical_narrative"
        }
        
        return CompiledReport(
            report_id=report_id,
            report_type=report_type,
            plan_name=report_data.plan_name,
            sections=sections,
            cited_evidence=cited_evidence,
            convergence_assessments=convergence_assessments,
            overall_score=overall_score,
            generation_metadata=generation_metadata,
            created_at=datetime.now()
        )
    
    def _get_default_sections(self, report_type: ReportType) -> List[ReportSection]:
        """Get default sections for each report type."""
        base_sections = [
            ReportSection.EXECUTIVE_SUMMARY,
            ReportSection.STRENGTHS,
            ReportSection.WEAKNESSES,
            ReportSection.DECALOGO_ALIGNMENT
        ]
        
        if report_type == ReportType.MACRO:
            return base_sections + [ReportSection.POLICY_EFFECTS, ReportSection.RECOMMENDATIONS]
        elif report_type == ReportType.MESO:
            return base_sections + [ReportSection.MANAGEMENT_RISKS, ReportSection.RECOMMENDATIONS]
        else:  # MICRO
            return base_sections + [
                ReportSection.MANAGEMENT_RISKS, 
                ReportSection.POLICY_EFFECTS,
                ReportSection.RECOMMENDATIONS,
                ReportSection.APPENDIX
            ]
    
    def _generate_section(self, 
                         section: ReportSection, 
                         report_data: ReportData,
                         report_type: ReportType) -> str:
        """Generate content for a specific report section."""
        
        if section == ReportSection.EXECUTIVE_SUMMARY:
            return self._generate_executive_summary(report_data, report_type)
        elif section == ReportSection.STRENGTHS:
            return self._generate_strengths_section(report_data, report_type)
        elif section == ReportSection.WEAKNESSES:
            return self._generate_weaknesses_section(report_data, report_type)
        elif section == ReportSection.MANAGEMENT_RISKS:
            return self._generate_management_risks_section(report_data, report_type)
        elif section == ReportSection.POLICY_EFFECTS:
            return self._generate_policy_effects_section(report_data, report_type)
        elif section == ReportSection.DECALOGO_ALIGNMENT:
            return self._generate_decalogo_alignment_section(report_data, report_type)
        elif section == ReportSection.RECOMMENDATIONS:
            return self._generate_recommendations_section(report_data, report_type)
        elif section == ReportSection.APPENDIX:
            return self._generate_appendix_section(report_data, report_type)
        else:
            return f"Content for {section.value} section is not yet implemented."
    
    def _generate_executive_summary(self, report_data: ReportData, report_type: ReportType) -> str:
        """Generate executive summary with appropriate granularity."""
        # Extract key insights based on report type
        key_insights = self._extract_key_insights(report_data, report_type)
        
        # Create technical summary
        technical_summary = self._create_technical_summary(key_insights, report_data)
        
        # Transform to engaging narrative
        engaging_summary = self.narrative_generator.generate_engaging_text(
            technical_summary, 
            target_audience="executive",
            tone="authoritative"
        )
        
        return engaging_summary
    
    def _generate_strengths_section(self, report_data: ReportData, report_type: ReportType) -> str:
        """Generate strengths analysis with cited evidence."""
        strengths = []
        
        # Analyze scoring outputs for positive indicators
        for criterion, score_result in report_data.scoring_outputs.items():
            if score_result.total_score > 0.7:  # High performance threshold
                strength_text = f"Strong performance in {criterion}: {score_result.total_score:.2f}"
                evidence_text = " ".join(score_result.evidence[:3])  # Top 3 evidence pieces
                
                technical_content = f"{strength_text}. Supporting evidence includes: {evidence_text}"
                narrative_strength = self.narrative_generator.generate_engaging_text(
                    technical_content,
                    target_audience="non-technical"
                )
                strengths.append(narrative_strength)
        
        return "\n\n".join(strengths) if strengths else "No significant strengths identified in current analysis."
    
    def _generate_weaknesses_section(self, report_data: ReportData, report_type: ReportType) -> str:
        """Generate weaknesses analysis with improvement suggestions."""
        weaknesses = []
        
        # Analyze scoring outputs for areas of concern
        for criterion, score_result in report_data.scoring_outputs.items():
            if score_result.total_score < 0.5:  # Low performance threshold
                weakness_text = f"Area for improvement in {criterion}: {score_result.total_score:.2f}"
                evidence_text = " ".join(score_result.evidence[:2])  # Top 2 evidence pieces
                
                technical_content = f"{weakness_text}. Analysis reveals: {evidence_text}"
                narrative_weakness = self.narrative_generator.generate_engaging_text(
                    technical_content,
                    target_audience="non-technical"
                )
                weaknesses.append(narrative_weakness)
        
        return "\n\n".join(weaknesses) if weaknesses else "No significant weaknesses identified in current analysis."
    
    def _generate_management_risks_section(self, report_data: ReportData, report_type: ReportType) -> str:
        """Generate management risks assessment."""
        # Placeholder implementation - would integrate with risk analysis
        risk_text = "Management risks analysis based on identified gaps and weaknesses in implementation capacity and coordination mechanisms."
        return self.narrative_generator.generate_engaging_text(risk_text)
    
    def _generate_policy_effects_section(self, report_data: ReportData, report_type: ReportType) -> str:
        """Generate policy effects analysis."""
        # Placeholder implementation - would integrate with policy impact analysis
        policy_text = "Policy effects assessment reveals implications for institutional frameworks and regulatory compliance mechanisms."
        return self.narrative_generator.generate_engaging_text(policy_text)
    
    def _generate_decalogo_alignment_section(self, report_data: ReportData, report_type: ReportType) -> str:
        """Generate Decalogo alignment analysis."""
        alignment_sections = []
        
        for norm_ref in report_data.normative_references:
            for decalogo_ref in norm_ref.decalogo_references:
                alignment_text = (f"Alignment with {decalogo_ref.point.value}: "
                                f"Relevance score {decalogo_ref.relevance_score:.2f}. "
                                f"Reference type: {decalogo_ref.reference_type.value}.")
                
                if decalogo_ref.text_excerpts:
                    evidence = " ".join(decalogo_ref.text_excerpts[:2])
                    alignment_text += f" Supporting evidence: {evidence}"
                
                narrative_alignment = self.narrative_generator.generate_engaging_text(alignment_text)
                alignment_sections.append(narrative_alignment)
        
        return "\n\n".join(alignment_sections) if alignment_sections else "Limited alignment data available for analysis."
    
    def _generate_recommendations_section(self, report_data: ReportData, report_type: ReportType) -> str:
        """Generate actionable recommendations."""
        recommendations = []
        
        # Extract recommendations from normative references
        for norm_ref in report_data.normative_references:
            for recommendation in norm_ref.alignment_recommendations:
                narrative_rec = self.narrative_generator.generate_engaging_text(
                    recommendation,
                    target_audience="decision-makers"
                )
                recommendations.append(narrative_rec)
        
        return "\n\n".join(recommendations) if recommendations else "Specific recommendations will be developed based on detailed analysis findings."
    
    def _generate_appendix_section(self, report_data: ReportData, report_type: ReportType) -> str:
        """Generate technical appendix with detailed data."""
        appendix_content = "Technical appendix containing detailed scoring matrices, evidence tables, and methodological notes."
        return self.narrative_generator.generate_engaging_text(appendix_content)
    
    def _extract_cited_evidence(self, report_data: ReportData, report_type: ReportType) -> List[CitedEvidence]:
        """Extract and properly cite evidence with page references."""
        cited_evidence = []
        
        for evidence_response in report_data.evidence_responses:
            for cluster in evidence_response.evidence_clusters:
                for evidence in cluster.evidence_list:
                    # Generate proper citation
                    page_ref = f"p. {evidence.start_position // 500 + 1}"  # Approximate page
                    citation = f"Document {evidence.source_document_id[:8]}..."
                    confidence = self._determine_confidence_level(evidence.confidence_score)
                    context = evidence.context[:200] + "..." if len(evidence.context) > 200 else evidence.context
                    
                    cited_evidence.append(CitedEvidence(
                        evidence=evidence,
                        page_reference=page_ref,
                        citation_text=citation,
                        confidence_level=confidence,
                        context_snippet=context
                    ))
        
        return cited_evidence
    
    def _assess_decalogo_alignment(self, 
                                 report_data: ReportData,
                                 cited_evidence: List[CitedEvidence]) -> List[ConvergenceDivergenceAssessment]:
        """Assess convergence/divergence against Decalogo framework."""
        assessments = []
        
        for norm_ref in report_data.normative_references:
            for decalogo_ref in norm_ref.decalogo_references:
                # Determine alignment type
                alignment_type = self._determine_alignment_type(decalogo_ref)
                
                # Find supporting evidence
                supporting_evidence = [
                    ce for ce in cited_evidence
                    if any(excerpt in ce.evidence.content for excerpt in decalogo_ref.text_excerpts)
                ]
                
                # Generate narrative explanation
                narrative = self._generate_alignment_narrative(decalogo_ref, alignment_type)
                
                assessments.append(ConvergenceDivergenceAssessment(
                    decalogo_point=decalogo_ref.point,
                    alignment_type=alignment_type,
                    alignment_strength=decalogo_ref.alignment_strength,
                    evidence_supporting=supporting_evidence,
                    narrative_explanation=narrative,
                    score=decalogo_ref.relevance_score
                ))
        
        return assessments
    
    def _determine_alignment_type(self, decalogo_ref: DecalogoReference) -> str:
        """Determine if alignment is convergent, divergent, or neutral."""
        if decalogo_ref.relevance_score > 0.7:
            return "convergent"
        elif decalogo_ref.relevance_score < 0.3:
            return "divergent"
        else:
            return "neutral"
    
    def _generate_alignment_narrative(self, decalogo_ref: DecalogoReference, alignment_type: str) -> str:
        """Generate narrative explanation for alignment assessment."""
        base_text = (f"Analysis of {decalogo_ref.point.value} reveals {alignment_type} alignment "
                    f"with strength level {decalogo_ref.alignment_strength.value}.")
        
        if decalogo_ref.context_description:
            base_text += f" Context: {decalogo_ref.context_description}"
        
        return self.narrative_generator.generate_engaging_text(base_text)
    
    def _calculate_overall_score(self, 
                               scoring_outputs: Dict[str, ScoreResult],
                               convergence_assessments: List[ConvergenceDivergenceAssessment]) -> float:
        """Calculate overall report score."""
        # Combine scoring outputs
        if scoring_outputs:
            avg_score = sum(result.total_score for result in scoring_outputs.values()) / len(scoring_outputs)
        else:
            avg_score = 0.0
        
        # Factor in Decalogo alignment
        if convergence_assessments:
            alignment_score = sum(assessment.score for assessment in convergence_assessments) / len(convergence_assessments)
            overall_score = (avg_score * 0.7) + (alignment_score * 0.3)
        else:
            overall_score = avg_score
        
        return min(max(overall_score, 0.0), 1.0)  # Ensure 0-1 range
    
    def _extract_key_insights(self, report_data: ReportData, report_type: ReportType) -> Dict[str, Any]:
        """Extract key insights based on report type granularity."""
        insights = {
            "performance_summary": {},
            "critical_findings": [],
            "normative_alignment": {}
        }
        
        # Performance summary from scoring outputs
        for criterion, score_result in report_data.scoring_outputs.items():
            insights["performance_summary"][criterion] = {
                "score": score_result.total_score,
                "confidence": score_result.confidence,
                "evidence_count": len(score_result.evidence)
            }
        
        # Critical findings (high/low scores)
        for criterion, score_result in report_data.scoring_outputs.items():
            if score_result.total_score > 0.8 or score_result.total_score < 0.3:
                insights["critical_findings"].append({
                    "criterion": criterion,
                    "score": score_result.total_score,
                    "significance": "high" if score_result.total_score > 0.8 else "low"
                })
        
        return insights
    
    def _create_technical_summary(self, insights: Dict[str, Any], report_data: ReportData) -> str:
        """Create technical summary from insights."""
        summary_parts = [f"Analysis of {report_data.plan_name} reveals:"]
        
        # Performance overview
        if insights["performance_summary"]:
            avg_performance = sum(
                data["score"] for data in insights["performance_summary"].values()
            ) / len(insights["performance_summary"])
            summary_parts.append(f"Overall performance score: {avg_performance:.2f}")
        
        # Critical findings
        if insights["critical_findings"]:
            high_performers = [f for f in insights["critical_findings"] if f["significance"] == "high"]
            low_performers = [f for f in insights["critical_findings"] if f["significance"] == "low"]
            
            if high_performers:
                summary_parts.append(f"Strong performance areas: {', '.join([f['criterion'] for f in high_performers])}")
            if low_performers:
                summary_parts.append(f"Areas requiring attention: {', '.join([f['criterion'] for f in low_performers])}")
        
        return ". ".join(summary_parts) + "."
    
    def _determine_confidence_level(self, confidence_score: float) -> str:
        """Determine qualitative confidence level."""
        if confidence_score >= 0.8:
            return "High"
        elif confidence_score >= 0.6:
            return "Medium"
        elif confidence_score >= 0.4:
            return "Low"
        else:
            return "Very Low"


# Factory function for easy instantiation
def create_report_compiler() -> ReportCompiler:
    """Create a configured ReportCompiler instance."""
    return ReportCompiler()