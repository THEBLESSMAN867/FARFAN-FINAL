from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from datetime import datetime
import numpy as np
from pydantic import Field, validator, root_validator

from .base import BaseModel
from .scoring import Scoring
from .predictive_features import DocumentFeatures, MunicipalContext, PredictiveModel


class PredictionConfidence(str, Enum):
    """Confidence levels for predictions."""
    VERY_LOW = "very_low"      # 0-0.3
    LOW = "low"                # 0.3-0.5
    MEDIUM = "medium"          # 0.5-0.7
    HIGH = "high"              # 0.7-0.85
    VERY_HIGH = "very_high"    # 0.85-1.0


class RecommendationType(str, Enum):
    """Types of intelligent recommendations."""
    STRUCTURAL = "structural"      # Document structure improvements
    CONTENT = "content"            # Content enhancement
    EVIDENCE = "evidence"          # Evidence strengthening
    INDICATORS = "indicators"      # Indicator improvements
    BUDGET = "budget"             # Budget detail enhancements
    TEMPORAL = "temporal"         # Timeline and milestone improvements
    THEMATIC = "thematic"         # Thematic coverage improvements


class PredictiveScoring(BaseModel):
    """Predictive scoring results with machine learning enhancements."""
    
    # Base scoring reference
    base_scoring: Scoring = Field(..., description="Base scoring from traditional methods")
    
    # Predictive elements
    predicted_score: float = Field(..., ge=0.0, le=1.0, description="ML-predicted score")
    prediction_confidence: PredictionConfidence = Field(..., description="Confidence in prediction")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Numerical confidence score")
    
    # Feature contributions
    feature_contributions: Dict[str, float] = Field(default_factory=dict,
        description="Contribution of each feature to the prediction")
    top_positive_features: List[str] = Field(default_factory=list,
        description="Features contributing most positively")
    top_negative_features: List[str] = Field(default_factory=list,
        description="Features contributing most negatively")
    
    # Model information
    model_used: str = Field(..., description="Identifier of the predictive model used")
    model_version: str = Field(..., description="Version of the model")
    prediction_date: datetime = Field(default_factory=datetime.now, description="When prediction was made")
    
    # Performance gap analysis
    prediction_gap: float = Field(..., description="Difference between predicted and actual score")
    gap_significance: float = Field(..., ge=0.0, le=1.0, description="Statistical significance of the gap")
    gap_direction: str = Field(..., description="Whether prediction is higher or lower than actual")
    
    @validator('confidence_score')
    def validate_confidence_consistency(cls, v, values):
        """Ensure confidence score matches confidence level."""
        conf_level = values.get('prediction_confidence')
        if conf_level:
            ranges = {
                PredictionConfidence.VERY_LOW: (0.0, 0.3),
                PredictionConfidence.LOW: (0.3, 0.5),
                PredictionConfidence.MEDIUM: (0.5, 0.7),
                PredictionConfidence.HIGH: (0.7, 0.85),
                PredictionConfidence.VERY_HIGH: (0.85, 1.0)
            }
            min_val, max_val = ranges[conf_level]
            if not (min_val <= v <= max_val):
                raise ValueError(f"Confidence score {v} doesn't match level {conf_level}")
        return v
    
    @validator('gap_direction')
    def validate_gap_direction(cls, v, values):
        """Validate gap direction based on actual gap."""
        gap = values.get('prediction_gap', 0)
        if gap > 0.05 and v not in ['over_prediction', 'higher']:
            raise ValueError("Positive gap should indicate over-prediction")
        elif gap < -0.05 and v not in ['under_prediction', 'lower']:
            raise ValueError("Negative gap should indicate under-prediction")
        elif abs(gap) <= 0.05 and v != 'minimal':
            v = 'minimal'
        return v


class IntelligentRecommendation(BaseModel):
    """Single intelligent recommendation based on predictive analysis."""
    
    recommendation_id: str = Field(..., description="Unique recommendation identifier")
    recommendation_type: RecommendationType = Field(..., description="Type of recommendation")
    
    # Recommendation content
    title: str = Field(..., description="Short title of the recommendation")
    description: str = Field(..., description="Detailed description of the recommendation")
    rationale: str = Field(..., description="Why this recommendation is suggested")
    
    # Priority and impact
    priority_score: float = Field(..., ge=0.0, le=1.0, description="Priority score (0-1)")
    expected_impact: float = Field(..., ge=0.0, le=1.0, description="Expected impact on final score")
    confidence: PredictionConfidence = Field(..., description="Confidence in recommendation")
    
    # Implementation guidance
    implementation_difficulty: float = Field(..., ge=0.0, le=1.0, 
        description="Implementation difficulty (0=easy, 1=very difficult)")
    estimated_effort_hours: Optional[int] = Field(None, ge=0, 
        description="Estimated implementation effort in hours")
    required_expertise: List[str] = Field(default_factory=list,
        description="Types of expertise required")
    
    # Supporting evidence
    supporting_features: List[str] = Field(default_factory=list,
        description="Features that support this recommendation")
    benchmark_comparison: Optional[str] = Field(None, 
        description="How this compares to benchmark municipalities")
    
    # Specific actions
    actionable_steps: List[str] = Field(default_factory=list,
        description="Specific steps to implement the recommendation")
    target_sections: List[str] = Field(default_factory=list,
        description="Document sections this recommendation targets")
    
    @validator('priority_score')
    def validate_priority_score(cls, v, values):
        """Validate priority score logic."""
        impact = values.get('expected_impact', 0)
        difficulty = values.get('implementation_difficulty', 1)
        # Priority should generally correlate with impact and inverse of difficulty
        calculated_priority = (impact * 0.7) + ((1 - difficulty) * 0.3)
        if abs(v - calculated_priority) > 0.3:
            # Allow some variance but flag major inconsistencies
            pass  # Could add warning log here
        return v


class IntelligentRecommendations(BaseModel):
    """Complete set of intelligent recommendations for a PDT."""
    
    pdt_id: str = Field(..., description="PDT identifier")
    generation_date: datetime = Field(default_factory=datetime.now, description="When recommendations were generated")
    
    # Recommendation lists
    recommendations: List[IntelligentRecommendation] = Field(default_factory=list,
        description="All generated recommendations")
    prioritized_recommendations: List[str] = Field(default_factory=list,
        description="Recommendation IDs in priority order")
    
    # Analysis summary
    overall_assessment: str = Field(..., description="Overall assessment of the PDT")
    key_strengths: List[str] = Field(default_factory=list, description="Identified key strengths")
    critical_gaps: List[str] = Field(default_factory=list, description="Critical gaps identified")
    
    # Performance context
    performance_percentile: Optional[float] = Field(None, ge=0.0, le=100.0,
        description="Percentile rank compared to similar municipalities")
    similar_municipalities: List[str] = Field(default_factory=list,
        description="Similar municipalities used for comparison")
    
    # Implementation roadmap
    quick_wins: List[str] = Field(default_factory=list,
        description="Quick wins (low effort, high impact)")
    medium_term_goals: List[str] = Field(default_factory=list,
        description="Medium-term improvements")
    long_term_aspirations: List[str] = Field(default_factory=list,
        description="Long-term strategic improvements")
    
    def get_recommendations_by_type(self, rec_type: RecommendationType) -> List[IntelligentRecommendation]:
        """Get recommendations filtered by type."""
        return [r for r in self.recommendations if r.recommendation_type == rec_type]
    
    def get_high_priority_recommendations(self, threshold: float = 0.7) -> List[IntelligentRecommendation]:
        """Get high-priority recommendations above threshold."""
        return [r for r in self.recommendations if r.priority_score >= threshold]
    
    def get_quick_wins(self, max_difficulty: float = 0.3, min_impact: float = 0.5) -> List[IntelligentRecommendation]:
        """Get quick win recommendations (easy to implement, high impact)."""
        return [
            r for r in self.recommendations 
            if r.implementation_difficulty <= max_difficulty and r.expected_impact >= min_impact
        ]


class AdaptiveScoring(BaseModel):
    """Adaptive scoring that combines traditional and predictive methods."""
    
    # Input components
    document_features: DocumentFeatures = Field(..., description="Extracted document features")
    municipal_context: MunicipalContext = Field(..., description="Municipal context data")
    traditional_scoring: Scoring = Field(..., description="Traditional scoring results")
    
    # Predictive components
    predictive_models_used: List[str] = Field(default_factory=list, description="Models used for prediction")
    predictive_scoring: PredictiveScoring = Field(..., description="Predictive scoring results")
    
    # Adaptive refinement
    refinement_factor: float = Field(..., ge=0.0, le=2.0, description="Refinement factor applied to base score")
    refined_score: float = Field(..., ge=0.0, le=1.0, description="Final refined score")
    confidence_interval: Tuple[float, float] = Field(..., description="Confidence interval for refined score")
    
    # Learning and improvement
    learning_feedback: Optional[Dict[str, Any]] = Field(None, description="Feedback for model learning")
    calibration_metrics: Dict[str, float] = Field(default_factory=dict, description="Model calibration metrics")
    
    # Recommendations
    intelligent_recommendations: IntelligentRecommendations = Field(..., description="Generated recommendations")
    
    # Metadata
    evaluation_date: datetime = Field(default_factory=datetime.now, description="Evaluation date")
    evaluator_version: str = Field(..., description="Version of the evaluation system")
    processing_time_seconds: float = Field(..., ge=0.0, description="Processing time in seconds")
    
    @validator('confidence_interval')
    def validate_confidence_interval(cls, v, values):
        """Validate confidence interval bounds."""
        lower, upper = v
        if lower > upper:
            raise ValueError("Lower bound must be less than upper bound")
        if lower < 0.0 or upper > 1.0:
            raise ValueError("Confidence interval must be within [0, 1]")
        
        refined_score = values.get('refined_score')
        if refined_score and not (lower <= refined_score <= upper):
            raise ValueError("Refined score must be within confidence interval")
        
        return v
    
    @validator('refinement_factor')
    def calculate_refinement_factor(cls, v, values):
        """Calculate and validate refinement factor."""
        traditional = values.get('traditional_scoring')
        predictive = values.get('predictive_scoring')
        
        if traditional and predictive:
            base_score = traditional.final_score
            pred_score = predictive.predicted_score
            
            if base_score > 0:
                calculated_factor = pred_score / base_score
                # Allow some tolerance in the calculation
                if abs(v - calculated_factor) > 0.1:
                    pass  # Could add warning here
        
        return v
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get comprehensive performance summary."""
        return {
            'traditional_score': self.traditional_scoring.final_score,
            'predicted_score': self.predictive_scoring.predicted_score,
            'refined_score': self.refined_score,
            'refinement_factor': self.refinement_factor,
            'confidence_level': self.predictive_scoring.prediction_confidence,
            'gap_analysis': {
                'prediction_gap': self.predictive_scoring.prediction_gap,
                'gap_significance': self.predictive_scoring.gap_significance
            },
            'top_recommendations': len(self.intelligent_recommendations.get_high_priority_recommendations()),
            'quick_wins': len(self.intelligent_recommendations.get_quick_wins()),
            'performance_percentile': self.intelligent_recommendations.performance_percentile
        }
    
    def generate_executive_summary(self) -> str:
        """Generate executive summary of the adaptive scoring."""
        summary_parts = [
            f"PDT Evaluation Summary - Refined Score: {self.refined_score:.3f}",
            f"Traditional Score: {self.traditional_scoring.final_score:.3f}",
            f"Predicted Score: {self.predictive_scoring.predicted_score:.3f}",
            f"Confidence: {self.predictive_scoring.prediction_confidence.value}",
            "",
            f"Key Strengths: {', '.join(self.intelligent_recommendations.key_strengths[:3])}",
            f"Critical Gaps: {', '.join(self.intelligent_recommendations.critical_gaps[:3])}",
            f"Priority Recommendations: {len(self.intelligent_recommendations.get_high_priority_recommendations())}",
            f"Quick Wins Available: {len(self.intelligent_recommendations.get_quick_wins())}"
        ]
        
        return "\n".join(summary_parts)