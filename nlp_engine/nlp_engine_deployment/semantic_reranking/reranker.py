"""
Main semantic re-ranking pipeline.
"""

import logging
from typing import List, Dict, Optional, Any, Callable
import numpy as np
from dataclasses import replace

from .evidence_types import EvidenceChunk, RerankedResult, ContextualEvidence
from .context_expander import ContextExpander
from .similarity_scorer import SimilarityScorer


class SemanticReranker:
    """
    Advanced semantic re-ranking system that processes initial search results
    and re-scores them using contextual semantic similarity.
    """
    
    def __init__(
        self,
        context_expander: Optional[ContextExpander] = None,
        similarity_scorer: Optional[SimilarityScorer] = None,
        semantic_weight: float = 0.7,
        context_weight: float = 0.3,
        sentence_weight: float = 0.4,
        cross_attention_weight: float = 0.2,
        enable_cross_attention: bool = False,
        score_combination_func: Optional[Callable] = None
    ):
        """
        Initialize the semantic re-ranker.
        
        Args:
            context_expander: Context expansion module
            similarity_scorer: Semantic similarity scorer
            semantic_weight: Weight for semantic scores vs original scores
            context_weight: Weight for context vs chunk-only similarity
            sentence_weight: Weight for sentence-level scores
            cross_attention_weight: Weight for cross-attention scores
            enable_cross_attention: Whether to use cross-attention scoring
            score_combination_func: Custom score combination function
        """
        self.context_expander = context_expander or ContextExpander()
        self.similarity_scorer = similarity_scorer or SimilarityScorer()
        
        self.semantic_weight = semantic_weight
        self.context_weight = context_weight
        self.sentence_weight = sentence_weight
        self.cross_attention_weight = cross_attention_weight
        self.enable_cross_attention = enable_cross_attention
        
        self.score_combination_func = (
            score_combination_func or self._default_score_combination
        )
        
        self.logger = logging.getLogger(__name__)
    
    def rerank(
        self,
        query: str,
        initial_results: List[EvidenceChunk],
        top_k: int = 10,
        use_context: bool = True,
        custom_weights: Optional[Dict[str, float]] = None
    ) -> List[RerankedResult]:
        """
        Main re-ranking pipeline.
        
        Args:
            query: The search query
            initial_results: Initial search results to re-rank
            top_k: Number of top results to return
            use_context: Whether to use context expansion
            custom_weights: Custom weight overrides
            
        Returns:
            List of re-ranked results with enhanced scoring
        """
        if not initial_results:
            return []
        
        self.logger.info(
            f"Starting re-ranking for {len(initial_results)} results, "
            f"returning top {top_k}"
        )
        
        # Apply custom weights if provided
        if custom_weights:
            self._apply_custom_weights(custom_weights)
        
        # Step 1: Context expansion
        contextual_evidences = []
        if use_context:
            self.logger.info("Expanding context for evidence chunks")
            contextual_evidences = self.context_expander.expand_batch_context(
                initial_results
            )
        else:
            # Create contextual evidences without expansion
            contextual_evidences = [
                ContextualEvidence(
                    original_chunk=chunk,
                    preceding_context=[],
                    following_context=[],
                    context_window_size=0
                )
                for chunk in initial_results
            ]
        
        # Step 2: Semantic similarity scoring
        self.logger.info("Computing semantic similarity scores")
        similarity_results = self.similarity_scorer.compute_similarity_scores(
            query, contextual_evidences, use_context=use_context
        )
        
        # Step 3: Cross-attention scoring (optional)
        cross_attention_scores = []
        if self.enable_cross_attention:
            self.logger.info("Computing cross-attention scores")
            cross_attention_scores = (
                self.similarity_scorer.compute_cross_attention_scores(
                    query, contextual_evidences
                )
            )
        
        # Step 4: Combine scores and create results
        reranked_results = []
        for i, (evidence, sim_scores) in enumerate(
            zip(contextual_evidences, similarity_results)
        ):
            cross_attention_score = (
                cross_attention_scores[i] if cross_attention_scores else 0.0
            )
            
            combined_score = self.score_combination_func(
                evidence.original_chunk.score,
                sim_scores,
                cross_attention_score
            )
            
            result = RerankedResult(
                contextual_evidence=evidence,
                semantic_score=sim_scores.get('weighted_similarity', 0.0),
                original_score=evidence.original_chunk.score,
                combined_score=combined_score,
                sentence_scores={
                    'max': sim_scores.get('max_sentence_similarity', 0.0),
                    'avg': sim_scores.get('avg_sentence_similarity', 0.0),
                    'count': sim_scores.get('sentence_count', 0)
                },
                similarity_breakdown=sim_scores
            )
            
            reranked_results.append(result)
        
        # Step 5: Sort and limit results
        reranked_results.sort(key=lambda x: x.combined_score, reverse=True)
        final_results = reranked_results[:top_k]
        
        # Add ranks
        for i, result in enumerate(final_results):
            result.rank = i + 1
        
        self.logger.info(f"Re-ranking completed, returning {len(final_results)} results")
        return final_results
    
    def _default_score_combination(
        self,
        original_score: float,
        similarity_scores: Dict[str, float],
        cross_attention_score: float = 0.0
    ) -> float:
        """Default score combination strategy."""
        # Get semantic similarity components
        chunk_sim = similarity_scores.get('chunk_similarity', 0.0)
        context_sim = similarity_scores.get('context_similarity', 0.0)
        max_sentence_sim = similarity_scores.get('max_sentence_similarity', 0.0)
        
        # Weighted semantic score
        semantic_score = (
            (1 - self.context_weight) * chunk_sim +
            self.context_weight * context_sim +
            self.sentence_weight * max_sentence_sim
        )
        
        # Add cross-attention if enabled
        if self.enable_cross_attention:
            semantic_score += self.cross_attention_weight * cross_attention_score
        
        # Combine with original score
        combined_score = (
            (1 - self.semantic_weight) * original_score +
            self.semantic_weight * semantic_score
        )
        
        return combined_score
    
    def _apply_custom_weights(self, custom_weights: Dict[str, float]):
        """Apply custom weight overrides."""
        for weight_name, value in custom_weights.items():
            if hasattr(self, weight_name):
                setattr(self, weight_name, value)
                self.logger.info(f"Updated {weight_name} to {value}")
    
    def batch_rerank(
        self,
        query_results_pairs: List[tuple],
        top_k: int = 10,
        use_context: bool = True
    ) -> List[List[RerankedResult]]:
        """
        Re-rank multiple queries in batch.
        
        Args:
            query_results_pairs: List of (query, results) tuples
            top_k: Number of top results per query
            use_context: Whether to use context expansion
            
        Returns:
            List of re-ranked results for each query
        """
        all_results = []
        
        for i, (query, results) in enumerate(query_results_pairs):
            self.logger.info(f"Processing query {i+1}/{len(query_results_pairs)}")
            reranked = self.rerank(
                query, results, top_k=top_k, use_context=use_context
            )
            all_results.append(reranked)
        
        return all_results
    
    def explain_ranking(self, result: RerankedResult) -> Dict[str, Any]:
        """
        Provide detailed explanation for a ranking result.
        
        Args:
            result: RerankedResult to explain
            
        Returns:
            Dictionary with ranking explanation
        """
        explanation = {
            'rank': result.rank,
            'final_score': result.combined_score,
            'original_score': result.original_score,
            'semantic_score': result.semantic_score,
            'score_breakdown': result.similarity_breakdown,
            'sentence_analysis': result.sentence_scores,
            'context_info': {
                'has_preceding_context': bool(
                    result.contextual_evidence.preceding_context
                ),
                'has_following_context': bool(
                    result.contextual_evidence.following_context
                ),
                'context_window_size': (
                    result.contextual_evidence.context_window_size
                ),
                'full_context_length': len(
                    result.contextual_evidence.full_context
                )
            },
            'weights_used': {
                'semantic_weight': self.semantic_weight,
                'context_weight': self.context_weight,
                'sentence_weight': self.sentence_weight,
                'cross_attention_weight': self.cross_attention_weight
            }
        }
        
        return explanation
    
    def update_configuration(self, **kwargs):
        """Update re-ranker configuration."""
        for param, value in kwargs.items():
            if hasattr(self, param):
                setattr(self, param, value)
                self.logger.info(f"Updated {param} to {value}")
            else:
                self.logger.warning(f"Unknown parameter: {param}")
    
    def get_statistics(self, results: List[RerankedResult]) -> Dict[str, Any]:
        """Get statistics about re-ranking results."""
        if not results:
            return {}
        
        semantic_scores = [r.semantic_score for r in results]
        original_scores = [r.original_score for r in results]
        combined_scores = [r.combined_score for r in results]
        
        return {
            'total_results': len(results),
            'score_statistics': {
                'semantic': {
                    'mean': np.mean(semantic_scores),
                    'std': np.std(semantic_scores),
                    'min': np.min(semantic_scores),
                    'max': np.max(semantic_scores)
                },
                'original': {
                    'mean': np.mean(original_scores),
                    'std': np.std(original_scores),
                    'min': np.min(original_scores),
                    'max': np.max(original_scores)
                },
                'combined': {
                    'mean': np.mean(combined_scores),
                    'std': np.std(combined_scores),
                    'min': np.min(combined_scores),
                    'max': np.max(combined_scores)
                }
            },
            'context_usage': {
                'with_context': sum(
                    1 for r in results 
                    if r.contextual_evidence.preceding_context or 
                       r.contextual_evidence.following_context
                ),
                'without_context': sum(
                    1 for r in results 
                    if not r.contextual_evidence.preceding_context and 
                       not r.contextual_evidence.following_context
                )
            }
        }