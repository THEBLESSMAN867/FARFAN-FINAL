from typing import Dict, List, Optional, Any
from enum import Enum
from uuid import UUID

from pydantic import Field, validator

from .base import BaseModel


class DecalogoPoint(str, Enum):
    """Decálogo reference points."""
    POINT_1 = "point_1"
    POINT_2 = "point_2" 
    POINT_3 = "point_3"
    POINT_4 = "point_4"
    POINT_5 = "point_5"
    POINT_6 = "point_6"
    POINT_7 = "point_7"
    POINT_8 = "point_8"
    POINT_9 = "point_9"
    POINT_10 = "point_10"


class DNPValueChainElement(str, Enum):
    """DNP (Departamento Nacional de Planeación) value chain elements."""
    PLANNING = "planning"
    FORMULATION = "formulation"
    IMPLEMENTATION = "implementation"
    MONITORING = "monitoring"
    EVALUATION = "evaluation"
    FEEDBACK = "feedback"
    COORDINATION = "coordination"
    RESOURCE_ALLOCATION = "resource_allocation"
    RISK_MANAGEMENT = "risk_management"
    STAKEHOLDER_ENGAGEMENT = "stakeholder_engagement"
    KNOWLEDGE_MANAGEMENT = "knowledge_management"
    INSTITUTIONAL_STRENGTHENING = "institutional_strengthening"


class ReferenceType(str, Enum):
    """Types of normative references."""
    DIRECT_CITATION = "direct_citation"
    IMPLICIT_REFERENCE = "implicit_reference"
    CONCEPTUAL_ALIGNMENT = "conceptual_alignment"
    CONTRADICTION = "contradiction"
    PARTIAL_ALIGNMENT = "partial_alignment"


class AlignmentStrength(str, Enum):
    """Strength of alignment with normative framework."""
    VERY_WEAK = "very_weak"
    WEAK = "weak" 
    MODERATE = "moderate"
    STRONG = "strong"
    VERY_STRONG = "very_strong"


class DecalogoReference(BaseModel):
    """Reference to specific Decálogo points."""
    
    point: DecalogoPoint = Field(..., description="Decálogo point referenced")
    reference_type: ReferenceType = Field(..., description="Type of reference")
    alignment_strength: AlignmentStrength = Field(..., description="Strength of alignment")
    
    # Detailed mapping
    specific_clause: Optional[str] = Field(None, description="Specific clause or section referenced")
    page_numbers: List[int] = Field(default_factory=list, description="Page numbers where reference appears")
    text_excerpts: List[str] = Field(default_factory=list, description="Relevant text excerpts")
    
    # Analysis
    relevance_score: float = Field(..., ge=0.0, le=1.0, description="Relevance to the Decálogo point")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence in the reference mapping")
    completeness_score: float = Field(..., ge=0.0, le=1.0, description="Completeness of coverage")
    
    # Context
    context_description: Optional[str] = Field(None, description="Context of the reference")
    interpretation_notes: List[str] = Field(default_factory=list, description="Interpretation notes")
    validation_status: Optional[str] = Field(None, description="Validation status of the reference")


class DNPReference(BaseModel):
    """Reference to DNP value chain elements."""
    
    element: DNPValueChainElement = Field(..., description="DNP value chain element")
    reference_type: ReferenceType = Field(..., description="Type of reference")
    alignment_strength: AlignmentStrength = Field(..., description="Strength of alignment")
    
    # Process mapping
    process_stage: Optional[str] = Field(None, description="Specific process stage")
    functional_area: Optional[str] = Field(None, description="Functional area within element")
    stakeholders_involved: List[str] = Field(default_factory=list, description="Stakeholders involved")
    
    # Implementation details
    implementation_requirements: List[str] = Field(default_factory=list, description="Implementation requirements")
    resource_implications: List[str] = Field(default_factory=list, description="Resource implications")
    timeline_considerations: Optional[str] = Field(None, description="Timeline considerations")
    
    # Metrics
    coverage_score: float = Field(..., ge=0.0, le=1.0, description="Coverage of the value chain element")
    applicability_score: float = Field(..., ge=0.0, le=1.0, description="Applicability to the element")
    implementation_feasibility: float = Field(..., ge=0.0, le=1.0, description="Implementation feasibility")
    
    # Documentation
    supporting_documentation: List[str] = Field(default_factory=list, description="Supporting documentation")
    methodological_notes: List[str] = Field(default_factory=list, description="Methodological notes")


class CrossReferenceMapping(BaseModel):
    """Mapping between Decálogo points and DNP elements."""
    
    decalogo_point: DecalogoPoint = Field(..., description="Decálogo point")
    dnp_element: DNPValueChainElement = Field(..., description="DNP value chain element")
    
    # Relationship characteristics
    relationship_type: str = Field(..., description="Type of relationship")
    relationship_strength: AlignmentStrength = Field(..., description="Strength of relationship")
    bi_directional: bool = Field(default=True, description="Whether relationship is bi-directional")
    
    # Analysis
    synergy_score: float = Field(..., ge=0.0, le=1.0, description="Synergy between point and element")
    conflict_score: float = Field(..., ge=0.0, le=1.0, description="Potential conflict score")
    complementarity_score: float = Field(..., ge=0.0, le=1.0, description="Complementarity score")
    
    # Documentation
    relationship_rationale: Optional[str] = Field(None, description="Rationale for the relationship")
    evidence_supporting: List[str] = Field(default_factory=list, description="Evidence supporting relationship")


class NormativeReference(BaseModel):
    """Links evidence to specific Decálogo points and DNP value chain elements."""
    
    # Core references
    evidence_id: UUID = Field(..., description="Reference to associated evidence")
    
    # Normative framework references
    decalogo_references: List[DecalogoReference] = Field(
        default_factory=list, 
        description="References to Decálogo points"
    )
    dnp_references: List[DNPReference] = Field(
        default_factory=list,
        description="References to DNP value chain elements" 
    )
    
    # Cross-references
    cross_reference_mappings: List[CrossReferenceMapping] = Field(
        default_factory=list,
        description="Mappings between Decálogo and DNP elements"
    )
    
    # Overall assessment
    overall_alignment_score: float = Field(..., ge=0.0, le=1.0, description="Overall alignment score")
    normative_completeness: float = Field(..., ge=0.0, le=1.0, description="Completeness of normative coverage")
    consistency_score: float = Field(..., ge=0.0, le=1.0, description="Internal consistency score")
    
    # Gap analysis
    decalogo_gaps: List[DecalogoPoint] = Field(default_factory=list, description="Uncovered Decálogo points")
    dnp_gaps: List[DNPValueChainElement] = Field(default_factory=list, description="Uncovered DNP elements")
    critical_gaps: List[str] = Field(default_factory=list, description="Critical normative gaps")
    
    # Recommendations
    alignment_recommendations: List[str] = Field(default_factory=list, description="Alignment recommendations")
    improvement_priorities: List[str] = Field(default_factory=list, description="Improvement priorities")
    
    # Metadata
    analysis_methodology: Optional[str] = Field(None, description="Analysis methodology used")
    analyst_notes: List[str] = Field(default_factory=list, description="Analyst notes and observations")
    validation_status: Optional[str] = Field(None, description="Validation status")
    last_review_date: Optional[str] = Field(None, description="Last review date")
    
    # Quality assurance
    review_comments: List[str] = Field(default_factory=list, description="Review comments")
    approval_status: Optional[str] = Field(None, description="Approval status")
    reviewer_id: Optional[str] = Field(None, description="Reviewer identifier")
    
    @validator('overall_alignment_score')
    def calculate_overall_alignment(cls, v, values):
        """Calculate overall alignment score from components."""
        decalogo_refs = values.get('decalogo_references', [])
        dnp_refs = values.get('dnp_references', [])
        
        if not decalogo_refs and not dnp_refs:
            return 0.0
        
        decalogo_scores = [ref.relevance_score for ref in decalogo_refs]
        dnp_scores = [ref.coverage_score for ref in dnp_refs]
        
        all_scores = decalogo_scores + dnp_scores
        return sum(all_scores) / len(all_scores) if all_scores else 0.0
    
    @validator('decalogo_gaps')
    def calculate_decalogo_gaps(cls, v, values):
        """Calculate missing Decálogo points."""
        referenced_points = set()
        decalogo_refs = values.get('decalogo_references', [])
        
        for ref in decalogo_refs:
            referenced_points.add(ref.point)
        
        all_points = set(DecalogoPoint)
        return list(all_points - referenced_points)
    
    @validator('dnp_gaps')
    def calculate_dnp_gaps(cls, v, values):
        """Calculate missing DNP value chain elements."""
        referenced_elements = set()
        dnp_refs = values.get('dnp_references', [])
        
        for ref in dnp_refs:
            referenced_elements.add(ref.element)
        
        all_elements = set(DNPValueChainElement)
        return list(all_elements - referenced_elements)
    
    def get_strongest_decalogo_alignment(self) -> Optional[DecalogoReference]:
        """Get the strongest Decálogo alignment."""
        if not self.decalogo_references:
            return None
        return max(self.decalogo_references, key=lambda x: x.relevance_score)
    
    def get_strongest_dnp_alignment(self) -> Optional[DNPReference]:
        """Get the strongest DNP alignment.""" 
        if not self.dnp_references:
            return None
        return max(self.dnp_references, key=lambda x: x.coverage_score)
    
    def get_alignment_summary(self) -> Dict[str, Any]:
        """Get summary of normative alignments."""
        return {
            'total_decalogo_references': len(self.decalogo_references),
            'total_dnp_references': len(self.dnp_references),
            'decalogo_coverage_percentage': (
                (len(DecalogoPoint) - len(self.decalogo_gaps)) / len(DecalogoPoint) * 100
            ),
            'dnp_coverage_percentage': (
                (len(DNPValueChainElement) - len(self.dnp_gaps)) / len(DNPValueChainElement) * 100
            ),
            'overall_alignment_score': self.overall_alignment_score,
            'normative_completeness': self.normative_completeness,
            'consistency_score': self.consistency_score,
            'critical_gaps_count': len(self.critical_gaps)
        }
    
    def dict_for_vector_db(self) -> Dict[str, Any]:
        """Export model data optimized for vector database storage."""
        data = super().dict_for_vector_db()
        
        # Add searchable reference summaries
        data['decalogo_points_referenced'] = [ref.point.value for ref in self.decalogo_references]
        data['dnp_elements_referenced'] = [ref.element.value for ref in self.dnp_references]
        data['alignment_summary'] = self.get_alignment_summary()
        
        # Add strongest alignments for quick filtering
        strongest_decalogo = self.get_strongest_decalogo_alignment()
        if strongest_decalogo:
            data['strongest_decalogo_point'] = strongest_decalogo.point.value
            data['strongest_decalogo_score'] = strongest_decalogo.relevance_score
        
        strongest_dnp = self.get_strongest_dnp_alignment()
        if strongest_dnp:
            data['strongest_dnp_element'] = strongest_dnp.element.value
            data['strongest_dnp_score'] = strongest_dnp.coverage_score
        
        return data