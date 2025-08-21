"""
Scoring engine with integrated traceability.
Computes scores for retrieved content with complete audit trail.
"""

import time
import numpy as np
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from .traceability import TraceabilityManager, NodeType, ProcessingMetadata
from .document_processor import DocumentChunk
from .retrieval_engine import RetrievalResult


class ScoringMethod(Enum):
    """Available scoring methods."""
    COSINE_SIMILARITY = "cosine_similarity"
    TF_IDF = "tf_idf"
    BM25 = "bm25"
    HYBRID = "hybrid"
    RELEVANCE_SCORE = "relevance_score"


@dataclass
class ChunkScore:
    """Score for a document chunk."""
    chunk_id: str
    score: float
    score_components: Dict[str, float]
    scoring_method: ScoringMethod
    metadata: Dict[str, Any]


@dataclass
class ScoringResult:
    """Result of scoring operation."""
    query_id: str
    chunk_scores: List[ChunkScore]
    aggregated_score: Optional[float]
    scoring_metadata: Dict[str, Any]


class ScoringEngine:
    """Compute scores for retrieved content with traceability integration."""
    
    def __init__(
        self, 
        traceability_manager: TraceabilityManager,
        default_method: ScoringMethod = ScoringMethod.HYBRID,
        score_weights: Optional[Dict[str, float]] = None
    ):
        self.traceability_manager = traceability_manager
        self.default_method = default_method
        self.score_weights = score_weights or {
            "similarity": 0.6,
            "tf_idf": 0.2,
            "length_penalty": 0.1,
            "position_bonus": 0.1
        }
    
    def score_chunks(
        self, 
        retrieval_result: RetrievalResult, 
        chain_id: str,
        query_text: Optional[str] = None,
        scoring_method: Optional[ScoringMethod] = None
    ) -> ScoringResult:
        """
        Score retrieved chunks with traceability.
        
        Args:
            retrieval_result: Result from retrieval operation
            chain_id: Traceability chain ID
            query_text: Original query text for additional scoring
            scoring_method: Specific scoring method to use
            
        Returns:
            ScoringResult with chunk scores
        """
        start_time = time.time()
        method = scoring_method or self.default_method
        
        # Find retrieval operation node as parent
        chain = self.traceability_manager.get_chain(chain_id)
        retrieval_nodes = [
            node for node in chain.nodes.values() 
            if (node.node_type == NodeType.RETRIEVAL_OPERATION and 
                node.content.get("query_id") == retrieval_result.query_id)
        ]
        
        if not retrieval_nodes:
            raise ValueError(f"Retrieval node not found for query_id: {retrieval_result.query_id}")
        
        retrieval_node_id = retrieval_nodes[0].node_id
        
        # Score each chunk
        chunk_scores = []
        for i, chunk in enumerate(retrieval_result.retrieved_chunks):
            base_similarity = retrieval_result.similarity_scores[i]
            
            score_components = self._compute_score_components(
                chunk, 
                base_similarity, 
                query_text,
                i,  # position
                len(retrieval_result.retrieved_chunks)  # total count
            )
            
            final_score = self._combine_scores(score_components, method)
            
            chunk_score = ChunkScore(
                chunk_id=chunk.chunk_id,
                score=final_score,
                score_components=score_components,
                scoring_method=method,
                metadata={
                    "chunk_length": len(chunk.content),
                    "chunk_index": chunk.chunk_index,
                    "retrieval_rank": i,
                    "base_similarity": base_similarity
                }
            )
            
            chunk_scores.append(chunk_score)
        
        # Compute aggregated score
        aggregated_score = self._compute_aggregated_score(chunk_scores) if chunk_scores else 0.0
        
        execution_time = (time.time() - start_time) * 1000
        
        scoring_result = ScoringResult(
            query_id=retrieval_result.query_id,
            chunk_scores=chunk_scores,
            aggregated_score=aggregated_score,
            scoring_metadata={
                "execution_time_ms": execution_time,
                "scoring_method": method.value,
                "chunks_scored": len(chunk_scores),
                "score_weights": self.score_weights
            }
        )
        
        # Create traceability node for scoring
        processing_metadata = ProcessingMetadata(
            step_name="scoring_computation",
            parameters={
                "scoring_method": method.value,
                "score_weights": self.score_weights,
                "chunks_scored": len(chunk_scores),
                "query_text_provided": query_text is not None
            },
            execution_time_ms=execution_time,
            algorithm_config={
                "scoring_method": method.value,
                "weights": self.score_weights
            }
        )
        
        scoring_node_content = {
            "query_id": retrieval_result.query_id,
            "chunk_scores": [
                {
                    "chunk_id": cs.chunk_id,
                    "final_score": cs.score,
                    "score_components": cs.score_components,
                    "metadata": cs.metadata
                }
                for cs in chunk_scores
            ],
            "aggregated_score": aggregated_score,
            "scoring_stats": {
                "mean_score": np.mean([cs.score for cs in chunk_scores]) if chunk_scores else 0,
                "std_score": np.std([cs.score for cs in chunk_scores]) if chunk_scores else 0,
                "max_score": max([cs.score for cs in chunk_scores]) if chunk_scores else 0,
                "min_score": min([cs.score for cs in chunk_scores]) if chunk_scores else 0
            }
        }
        
        scoring_node_id = self.traceability_manager.create_node(
            chain_id=chain_id,
            node_type=NodeType.SCORING_COMPUTATION,
            content=scoring_node_content,
            parent_ids=[retrieval_node_id],
            metadata=processing_metadata
        )
        
        return scoring_result
    
    def _compute_score_components(
        self, 
        chunk: DocumentChunk, 
        base_similarity: float,
        query_text: Optional[str],
        position: int,
        total_chunks: int
    ) -> Dict[str, float]:
        """Compute individual score components."""
        components = {
            "similarity": base_similarity,
            "tf_idf": self._compute_tf_idf_score(chunk, query_text) if query_text else 0.0,
            "length_penalty": self._compute_length_penalty(chunk),
            "position_bonus": self._compute_position_bonus(position, total_chunks)
        }
        
        return components
    
    def _combine_scores(
        self, 
        score_components: Dict[str, float], 
        method: ScoringMethod
    ) -> float:
        """Combine score components into final score."""
        if method == ScoringMethod.COSINE_SIMILARITY:
            return score_components["similarity"]
        
        elif method == ScoringMethod.TF_IDF:
            return score_components["tf_idf"]
        
        elif method == ScoringMethod.HYBRID:
            # Weighted combination
            final_score = 0.0
            for component, score in score_components.items():
                weight = self.score_weights.get(component, 0.0)
                final_score += weight * score
            
            return final_score
        
        elif method == ScoringMethod.RELEVANCE_SCORE:
            # Custom relevance formula
            similarity = score_components["similarity"]
            tf_idf = score_components["tf_idf"]
            length_penalty = score_components["length_penalty"]
            position_bonus = score_components["position_bonus"]
            
            return (similarity * 0.5 + tf_idf * 0.3) * (1 + length_penalty) * (1 + position_bonus)
        
        else:
            # Default to similarity
            return score_components["similarity"]
    
    def _compute_tf_idf_score(self, chunk: DocumentChunk, query_text: str) -> float:
        """Compute TF-IDF-like score (simplified)."""
        if not query_text:
            return 0.0
        
        query_terms = set(query_text.lower().split())
        chunk_terms = chunk.content.lower().split()
        
        # Term frequency
        tf_scores = []
        for term in query_terms:
            tf = chunk_terms.count(term) / len(chunk_terms) if chunk_terms else 0
            tf_scores.append(tf)
        
        return sum(tf_scores) / len(query_terms) if query_terms else 0.0
    
    def _compute_length_penalty(self, chunk: DocumentChunk) -> float:
        """Compute length-based penalty/bonus."""
        # Prefer chunks that are not too short or too long
        ideal_length = 500  # characters
        actual_length = len(chunk.content)
        
        if actual_length < ideal_length * 0.3:
            return -0.1  # Too short
        elif actual_length > ideal_length * 2:
            return -0.1  # Too long
        else:
            return 0.0  # Good length
    
    def _compute_position_bonus(self, position: int, total_chunks: int) -> float:
        """Compute position-based bonus."""
        # Earlier results get slight bonus
        if total_chunks <= 1:
            return 0.0
        
        normalized_position = position / (total_chunks - 1)
        return 0.1 * (1 - normalized_position)
    
    def _compute_aggregated_score(self, chunk_scores: List[ChunkScore]) -> float:
        """Compute aggregated score across all chunks."""
        if not chunk_scores:
            return 0.0
        
        # Weighted average with position bias
        total_weight = 0.0
        weighted_sum = 0.0
        
        for i, chunk_score in enumerate(chunk_scores):
            # Higher weight for earlier results
            weight = 1.0 / (1 + 0.1 * i)
            weighted_sum += chunk_score.score * weight
            total_weight += weight
        
        return weighted_sum / total_weight if total_weight > 0 else 0.0
    
    def batch_score(
        self, 
        retrieval_results: List[RetrievalResult], 
        chain_id: str,
        query_texts: Optional[List[str]] = None,
        scoring_method: Optional[ScoringMethod] = None
    ) -> List[ScoringResult]:
        """
        Score multiple retrieval results with batch traceability.
        
        Args:
            retrieval_results: List of retrieval results to score
            chain_id: Traceability chain ID
            query_texts: Optional list of query texts
            scoring_method: Scoring method to use
            
        Returns:
            List of ScoringResult objects
        """
        results = []
        
        for i, retrieval_result in enumerate(retrieval_results):
            query_text = query_texts[i] if query_texts and i < len(query_texts) else None
            result = self.score_chunks(retrieval_result, chain_id, query_text, scoring_method)
            results.append(result)
        
        return results