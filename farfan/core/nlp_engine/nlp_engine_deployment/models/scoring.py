from typing import Dict, List, Optional
from enum import Enum

import numpy as np
from pydantic import Field, validator, root_validator

from .base import BaseModel


class ScoringMethod(str, Enum):
    """Supported multi-criteria scoring methods."""
    AHP = "ahp"  # Analytic Hierarchy Process
    TOPSIS = "topsis"  # Technique for Order Preference by Similarity to Ideal Solution
    WEIGHTED_SUM = "weighted_sum"
    HYBRID = "hybrid"


class ConfidenceLevel(str, Enum):
    """Confidence levels for scoring."""
    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


class AHPScores(BaseModel):
    """AHP (Analytic Hierarchy Process) scoring components."""
    
    consistency_ratio: float = Field(..., ge=0.0, le=1.0, description="AHP consistency ratio")
    priority_vector: List[float] = Field(..., description="Priority weights for criteria")
    criteria_names: List[str] = Field(..., description="Names of evaluation criteria")
    pairwise_matrix: List[List[float]] = Field(..., description="Pairwise comparison matrix")
    overall_score: float = Field(..., ge=0.0, le=1.0, description="Final AHP score")
    
    @validator('pairwise_matrix')
    def validate_matrix(cls, v, values):
        """Validate pairwise comparison matrix properties."""
        if not v:
            return v
        
        n = len(v)
        if n == 0:
            return v
            
        # Check square matrix
        for row in v:
            if len(row) != n:
                raise ValueError('Pairwise matrix must be square')
        
        # Check diagonal elements are 1
        for i in range(n):
            if abs(v[i][i] - 1.0) > 1e-6:
                raise ValueError('Diagonal elements must be 1')
        
        # Check reciprocal property
        for i in range(n):
            for j in range(n):
                if abs(v[i][j] * v[j][i] - 1.0) > 1e-6:
                    raise ValueError('Matrix must satisfy reciprocal property: a_ij = 1/a_ji')
        
        return v


class TOPSISScores(BaseModel):
    """TOPSIS scoring components."""
    
    distance_to_ideal: float = Field(..., ge=0.0, description="Distance to positive ideal solution")
    distance_to_anti_ideal: float = Field(..., ge=0.0, description="Distance to negative ideal solution")
    relative_closeness: float = Field(..., ge=0.0, le=1.0, description="Relative closeness to ideal")
    criteria_scores: List[float] = Field(..., description="Normalized scores for each criterion")
    criteria_weights: List[float] = Field(..., description="Weights for each criterion")
    overall_score: float = Field(..., ge=0.0, le=1.0, description="Final TOPSIS score")
    
    @validator('criteria_weights')
    def validate_weights_sum(cls, v):
        """Ensure weights sum to 1."""
        if abs(sum(v) - 1.0) > 1e-6:
            raise ValueError('Criteria weights must sum to 1')
        return v


class CompletenessMetrics(BaseModel):
    """Completeness assessment metrics."""
    
    information_coverage: float = Field(..., ge=0.0, le=1.0, description="Information coverage score")
    required_elements_present: int = Field(..., ge=0, description="Number of required elements present")
    total_required_elements: int = Field(..., ge=0, description="Total number of required elements")
    missing_elements: List[str] = Field(default_factory=list, description="List of missing elements")
    completeness_percentage: float = Field(..., ge=0.0, le=100.0, description="Overall completeness percentage")
    
    @validator('completeness_percentage')
    def calculate_completeness(cls, v, values):
        """Calculate completeness percentage from present/total elements."""
        present = values.get('required_elements_present', 0)
        total = values.get('total_required_elements', 1)
        if total > 0:
            return (present / total) * 100.0
        return 0.0


class CoherenceMetrics(BaseModel):
    """Coherence assessment metrics."""
    
    logical_consistency: float = Field(..., ge=0.0, le=1.0, description="Logical consistency score")
    semantic_coherence: float = Field(..., ge=0.0, le=1.0, description="Semantic coherence score")
    structural_coherence: float = Field(..., ge=0.0, le=1.0, description="Structural coherence score")
    temporal_coherence: float = Field(..., ge=0.0, le=1.0, description="Temporal coherence score")
    contradiction_count: int = Field(default=0, ge=0, description="Number of detected contradictions")
    coherence_issues: List[str] = Field(default_factory=list, description="List of coherence issues")
    overall_coherence: float = Field(..., ge=0.0, le=1.0, description="Overall coherence score")
    
    @validator('overall_coherence')
    def calculate_overall_coherence(cls, v, values):
        """Calculate overall coherence from component scores."""
        scores = [
            values.get('logical_consistency', 0.0),
            values.get('semantic_coherence', 0.0),
            values.get('structural_coherence', 0.0),
            values.get('temporal_coherence', 0.0)
        ]
        return np.mean(scores) if scores else 0.0


class Scoring(BaseModel):
    """Multi-criteria scoring model with AHP and TOPSIS methodologies."""
    
    # Basic scoring information
    evidence_id: str = Field(..., description="Reference to associated evidence")
    scoring_method: ScoringMethod = Field(..., description="Primary scoring methodology used")
    confidence_level: ConfidenceLevel = Field(..., description="Confidence in the scoring")
    
    # Method-specific scores
    ahp_scores: Optional[AHPScores] = Field(None, description="AHP scoring results")
    topsis_scores: Optional[TOPSISScores] = Field(None, description="TOPSIS scoring results")
    
    # Quality metrics
    completeness_metrics: CompletenessMetrics = Field(..., description="Completeness assessment")
    coherence_metrics: CoherenceMetrics = Field(..., description="Coherence assessment")
    
    # Final aggregated scores
    final_score: float = Field(..., ge=0.0, le=1.0, description="Final aggregated score")
    quality_score: float = Field(..., ge=0.0, le=1.0, description="Overall quality score")
    reliability_score: float = Field(..., ge=0.0, le=1.0, description="Reliability assessment")
    
    # Scoring metadata
    criteria_used: List[str] = Field(default_factory=list, description="List of evaluation criteria")
    weights_applied: Dict[str, float] = Field(default_factory=dict, description="Weights for each criterion")
    normalization_method: Optional[str] = Field(None, description="Normalization method applied")
    
    # Explanation and justification
    scoring_rationale: Optional[str] = Field(None, description="Rationale for the scoring")
    key_strengths: List[str] = Field(default_factory=list, description="Identified strengths")
    key_weaknesses: List[str] = Field(default_factory=list, description="Identified weaknesses")
    improvement_suggestions: List[str] = Field(default_factory=list, description="Suggestions for improvement")
    
    @root_validator
    def validate_scoring_consistency(cls, values):
        """Validate consistency between scoring method and available scores."""
        method = values.get('scoring_method')
        ahp_scores = values.get('ahp_scores')
        topsis_scores = values.get('topsis_scores')
        
        if method == ScoringMethod.AHP and ahp_scores is None:
            raise ValueError('AHP scores required when using AHP method')
        
        if method == ScoringMethod.TOPSIS and topsis_scores is None:
            raise ValueError('TOPSIS scores required when using TOPSIS method')
        
        if method == ScoringMethod.HYBRID and (ahp_scores is None or topsis_scores is None):
            raise ValueError('Both AHP and TOPSIS scores required for hybrid method')
        
        return values
    
    @validator('weights_applied')
    def validate_weights(cls, v):
        """Validate that weights sum to 1 if provided."""
        if v and abs(sum(v.values()) - 1.0) > 1e-6:
            raise ValueError('Criterion weights must sum to 1')
        return v
    
    def calculate_composite_score(self) -> float:
        """Calculate composite score based on available methods."""
        scores = []
        
        if self.ahp_scores:
            scores.append(self.ahp_scores.overall_score)
        
        if self.topsis_scores:
            scores.append(self.topsis_scores.overall_score)
        
        if self.scoring_method == ScoringMethod.HYBRID and len(scores) == 2:
            return np.mean(scores)
        elif scores:
            return scores[0]
        
        return self.final_score
    
    def get_score_summary(self) -> Dict[str, float]:
        """Get summary of all scores."""
        summary = {
            'final_score': self.final_score,
            'quality_score': self.quality_score,
            'reliability_score': self.reliability_score,
            'completeness': self.completeness_metrics.completeness_percentage / 100.0,
            'coherence': self.coherence_metrics.overall_coherence
        }
        
        if self.ahp_scores:
            summary['ahp_score'] = self.ahp_scores.overall_score
        
        if self.topsis_scores:
            summary['topsis_score'] = self.topsis_scores.overall_score
        
        return summary