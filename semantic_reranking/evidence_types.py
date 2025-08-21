"""
Data structures for evidence chunks and re-ranking results.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field


@dataclass
class EvidenceChunk:
    """Represents a single evidence chunk from initial search results."""
    
    id: str
    content: str
    score: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    source: Optional[str] = None
    position: Optional[int] = None
    document_id: Optional[str] = None


@dataclass
class ContextualEvidence:
    """Evidence chunk with expanded context information."""
    
    original_chunk: EvidenceChunk
    preceding_context: List[str] = field(default_factory=list)
    following_context: List[str] = field(default_factory=list)
    context_window_size: int = 3
    
    @property
    def full_context(self) -> str:
        """Get the full text including context."""
        all_parts = (
            self.preceding_context + 
            [self.original_chunk.content] + 
            self.following_context
        )
        return " ".join(all_parts)


@dataclass
class RerankedResult:
    """Result after semantic re-ranking with enhanced scoring."""
    
    contextual_evidence: ContextualEvidence
    semantic_score: float
    original_score: float
    combined_score: float
    sentence_scores: Dict[str, float] = field(default_factory=dict)
    similarity_breakdown: Dict[str, float] = field(default_factory=dict)
    rank: Optional[int] = None
    
    @property
    def evidence_chunk(self) -> EvidenceChunk:
        """Get the original evidence chunk."""
        return self.contextual_evidence.original_chunk