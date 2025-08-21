"""Evidence generation data models."""
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from enum import Enum


class EvidenceType(Enum):
    """Types of evidence that can be generated."""
    DIRECT_QUOTE = "direct_quote"
    PARAPHRASE = "paraphrase"
    INFERENCE = "inference"
    SUMMARY = "summary"


@dataclass
class Evidence:
    """Represents a piece of evidence extracted from documents."""
    id: str
    content: str
    source_document_id: str
    source_chunk_id: str
    evidence_type: EvidenceType
    confidence_score: float
    relevance_score: float
    start_position: int
    end_position: int
    context: str
    metadata: Dict[str, Any]


@dataclass
class EvidenceCluster:
    """Groups related evidence pieces together."""
    id: str
    evidence_list: List[Evidence]
    cluster_score: float
    topic: str
    summary: str
    metadata: Dict[str, Any]


@dataclass
class EvidenceResponse:
    """Complete response containing evidence for a query."""
    query: str
    evidence_clusters: List[EvidenceCluster]
    total_evidence_count: int
    execution_time: float
    confidence_threshold: float
    metadata: Dict[str, Any]