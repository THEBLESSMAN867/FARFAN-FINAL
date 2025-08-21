"""Relevance scoring and ranking algorithms."""
import numpy as np
from typing import List, Dict, Any, Tuple
from nlp_engine.models.document import DocumentChunk
from nlp_engine.models.evidence import Evidence, EvidenceType
import re


class RelevanceScorer:
    """Handles relevance scoring for search results and evidence."""
    
    def __init__(self, 
                 semantic_weight: float = 0.6,
                 keyword_weight: float = 0.2,
                 position_weight: float = 0.1,
                 freshness_weight: float = 0.1):
        self.semantic_weight = semantic_weight
        self.keyword_weight = keyword_weight
        self.position_weight = position_weight
        self.freshness_weight = freshness_weight
    
    def score_chunk_relevance(self, 
                            chunk: DocumentChunk, 
                            query: str, 
                            query_embedding: List[float],
                            semantic_similarity: float) -> float:
        """Score the relevance of a chunk to a query."""
        scores = {}
        
        # Semantic similarity score
        scores['semantic'] = semantic_similarity
        
        # Keyword matching score
        scores['keyword'] = self._calculate_keyword_score(chunk.content, query)
        
        # Position score (earlier chunks might be more important)
        scores['position'] = self._calculate_position_score(chunk.chunk_index)
        
        # Document freshness (if metadata available)
        scores['freshness'] = self._calculate_freshness_score(chunk.metadata)
        
        # Combined score
        total_score = (
            scores['semantic'] * self.semantic_weight +
            scores['keyword'] * self.keyword_weight +
            scores['position'] * self.position_weight +
            scores['freshness'] * self.freshness_weight
        )
        
        return min(1.0, max(0.0, total_score))
    
    def _calculate_keyword_score(self, content: str, query: str) -> float:
        """Calculate keyword matching score."""
        content_lower = content.lower()
        query_words = query.lower().split()
        
        if not query_words:
            return 0.0
        
        matches = 0
        total_words = len(query_words)
        
        for word in query_words:
            if word in content_lower:
                matches += 1
        
        return matches / total_words
    
    def _calculate_position_score(self, chunk_index: int, max_bonus: float = 0.2) -> float:
        """Calculate position-based score (earlier chunks get slight bonus)."""
        if chunk_index == 0:
            return max_bonus
        elif chunk_index <= 5:
            return max_bonus * (1 - chunk_index / 5)
        else:
            return 0.0
    
    def _calculate_freshness_score(self, metadata: Dict[str, Any]) -> float:
        """Calculate freshness score based on document age."""
        # Simple implementation - in practice, use actual timestamps
        return 0.5  # Default neutral score
    
    def score_evidence_confidence(self, evidence: Evidence, context_length: int = 100) -> float:
        """Score evidence confidence based on various factors."""
        confidence_factors = {}
        
        # Content length factor
        content_length = len(evidence.content)
        if content_length < 20:
            confidence_factors['length'] = 0.3
        elif content_length < 100:
            confidence_factors['length'] = 0.7
        else:
            confidence_factors['length'] = 1.0
        
        # Evidence type factor
        type_scores = {
            EvidenceType.DIRECT_QUOTE: 1.0,
            EvidenceType.PARAPHRASE: 0.8,
            EvidenceType.INFERENCE: 0.6,
            EvidenceType.SUMMARY: 0.7
        }
        confidence_factors['type'] = type_scores.get(evidence.evidence_type, 0.5)
        
        # Context richness factor
        context_richness = min(1.0, len(evidence.context) / context_length)
        confidence_factors['context'] = context_richness
        
        # Combined confidence score
        confidence = np.mean(list(confidence_factors.values()))
        return min(1.0, max(0.0, confidence))
    
    def rank_search_results(self, 
                          results: List[Tuple[Dict[str, Any], float]], 
                          query: str) -> List[Tuple[Dict[str, Any], float]]:
        """Re-rank search results using multiple factors."""
        scored_results = []
        
        for result, initial_score in results:
            # Apply additional ranking factors
            final_score = self._apply_ranking_factors(result, initial_score, query)
            scored_results.append((result, final_score))
        
        # Sort by final score
        scored_results.sort(key=lambda x: x[1], reverse=True)
        return scored_results
    
    def _apply_ranking_factors(self, result: Dict[str, Any], initial_score: float, query: str) -> float:
        """Apply additional ranking factors to initial score."""
        # Document diversity factor (avoid too many results from same document)
        diversity_penalty = 1.0  # Could implement document clustering penalty
        
        # Query-specific boosting
        query_boost = self._calculate_query_boost(result.get('content', ''), query)
        
        final_score = initial_score * diversity_penalty * query_boost
        return min(1.0, max(0.0, final_score))
    
    def _calculate_query_boost(self, content: str, query: str) -> float:
        """Calculate query-specific boosting factor."""
        # Simple implementation - boost if query terms appear close together
        content_lower = content.lower()
        query_words = query.lower().split()
        
        if len(query_words) < 2:
            return 1.0
        
        # Check if query words appear within a window
        window_size = 50
        boost_factor = 1.0
        
        for word in query_words:
            if word in content_lower:
                boost_factor *= 1.1
        
        return min(1.5, boost_factor)  # Cap the boost