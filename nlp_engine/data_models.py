"""Data models for the NLP engine."""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from datetime import datetime
import numpy as np


@dataclass
class Document:
    """Represents a document with metadata."""
    id: str
    content: str
    metadata: Dict[str, Any]
    created_at: datetime
    file_path: Optional[str] = None
    
    def __post_init__(self):
        if not self.content:
            raise ValueError("Document content cannot be empty")
        if not self.id:
            raise ValueError("Document ID cannot be empty")


@dataclass 
class Chunk:
    """Represents a chunk of text with position information."""
    id: str
    document_id: str
    content: str
    start_pos: int
    end_pos: int
    metadata: Dict[str, Any]
    
    def __post_init__(self):
        if self.start_pos < 0 or self.end_pos < 0:
            raise ValueError("Positions must be non-negative")
        if self.start_pos >= self.end_pos:
            raise ValueError("Start position must be less than end position")


@dataclass
class EmbeddingResult:
    """Represents embedding generation result."""
    chunk_id: str
    embedding: np.ndarray
    model_name: str
    dimensions: int
    
    def __post_init__(self):
        if self.embedding.size != self.dimensions:
            raise ValueError("Embedding dimensions mismatch")


@dataclass
class SearchResult:
    """Represents search result with relevance score."""
    chunk_id: str
    document_id: str
    content: str
    similarity_score: float
    metadata: Dict[str, Any]
    
    def __post_init__(self):
        if not 0 <= self.similarity_score <= 1:
            raise ValueError("Similarity score must be between 0 and 1")


@dataclass
class ScoreResult:
    """Represents multi-criteria scoring result."""
    document_id: str
    total_score: float
    criteria_scores: Dict[str, float]
    evidence: List[str]
    confidence: float
    
    def __post_init__(self):
        if not 0 <= self.total_score <= 1:
            raise ValueError("Total score must be between 0 and 1")
        if not 0 <= self.confidence <= 1:
            raise ValueError("Confidence must be between 0 and 1")