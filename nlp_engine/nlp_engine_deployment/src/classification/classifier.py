"""
Main classification system that assigns evidence to dimensions, questions, Decalogue points, and DNP standards.
"""

from typing import List, Set, Dict, Any, Optional
import re
from datetime import datetime

from ..models.evidence import (
    Evidence, EvidenceQuestion, ClassificationMetadata,
    EvidenceDimension, DecaloguePoint, DNPStandard
)
from .rules import ClassificationRuleEngine


class EvidenceClassifier:
    """
    Main classifier that maps evidence metadata to taxonomic categories.
    """
    
    def __init__(self, rule_engine: Optional[ClassificationRuleEngine] = None):
        """Initialize classifier with optional custom rule engine."""
        self.rule_engine = rule_engine or ClassificationRuleEngine()
        self.questions_registry: Dict[str, EvidenceQuestion] = {}
        
    def register_question(self, question: EvidenceQuestion) -> None:
        """Register a question for classification mapping."""
        self.questions_registry[question.id] = question
        
    def classify_evidence(self, evidence: Evidence) -> ClassificationMetadata:
        """
        Classify evidence across all four taxonomic axes.
        
        Args:
            evidence: Evidence object to classify
            
        Returns:
            ClassificationMetadata with assigned categories
        """
        # Extract classification features from evidence
        features = self._extract_features(evidence)
        
        # Classify across all dimensions
        dimensions = self._classify_dimensions(features, evidence)
        questions = self._classify_questions(features, evidence)
        decalogue_points = self._classify_decalogue_points(features, evidence)
        dnp_standards = self._classify_dnp_standards(features, evidence)
        
        # Calculate confidence score
        confidence = self._calculate_confidence(dimensions, questions, decalogue_points, dnp_standards)
        
        return ClassificationMetadata(
            dimensions=dimensions,
            questions=questions,
            decalogue_points=decalogue_points,
            dnp_standards=dnp_standards,
            confidence_score=confidence,
            classification_date=datetime.now(),
            classifier_version="1.0.0"
        )
    
    def _extract_features(self, evidence: Evidence) -> Dict[str, Any]:
        """Extract features from evidence for classification."""
        text_content = f"{evidence.title} {evidence.content}".lower()
        
        return {
            'text_content': text_content,
            'title': evidence.title.lower(),
            'content': evidence.content.lower(),
            'source': evidence.source.lower(),
            'evidence_type': evidence.evidence_type,
            'metadata': evidence.metadata,
            'word_count': len(text_content.split()),
            'keywords': self._extract_keywords(text_content)
        }
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract relevant keywords from text content."""
        # Simple keyword extraction - can be enhanced with NLP
        keywords = []
        
        # Financial keywords
        financial_terms = ['revenue', 'profit', 'cost', 'budget', 'financial', 'money', 'investment', 'roi']
        keywords.extend([term for term in financial_terms if term in text])
        
        # Operational keywords  
        operational_terms = ['process', 'operations', 'efficiency', 'performance', 'workflow', 'production']
        keywords.extend([term for term in operational_terms if term in text])
        
        # Risk keywords
        risk_terms = ['risk', 'threat', 'vulnerability', 'mitigation', 'compliance', 'audit']
        keywords.extend([term for term in risk_terms if term in text])
        
        return list(set(keywords))
    
    def _classify_dimensions(self, features: Dict[str, Any], evidence: Evidence) -> Set[EvidenceDimension]:
        """Classify evidence into dimensions."""
        dimensions = set()
        text = features['text_content']
        keywords = features['keywords']
        
        # Apply rule-based classification
        if self.rule_engine.matches_financial_criteria(text, keywords):
            dimensions.add(EvidenceDimension.FINANCIAL)
            
        if self.rule_engine.matches_operational_criteria(text, keywords):
            dimensions.add(EvidenceDimension.OPERATIONAL)
            
        if self.rule_engine.matches_strategic_criteria(text, keywords):
            dimensions.add(EvidenceDimension.STRATEGIC)
            
        if self.rule_engine.matches_compliance_criteria(text, keywords):
            dimensions.add(EvidenceDimension.COMPLIANCE)
            
        if self.rule_engine.matches_risk_criteria(text, keywords):
            dimensions.add(EvidenceDimension.RISK_MANAGEMENT)
            
        if self.rule_engine.matches_stakeholder_criteria(text, keywords):
            dimensions.add(EvidenceDimension.STAKEHOLDER_ENGAGEMENT)
            
        if self.rule_engine.matches_sustainability_criteria(text, keywords):
            dimensions.add(EvidenceDimension.SUSTAINABILITY)
            
        if self.rule_engine.matches_innovation_criteria(text, keywords):
            dimensions.add(EvidenceDimension.INNOVATION)
        
        return dimensions
    
    def _classify_questions(self, features: Dict[str, Any], evidence: Evidence) -> List[str]:
        """Map evidence to relevant questions."""
        relevant_questions = []
        
        # Match against registered questions
        for question_id, question in self.questions_registry.items():
            if self._question_matches_evidence(question, features):
                relevant_questions.append(question_id)
        
        return relevant_questions
    
    def _question_matches_evidence(self, question: EvidenceQuestion, features: Dict[str, Any]) -> bool:
        """Check if a question is relevant to the evidence."""
        text = features['text_content']
        
        # Simple text matching - can be enhanced
        question_keywords = question.text.lower().split()
        question_tags = [tag.lower() for tag in question.tags]
        
        for keyword in question_keywords:
            if keyword in text:
                return True
                
        for tag in question_tags:
            if tag in text:
                return True
                
        return False
    
    def _classify_decalogue_points(self, features: Dict[str, Any], evidence: Evidence) -> Set[DecaloguePoint]:
        """Classify evidence against Decalogue points."""
        decalogue_points = set()
        text = features['text_content']
        
        if self.rule_engine.matches_transparency_criteria(text):
            decalogue_points.add(DecaloguePoint.TRANSPARENCY)
            
        if self.rule_engine.matches_accountability_criteria(text):
            decalogue_points.add(DecaloguePoint.ACCOUNTABILITY)
            
        if self.rule_engine.matches_integrity_criteria(text):
            decalogue_points.add(DecaloguePoint.INTEGRITY)
            
        if self.rule_engine.matches_fairness_criteria(text):
            decalogue_points.add(DecaloguePoint.FAIRNESS)
            
        if self.rule_engine.matches_responsibility_criteria(text):
            decalogue_points.add(DecaloguePoint.RESPONSIBILITY)
            
        if self.rule_engine.matches_sustainability_decalogue_criteria(text):
            decalogue_points.add(DecaloguePoint.SUSTAINABILITY)
            
        if self.rule_engine.matches_innovation_decalogue_criteria(text):
            decalogue_points.add(DecaloguePoint.INNOVATION)
            
        if self.rule_engine.matches_collaboration_criteria(text):
            decalogue_points.add(DecaloguePoint.COLLABORATION)
            
        if self.rule_engine.matches_excellence_criteria(text):
            decalogue_points.add(DecaloguePoint.EXCELLENCE)
            
        if self.rule_engine.matches_ethical_conduct_criteria(text):
            decalogue_points.add(DecaloguePoint.ETHICAL_CONDUCT)
        
        return decalogue_points
    
    def _classify_dnp_standards(self, features: Dict[str, Any], evidence: Evidence) -> Set[DNPStandard]:
        """Classify evidence against DNP standards."""
        dnp_standards = set()
        text = features['text_content']
        
        if self.rule_engine.matches_governance_criteria(text):
            dnp_standards.add(DNPStandard.GOVERNANCE)
            
        if self.rule_engine.matches_strategy_dnp_criteria(text):
            dnp_standards.add(DNPStandard.STRATEGY)
            
        if self.rule_engine.matches_risk_dnp_criteria(text):
            dnp_standards.add(DNPStandard.RISK_MANAGEMENT)
            
        if self.rule_engine.matches_metrics_criteria(text):
            dnp_standards.add(DNPStandard.METRICS_TARGETS)
            
        if self.rule_engine.matches_value_creation_criteria(text):
            dnp_standards.add(DNPStandard.VALUE_CREATION)
            
        if self.rule_engine.matches_stakeholder_capitalism_criteria(text):
            dnp_standards.add(DNPStandard.STAKEHOLDER_CAPITALISM)
            
        if self.rule_engine.matches_reporting_criteria(text):
            dnp_standards.add(DNPStandard.REPORTING_DISCLOSURE)
            
        if self.rule_engine.matches_assurance_criteria(text):
            dnp_standards.add(DNPStandard.ASSURANCE)
        
        return dnp_standards
    
    def _calculate_confidence(self, dimensions: Set[EvidenceDimension], questions: List[str], 
                            decalogue_points: Set[DecaloguePoint], dnp_standards: Set[DNPStandard]) -> float:
        """Calculate confidence score for classification."""
        # Simple confidence calculation based on number of classifications
        total_classifications = len(dimensions) + len(questions) + len(decalogue_points) + len(dnp_standards)
        
        if total_classifications == 0:
            return 0.1  # Low confidence if no classifications
        elif total_classifications <= 3:
            return 0.6  # Medium confidence
        else:
            return 0.9  # High confidence
    
    def reclassify_evidence(self, evidence: Evidence) -> Evidence:
        """Reclassify existing evidence and update its classification."""
        new_classification = self.classify_evidence(evidence)
        evidence.update_classification(new_classification)
        return evidence