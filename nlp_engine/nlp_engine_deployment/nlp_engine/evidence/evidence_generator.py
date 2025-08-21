"""Evidence generation from search results."""
import uuid
from typing import List, Dict, Any, Tuple
from nlp_engine.models.document import DocumentChunk
from nlp_engine.models.evidence import Evidence, EvidenceType, EvidenceCluster, EvidenceResponse
from nlp_engine.scoring.relevance_scorer import RelevanceScorer
import re
from datetime import datetime
import numpy as np


class EvidenceGenerator:
    """Generates evidence from document chunks and search results."""
    
    def __init__(self, 
                 confidence_threshold: float = 0.5,
                 max_evidence_per_cluster: int = 5,
                 context_window: int = 200):
        self.confidence_threshold = confidence_threshold
        self.max_evidence_per_cluster = max_evidence_per_cluster
        self.context_window = context_window
        self.scorer = RelevanceScorer()
    
    async def generate_evidence(self, 
                              query: str,
                              search_results: List[Tuple[Dict[str, Any], float]],
                              document_chunks: Dict[str, DocumentChunk]) -> EvidenceResponse:
        """Generate evidence response from search results."""
        start_time = datetime.now()
        
        # Extract evidence from search results
        evidence_list = []
        for result, score in search_results:
            chunk_id = result.get('id')
            if chunk_id and chunk_id in document_chunks:
                chunk = document_chunks[chunk_id]
                evidence = self._extract_evidence_from_chunk(
                    chunk, query, score
                )
                if evidence and evidence.confidence_score >= self.confidence_threshold:
                    evidence_list.append(evidence)
        
        # Cluster similar evidence
        clusters = self._cluster_evidence(evidence_list, query)
        
        # Create response
        execution_time = (datetime.now() - start_time).total_seconds()
        
        response = EvidenceResponse(
            query=query,
            evidence_clusters=clusters,
            total_evidence_count=len(evidence_list),
            execution_time=execution_time,
            confidence_threshold=self.confidence_threshold,
            metadata={
                'search_results_count': len(search_results),
                'clusters_generated': len(clusters)
            }
        )
        
        return response
    
    def _extract_evidence_from_chunk(self, 
                                   chunk: DocumentChunk, 
                                   query: str, 
                                   relevance_score: float) -> Evidence:
        """Extract evidence from a document chunk."""
        # Determine evidence type based on content analysis
        evidence_type = self._determine_evidence_type(chunk.content, query)
        
        # Extract context around the chunk
        context = self._extract_context(chunk)
        
        # Create evidence
        evidence = Evidence(
            id=str(uuid.uuid4()),
            content=chunk.content,
            source_document_id=chunk.document_id,
            source_chunk_id=chunk.id,
            evidence_type=evidence_type,
            confidence_score=0.0,  # Will be calculated
            relevance_score=relevance_score,
            start_position=chunk.start_position,
            end_position=chunk.end_position,
            context=context,
            metadata={
                'chunk_index': chunk.chunk_index,
                'extraction_method': 'direct_chunk'
            }
        )
        
        # Calculate confidence score
        evidence.confidence_score = self.scorer.score_evidence_confidence(
            evidence, len(context)
        )
        
        return evidence
    
    def _determine_evidence_type(self, content: str, query: str) -> EvidenceType:
        """Determine the type of evidence based on content analysis."""
        content_lower = content.lower()
        query_lower = query.lower()
        
        # Check for direct quotes (simple heuristic)
        if '"' in content or "'" in content:
            return EvidenceType.DIRECT_QUOTE
        
        # Check for summarization indicators
        summary_indicators = ['in summary', 'to conclude', 'overall', 'in general']
        if any(indicator in content_lower for indicator in summary_indicators):
            return EvidenceType.SUMMARY
        
        # Check for inference indicators
        inference_indicators = ['suggests', 'implies', 'indicates', 'therefore', 'thus']
        if any(indicator in content_lower for indicator in inference_indicators):
            return EvidenceType.INFERENCE
        
        # Default to paraphrase
        return EvidenceType.PARAPHRASE
    
    def _extract_context(self, chunk: DocumentChunk) -> str:
        """Extract context around the evidence chunk."""
        # In a real implementation, you'd extract surrounding text
        # For now, return the chunk content as context
        return chunk.content[:self.context_window]
    
    def _cluster_evidence(self, evidence_list: List[Evidence], query: str) -> List[EvidenceCluster]:
        """Cluster similar evidence together."""
        if not evidence_list:
            return []
        
        clusters = []
        used_evidence = set()
        
        for evidence in evidence_list:
            if evidence.id in used_evidence:
                continue
            
            # Start a new cluster
            cluster_evidence = [evidence]
            used_evidence.add(evidence.id)
            
            # Find similar evidence
            for other_evidence in evidence_list:
                if (other_evidence.id not in used_evidence and 
                    self._evidence_similarity(evidence, other_evidence) > 0.7):
                    cluster_evidence.append(other_evidence)
                    used_evidence.add(other_evidence.id)
                    
                    if len(cluster_evidence) >= self.max_evidence_per_cluster:
                        break
            
            # Create cluster
            cluster = self._create_evidence_cluster(cluster_evidence, query)
            clusters.append(cluster)
        
        # Sort clusters by score
        clusters.sort(key=lambda c: c.cluster_score, reverse=True)
        return clusters
    
    def _evidence_similarity(self, evidence1: Evidence, evidence2: Evidence) -> float:
        """Calculate similarity between two evidence pieces."""
        # Simple content similarity (in practice, use embeddings)
        content1_words = set(evidence1.content.lower().split())
        content2_words = set(evidence2.content.lower().split())
        
        if not content1_words or not content2_words:
            return 0.0
        
        intersection = len(content1_words & content2_words)
        union = len(content1_words | content2_words)
        
        return intersection / union if union > 0 else 0.0
    
    def _create_evidence_cluster(self, 
                               evidence_list: List[Evidence], 
                               query: str) -> EvidenceCluster:
        """Create an evidence cluster from a list of evidence."""
        # Calculate cluster score
        scores = [evidence.confidence_score * evidence.relevance_score 
                 for evidence in evidence_list]
        cluster_score = np.mean(scores) if scores else 0.0
        
        # Generate topic and summary
        topic = self._generate_cluster_topic(evidence_list, query)
        summary = self._generate_cluster_summary(evidence_list)
        
        return EvidenceCluster(
            id=str(uuid.uuid4()),
            evidence_list=evidence_list,
            cluster_score=cluster_score,
            topic=topic,
            summary=summary,
            metadata={
                'evidence_count': len(evidence_list),
                'average_confidence': np.mean([e.confidence_score for e in evidence_list]),
                'evidence_types': list(set(e.evidence_type.value for e in evidence_list))
            }
        )
    
    def _generate_cluster_topic(self, evidence_list: List[Evidence], query: str) -> str:
        """Generate a topic for the evidence cluster."""
        # Simple implementation - use most common words
        all_words = []
        for evidence in evidence_list:
            words = evidence.content.lower().split()
            all_words.extend(words)
        
        # Count word frequencies
        word_freq = {}
        for word in all_words:
            if len(word) > 3:  # Skip short words
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Get top words
        top_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:3]
        topic_words = [word for word, freq in top_words]
        
        return f"Evidence about: {', '.join(topic_words)}" if topic_words else f"Evidence for: {query[:50]}"
    
    def _generate_cluster_summary(self, evidence_list: List[Evidence]) -> str:
        """Generate a summary for the evidence cluster."""
        if not evidence_list:
            return "No evidence available."
        
        # Simple implementation - use first evidence as summary
        primary_evidence = evidence_list[0]
        summary = primary_evidence.content[:200]
        
        if len(evidence_list) > 1:
            summary += f" ... (and {len(evidence_list) - 1} more related evidence pieces)"
        
        return summary