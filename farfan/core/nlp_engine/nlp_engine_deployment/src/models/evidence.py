"""
Evidence data model with classification system for dimensions, questions, Decalogue points, and DNP standards.
"""

from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import json


class EvidenceDimension(Enum):
    """Classification dimensions for evidence categorization."""
    FINANCIAL = "financial"
    OPERATIONAL = "operational" 
    STRATEGIC = "strategic"
    COMPLIANCE = "compliance"
    RISK_MANAGEMENT = "risk_management"
    STAKEHOLDER_ENGAGEMENT = "stakeholder_engagement"
    SUSTAINABILITY = "sustainability"
    INNOVATION = "innovation"


class DecaloguePoint(Enum):
    """Ten fundamental principles for evidence classification."""
    TRANSPARENCY = "transparency"
    ACCOUNTABILITY = "accountability"
    INTEGRITY = "integrity"
    FAIRNESS = "fairness"
    RESPONSIBILITY = "responsibility"
    SUSTAINABILITY = "sustainability"
    INNOVATION = "innovation"
    COLLABORATION = "collaboration"
    EXCELLENCE = "excellence"
    ETHICAL_CONDUCT = "ethical_conduct"


class DNPStandard(Enum):
    """DNP value chain standards for evidence mapping."""
    GOVERNANCE = "governance"
    STRATEGY = "strategy"
    RISK_MANAGEMENT = "risk_management"
    METRICS_TARGETS = "metrics_targets"
    VALUE_CREATION = "value_creation"
    STAKEHOLDER_CAPITALISM = "stakeholder_capitalism"
    REPORTING_DISCLOSURE = "reporting_disclosure"
    ASSURANCE = "assurance"


@dataclass
class EvidenceQuestion:
    """Structured question associated with evidence."""
    id: str
    category: str
    text: str
    dimension: EvidenceDimension
    priority: int = 1
    tags: List[str] = field(default_factory=list)


@dataclass
class ClassificationMetadata:
    """Classification metadata for evidence objects."""
    dimensions: Set[EvidenceDimension] = field(default_factory=set)
    questions: List[str] = field(default_factory=list)  # Question IDs
    decalogue_points: Set[DecaloguePoint] = field(default_factory=set)
    dnp_standards: Set[DNPStandard] = field(default_factory=set)
    confidence_score: float = 1.0
    classification_date: datetime = field(default_factory=datetime.now)
    classifier_version: str = "1.0.0"


@dataclass
class Evidence:
    """Unified evidence data structure with classification system."""
    id: str
    title: str
    content: str
    source: str
    evidence_type: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    classification: ClassificationMetadata = field(default_factory=ClassificationMetadata)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert evidence to dictionary format."""
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'source': self.source,
            'evidence_type': self.evidence_type,
            'metadata': self.metadata,
            'classification': {
                'dimensions': [d.value for d in self.classification.dimensions],
                'questions': self.classification.questions,
                'decalogue_points': [dp.value for dp in self.classification.decalogue_points],
                'dnp_standards': [dns.value for dns in self.classification.dnp_standards],
                'confidence_score': self.classification.confidence_score,
                'classification_date': self.classification.classification_date.isoformat(),
                'classifier_version': self.classification.classifier_version
            },
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Evidence':
        """Create evidence from dictionary format."""
        classification_data = data.get('classification', {})
        classification = ClassificationMetadata(
            dimensions={EvidenceDimension(d) for d in classification_data.get('dimensions', [])},
            questions=classification_data.get('questions', []),
            decalogue_points={DecaloguePoint(dp) for dp in classification_data.get('decalogue_points', [])},
            dnp_standards={DNPStandard(dns) for dns in classification_data.get('dnp_standards', [])},
            confidence_score=classification_data.get('confidence_score', 1.0),
            classification_date=datetime.fromisoformat(classification_data.get('classification_date', datetime.now().isoformat())),
            classifier_version=classification_data.get('classifier_version', '1.0.0')
        )
        
        return cls(
            id=data['id'],
            title=data['title'],
            content=data['content'],
            source=data['source'],
            evidence_type=data['evidence_type'],
            metadata=data.get('metadata', {}),
            classification=classification,
            created_at=datetime.fromisoformat(data.get('created_at', datetime.now().isoformat())),
            updated_at=datetime.fromisoformat(data.get('updated_at', datetime.now().isoformat()))
        )
    
    def update_classification(self, classification: ClassificationMetadata) -> None:
        """Update evidence classification."""
        self.classification = classification
        self.updated_at = datetime.now()