"""
NLP Engine - Comprehensive NLP processing pipeline with PDF ingestion, evidence generation, and traceability system.
Provides complete audit trail from document ingestion through final scoring.
"""

from .traceability import TraceabilityManager, LineageNode, ProvenanceChain
from .document_processor import DocumentProcessor
from .embedding_generator import EmbeddingGenerator
from .retrieval_engine import RetrievalEngine
from .scoring_engine import ScoringEngine
from .aggregation_engine import AggregationEngine

__version__ = "1.0.0"
__all__ = [
    "TraceabilityManager",
    "LineageNode", 
    "ProvenanceChain",
    "DocumentProcessor",
    "EmbeddingGenerator",
    "RetrievalEngine",
    "ScoringEngine",
    "AggregationEngine"
]
