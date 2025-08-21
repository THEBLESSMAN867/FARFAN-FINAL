"""
Aggregation engine with integrated traceability.
Aggregates scores and produces final results with complete audit trail.
"""

import time
import statistics
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass
from enum import Enum

from .traceability import TraceabilityManager, NodeType, ProcessingMetadata
from .scoring_engine import ScoringResult, ChunkScore


class AggregationMethod(Enum):
    """Available aggregation methods."""
    WEIGHTED_AVERAGE = "weighted_average"
    MAX_SCORE = "max_score"
    TOP_K_AVERAGE = "top_k_average"
    EVIDENCE_WEIGHTED = "evidence_weighted"
    CONFIDENCE_WEIGHTED = "confidence_weighted"


@dataclass
class AggregationResult:
    """Result of aggregation operation."""
    final_score: float
    confidence: float
    contributing_chunks: List[str]  # chunk_ids
    score_breakdown: Dict[str, float]
    aggregation_metadata: Dict[str, Any]
    evidence_summary: Dict[str, Any]


class AggregationEngine:
    """Aggregate scores and produce final results with traceability integration."""
    
    def __init__(
        self, 
        traceability_manager: TraceabilityManager,
        default_method: AggregationMethod = AggregationMethod.EVIDENCE_WEIGHTED,
        top_k_for_average: int = 3
    ):
        self.traceability_manager = traceability_manager
        self.default_method = default_method
        self.top_k_for_average = top_k_for_average
    
    def aggregate_scores(
        self, 
        scoring_results: List[ScoringResult], 
        chain_id: str,
        aggregation_method: Optional[AggregationMethod] = None,
        weights: Optional[Dict[str, float]] = None
    ) -> AggregationResult:
        """
        Aggregate scoring results into final result with traceability.
        
        Args:
            scoring_results: List of scoring results to aggregate
            chain_id: Traceability chain ID
            aggregation_method: Method to use for aggregation
            weights: Optional weights for different components
            
        Returns:
            AggregationResult with final aggregated score
        """
        start_time = time.time()
        method = aggregation_method or self.default_method
        
        # Find scoring nodes as parents
        chain = self.traceability_manager.get_chain(chain_id)
        scoring_nodes = [
            node for node in chain.nodes.values() 
            if node.node_type == NodeType.SCORING_COMPUTATION
        ]
        
        parent_node_ids = [node.node_id for node in scoring_nodes]
        
        # Collect all chunk scores
        all_chunk_scores = []
        for result in scoring_results:
            all_chunk_scores.extend(result.chunk_scores)
        
        if not all_chunk_scores:
            # Handle empty case
            return self._create_empty_result(method, chain_id, parent_node_ids)
        
        # Perform aggregation
        aggregation_result = self._perform_aggregation(
            all_chunk_scores, 
            method, 
            weights
        )
        
        execution_time = (time.time() - start_time) * 1000
        
        # Update metadata
        aggregation_result.aggregation_metadata.update({
            "execution_time_ms": execution_time,
            "aggregation_method": method.value,
            "total_chunks_considered": len(all_chunk_scores),
            "scoring_results_count": len(scoring_results)
        })
        
        # Create traceability node for aggregation
        processing_metadata = ProcessingMetadata(
            step_name="aggregation_step",
            parameters={
                "aggregation_method": method.value,
                "total_chunks": len(all_chunk_scores),
                "scoring_results_count": len(scoring_results),
                "weights": weights
            },
            execution_time_ms=execution_time,
            algorithm_config={
                "method": method.value,
                "top_k_for_average": self.top_k_for_average
            }
        )
        
        aggregation_node_content = {
            "final_score": aggregation_result.final_score,
            "confidence": aggregation_result.confidence,
            "contributing_chunks": aggregation_result.contributing_chunks,
            "score_breakdown": aggregation_result.score_breakdown,
            "evidence_summary": aggregation_result.evidence_summary,
            "aggregation_stats": {
                "method_used": method.value,
                "chunks_contributing": len(aggregation_result.contributing_chunks),
                "score_distribution": self._compute_score_distribution(all_chunk_scores)
            }
        }
        
        aggregation_node_id = self.traceability_manager.create_node(
            chain_id=chain_id,
            node_type=NodeType.AGGREGATION_STEP,
            content=aggregation_node_content,
            parent_ids=parent_node_ids,
            metadata=processing_metadata
        )
        
        return aggregation_result
    
    def create_final_result(
        self, 
        aggregation_result: AggregationResult, 
        chain_id: str,
        result_metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create final result node with complete traceability.
        
        Args:
            aggregation_result: Result of aggregation operation
            chain_id: Traceability chain ID
            result_metadata: Optional additional metadata
            
        Returns:
            Node ID of the final result
        """
        start_time = time.time()
        
        # Find aggregation node as parent
        chain = self.traceability_manager.get_chain(chain_id)
        aggregation_nodes = [
            node for node in chain.nodes.values() 
            if node.node_type == NodeType.AGGREGATION_STEP
        ]
        
        parent_node_ids = [node.node_id for node in aggregation_nodes]
        
        execution_time = (time.time() - start_time) * 1000
        
        # Create final result
        processing_metadata = ProcessingMetadata(
            step_name="final_result_creation",
            parameters={
                "result_metadata": result_metadata or {}
            },
            execution_time_ms=execution_time
        )
        
        final_result_content = {
            "final_score": aggregation_result.final_score,
            "confidence": aggregation_result.confidence,
            "evidence_summary": aggregation_result.evidence_summary,
            "score_breakdown": aggregation_result.score_breakdown,
            "contributing_chunks": aggregation_result.contributing_chunks,
            "result_metadata": result_metadata or {},
            "processing_summary": {
                "total_chunks_processed": len(aggregation_result.contributing_chunks),
                "aggregation_method": aggregation_result.aggregation_metadata.get("aggregation_method"),
                "confidence_level": self._categorize_confidence(aggregation_result.confidence)
            }
        }
        
        final_result_node_id = self.traceability_manager.create_node(
            chain_id=chain_id,
            node_type=NodeType.FINAL_RESULT,
            content=final_result_content,
            parent_ids=parent_node_ids,
            metadata=processing_metadata
        )
        
        return final_result_node_id
    
    def _perform_aggregation(
        self, 
        chunk_scores: List[ChunkScore], 
        method: AggregationMethod,
        weights: Optional[Dict[str, float]]
    ) -> AggregationResult:
        """Perform the actual aggregation computation."""
        
        if method == AggregationMethod.WEIGHTED_AVERAGE:
            return self._weighted_average_aggregation(chunk_scores, weights)
        
        elif method == AggregationMethod.MAX_SCORE:
            return self._max_score_aggregation(chunk_scores)
        
        elif method == AggregationMethod.TOP_K_AVERAGE:
            return self._top_k_average_aggregation(chunk_scores)
        
        elif method == AggregationMethod.EVIDENCE_WEIGHTED:
            return self._evidence_weighted_aggregation(chunk_scores)
        
        elif method == AggregationMethod.CONFIDENCE_WEIGHTED:
            return self._confidence_weighted_aggregation(chunk_scores)
        
        else:
            # Default to weighted average
            return self._weighted_average_aggregation(chunk_scores, weights)
    
    def _weighted_average_aggregation(
        self, 
        chunk_scores: List[ChunkScore],
        weights: Optional[Dict[str, float]]
    ) -> AggregationResult:
        """Perform weighted average aggregation."""
        if not chunk_scores:
            return self._create_zero_result()
        
        # Use provided weights or default equal weights
        if weights:
            total_weight = sum(weights.values())
            weighted_sum = 0.0
            
            for i, chunk_score in enumerate(chunk_scores):
                weight = weights.get(chunk_score.chunk_id, 1.0)
                weighted_sum += chunk_score.score * weight
            
            final_score = weighted_sum / total_weight
        else:
            # Equal weights
            final_score = statistics.mean([cs.score for cs in chunk_scores])
        
        confidence = self._calculate_confidence(chunk_scores)
        
        return AggregationResult(
            final_score=final_score,
            confidence=confidence,
            contributing_chunks=[cs.chunk_id for cs in chunk_scores],
            score_breakdown={"weighted_average": final_score},
            aggregation_metadata={
                "method": "weighted_average",
                "weights_used": weights or "equal"
            },
            evidence_summary=self._create_evidence_summary(chunk_scores)
        )
    
    def _max_score_aggregation(self, chunk_scores: List[ChunkScore]) -> AggregationResult:
        """Take maximum score as final result."""
        if not chunk_scores:
            return self._create_zero_result()
        
        max_chunk = max(chunk_scores, key=lambda cs: cs.score)
        final_score = max_chunk.score
        confidence = min(0.8, final_score)  # Max score gets high confidence but not perfect
        
        return AggregationResult(
            final_score=final_score,
            confidence=confidence,
            contributing_chunks=[max_chunk.chunk_id],
            score_breakdown={"max_score": final_score},
            aggregation_metadata={"method": "max_score"},
            evidence_summary=self._create_evidence_summary([max_chunk])
        )
    
    def _top_k_average_aggregation(self, chunk_scores: List[ChunkScore]) -> AggregationResult:
        """Average of top K scores."""
        if not chunk_scores:
            return self._create_zero_result()
        
        # Sort by score descending and take top K
        sorted_chunks = sorted(chunk_scores, key=lambda cs: cs.score, reverse=True)
        top_chunks = sorted_chunks[:self.top_k_for_average]
        
        final_score = statistics.mean([cs.score for cs in top_chunks])
        confidence = self._calculate_confidence(top_chunks)
        
        return AggregationResult(
            final_score=final_score,
            confidence=confidence,
            contributing_chunks=[cs.chunk_id for cs in top_chunks],
            score_breakdown={"top_k_average": final_score},
            aggregation_metadata={
                "method": "top_k_average",
                "k_used": len(top_chunks)
            },
            evidence_summary=self._create_evidence_summary(top_chunks)
        )
    
    def _evidence_weighted_aggregation(self, chunk_scores: List[ChunkScore]) -> AggregationResult:
        """Weight by evidence strength and diversity."""
        if not chunk_scores:
            return self._create_zero_result()
        
        # Weight by score and inverse position
        weighted_sum = 0.0
        total_weight = 0.0
        
        for i, chunk_score in enumerate(chunk_scores):
            # Higher scores get more weight, earlier positions get slight bonus
            score_weight = chunk_score.score
            position_weight = 1.0 / (1 + 0.1 * i)  # Diminishing returns for position
            
            combined_weight = score_weight * position_weight
            weighted_sum += chunk_score.score * combined_weight
            total_weight += combined_weight
        
        final_score = weighted_sum / total_weight if total_weight > 0 else 0.0
        confidence = self._calculate_confidence(chunk_scores)
        
        return AggregationResult(
            final_score=final_score,
            confidence=confidence,
            contributing_chunks=[cs.chunk_id for cs in chunk_scores],
            score_breakdown={"evidence_weighted": final_score},
            aggregation_metadata={"method": "evidence_weighted"},
            evidence_summary=self._create_evidence_summary(chunk_scores)
        )
    
    def _confidence_weighted_aggregation(self, chunk_scores: List[ChunkScore]) -> AggregationResult:
        """Weight by confidence in individual scores."""
        if not chunk_scores:
            return self._create_zero_result()
        
        # Use score variance as confidence proxy
        scores = [cs.score for cs in chunk_scores]
        if len(scores) > 1:
            score_variance = statistics.variance(scores)
            base_confidence = 1.0 / (1 + score_variance)  # Lower variance = higher confidence
        else:
            base_confidence = 0.5
        
        # Weight by individual score confidence
        weighted_sum = 0.0
        total_weight = 0.0
        
        for chunk_score in chunk_scores:
            # Higher scores assumed to be more confident
            score_confidence = chunk_score.score
            weight = score_confidence * base_confidence
            
            weighted_sum += chunk_score.score * weight
            total_weight += weight
        
        final_score = weighted_sum / total_weight if total_weight > 0 else 0.0
        confidence = base_confidence
        
        return AggregationResult(
            final_score=final_score,
            confidence=confidence,
            contributing_chunks=[cs.chunk_id for cs in chunk_scores],
            score_breakdown={"confidence_weighted": final_score},
            aggregation_metadata={
                "method": "confidence_weighted",
                "base_confidence": base_confidence
            },
            evidence_summary=self._create_evidence_summary(chunk_scores)
        )
    
    def _calculate_confidence(self, chunk_scores: List[ChunkScore]) -> float:
        """Calculate confidence based on score distribution."""
        if not chunk_scores:
            return 0.0
        
        scores = [cs.score for cs in chunk_scores]
        
        if len(scores) == 1:
            return min(0.7, scores[0])  # Single score gets moderate confidence
        
        mean_score = statistics.mean(scores)
        score_variance = statistics.variance(scores)
        
        # High mean with low variance = high confidence
        confidence = mean_score * (1.0 / (1 + score_variance))
        
        return min(0.95, max(0.1, confidence))  # Bound between 0.1 and 0.95
    
    def _create_evidence_summary(self, chunk_scores: List[ChunkScore]) -> Dict[str, Any]:
        """Create summary of evidence used in aggregation."""
        if not chunk_scores:
            return {"total_chunks": 0}
        
        scores = [cs.score for cs in chunk_scores]
        
        return {
            "total_chunks": len(chunk_scores),
            "score_stats": {
                "mean": statistics.mean(scores),
                "median": statistics.median(scores),
                "max": max(scores),
                "min": min(scores),
                "std": statistics.stdev(scores) if len(scores) > 1 else 0.0
            },
            "contributing_methods": list(set(cs.scoring_method.value for cs in chunk_scores)),
            "chunk_length_stats": {
                "total_chars": sum(cs.metadata.get("chunk_length", 0) for cs in chunk_scores),
                "avg_chars": sum(cs.metadata.get("chunk_length", 0) for cs in chunk_scores) / len(chunk_scores)
            }
        }
    
    def _compute_score_distribution(self, chunk_scores: List[ChunkScore]) -> Dict[str, Any]:
        """Compute score distribution statistics."""
        if not chunk_scores:
            return {}
        
        scores = [cs.score for cs in chunk_scores]
        
        return {
            "count": len(scores),
            "mean": statistics.mean(scores),
            "median": statistics.median(scores),
            "std": statistics.stdev(scores) if len(scores) > 1 else 0.0,
            "range": max(scores) - min(scores) if scores else 0.0,
            "quartiles": {
                "q1": statistics.quantiles(scores, n=4)[0] if len(scores) >= 4 else min(scores),
                "q3": statistics.quantiles(scores, n=4)[2] if len(scores) >= 4 else max(scores)
            } if len(scores) > 1 else {}
        }
    
    def _categorize_confidence(self, confidence: float) -> str:
        """Categorize confidence level."""
        if confidence >= 0.8:
            return "high"
        elif confidence >= 0.5:
            return "medium"
        else:
            return "low"
    
    def _create_zero_result(self) -> AggregationResult:
        """Create result for empty input."""
        return AggregationResult(
            final_score=0.0,
            confidence=0.0,
            contributing_chunks=[],
            score_breakdown={"empty": 0.0},
            aggregation_metadata={"method": "empty"},
            evidence_summary={"total_chunks": 0}
        )
    
    def _create_empty_result(
        self, 
        method: AggregationMethod, 
        chain_id: str, 
        parent_node_ids: List[str]
    ) -> AggregationResult:
        """Create empty aggregation result and traceability node."""
        result = self._create_zero_result()
        result.aggregation_metadata["method"] = method.value
        
        # Still create traceability node for empty case
        processing_metadata = ProcessingMetadata(
            step_name="aggregation_step",
            parameters={
                "aggregation_method": method.value,
                "total_chunks": 0
            },
            execution_time_ms=0.0
        )
        
        self.traceability_manager.create_node(
            chain_id=chain_id,
            node_type=NodeType.AGGREGATION_STEP,
            content={"empty_result": True},
            parent_ids=parent_node_ids,
            metadata=processing_metadata
        )
        
        return result