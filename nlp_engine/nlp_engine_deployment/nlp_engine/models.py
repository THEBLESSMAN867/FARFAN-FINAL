"""
Data models for response evaluation
"""
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class QualityDimension(Enum):
    """Quality dimensions for response evaluation"""
    COMPLETITUD = "completitud"
    COHERENCIA = "coherencia" 
    ROBUSTEZ = "robustez"
    ALINEACION_NORMATIVA = "alineacion_normativa"


class EvidenceType(Enum):
    """Types of evidence in responses"""
    REGULATORY = "regulatory"
    STATISTICAL = "statistical"
    PROCEDURAL = "procedural"
    CONTEXTUAL = "contextual"


@dataclass
class Evidence:
    """Represents a piece of evidence in a response"""
    content: str
    evidence_type: EvidenceType
    source: str
    confidence: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ResponseObject:
    """Object containing response data for evaluation"""
    text: str
    evidence: List[Evidence]
    metadata: Dict[str, Any]
    scoring_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QualityScore:
    """Score for a specific quality dimension"""
    dimension: QualityDimension
    numerical_score: float  # 0-100
    qualitative_assessment: str
    criteria_scores: Dict[str, float] = field(default_factory=dict)
    justification: str = ""


@dataclass
class EvaluationResult:
    """Complete evaluation result for a response"""
    response_id: str
    overall_score: float
    quality_scores: Dict[QualityDimension, QualityScore]
    meets_threshold: bool
    recommendations: List[str] = field(default_factory=list)
    processing_metadata: Dict[str, Any] = field(default_factory=dict)