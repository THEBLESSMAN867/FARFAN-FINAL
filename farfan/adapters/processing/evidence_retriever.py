from typing import List, Dict, Any, Optional
import hashlib
import numpy as np
from farfan.microservices.tracing import TraceManager, TraceEventType
from tracing.decorators import trace_pipeline_stage


class EvidenceRetriever:
    def __init__(self, top_k: int = 10, similarity_threshold: float = 0.7):
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold
        self.trace_manager = TraceManager()
        self.embedding_store = {}  # In practice, this would be a vector database
    
    @trace_pipeline_stage("evidence_retrieval")
    def retrieve_evidence(self, query_embedding: Dict[str, Any], 
                         candidate_embeddings: List[Dict[str, Any]], 
                         top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """Retrieve relevant evidence chunks based on query similarity."""
        top_k = top_k or self.top_k
        query_vector = np.array(query_embedding["embedding"])
        query_trace_id = query_embedding.get("trace_id")
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.EVIDENCE_RETRIEVAL,
            parent_trace_id,
            {
                "query_id": query_embedding.get("embedding_id"),
                "candidate_count": len(candidate_embeddings),
                "top_k": top_k,
                "similarity_threshold": self.similarity_threshold,
                "query_preview": query_embedding.get("query", "")[:100]
            }
        ) as retrieval_trace_id:
            
            # Calculate similarities
            similarities = []
            for candidate in candidate_embeddings:
                candidate_vector = np.array(candidate["embedding"])
                similarity = self._cosine_similarity(query_vector, candidate_vector)
                
                if similarity >= self.similarity_threshold:
                    similarities.append({
                        "candidate": candidate,
                        "similarity": similarity
                    })
            
            # Sort by similarity and take top-k
            similarities.sort(key=lambda x: x["similarity"], reverse=True)
            top_matches = similarities[:top_k]
            
            evidence_results = []
            evidence_ids = []
            
            for i, match in enumerate(top_matches):
                candidate = match["candidate"]
                similarity = match["similarity"]
                
                # Create evidence ID
                evidence_id = hashlib.md5(
                    f"evidence_{query_embedding.get('embedding_id')}_{candidate.get('embedding_id')}_{similarity:.4f}".encode()
                ).hexdigest()
                evidence_ids.append(evidence_id)
                
                # Create sub-trace for each evidence piece
                with self.trace_manager.trace_context(
                    TraceEventType.EVIDENCE_RETRIEVAL,
                    retrieval_trace_id,
                    {
                        "evidence_rank": i + 1,
                        "similarity_score": similarity,
                        "chunk_id": candidate.get("chunk_id"),
                        "source_document": candidate.get("source_path"),
                        "source_section": candidate.get("source_section")
                    }
                ) as evidence_trace_id:
                    
                    # Update lineage - connect query to evidence
                    if query_trace_id:
                        try:
                            self.trace_manager.update_lineage(query_trace_id, evidence_ids=[evidence_id])
                        except ValueError:
                            pass
                    
                    # Update candidate embedding lineage
                    candidate_trace_id = candidate.get("chunk_trace_id")
                    if candidate_trace_id:
                        try:
                            self.trace_manager.update_lineage(candidate_trace_id, evidence_ids=[evidence_id])
                        except ValueError:
                            pass
                    
                    # Create lineage for evidence
                    if candidate_trace_id:
                        candidate_lineage = self.trace_manager.get_lineage(candidate_trace_id)
                        if candidate_lineage:
                            self.trace_manager.create_lineage(
                                trace_id=evidence_trace_id,
                                source_document=candidate_lineage.source_document,
                                document_section=candidate_lineage.document_section
                            )
                            self.trace_manager.update_lineage(
                                evidence_trace_id,
                                chunk_ids=candidate_lineage.chunk_ids,
                                embedding_ids=candidate_lineage.embedding_ids + [candidate.get("embedding_id")],
                                evidence_ids=[evidence_id]
                            )
                    
                    evidence_results.append({
                        "evidence_id": evidence_id,
                        "rank": i + 1,
                        "similarity_score": similarity,
                        "chunk_id": candidate.get("chunk_id"),
                        "embedding_id": candidate.get("embedding_id"),
                        "text": self._get_chunk_text(candidate),
                        "source_document_id": candidate.get("source_document_id"),
                        "source_path": candidate.get("source_path"),
                        "source_section": candidate.get("source_section"),
                        "chunk_start": candidate.get("start_char"),
                        "chunk_end": candidate.get("end_char"),
                        "trace_id": evidence_trace_id,
                        "retrieval_trace_id": retrieval_trace_id,
                        "query_trace_id": query_trace_id,
                        "candidate_trace_id": candidate_trace_id
                    })
            
            # Update retrieval trace with summary
            self.trace_manager.end_trace(
                retrieval_trace_id,
                "success",
                additional_metadata={
                    "evidence_count": len(evidence_results),
                    "evidence_ids": evidence_ids,
                    "avg_similarity": np.mean([r["similarity_score"] for r in evidence_results]) if evidence_results else 0,
                    "min_similarity": min([r["similarity_score"] for r in evidence_results]) if evidence_results else 0,
                    "max_similarity": max([r["similarity_score"] for r in evidence_results]) if evidence_results else 0
                }
            )
            
            return evidence_results
    
    @trace_pipeline_stage("evidence_retrieval")
    def retrieve_multi_query_evidence(self, query_embeddings: List[Dict[str, Any]], 
                                    candidate_embeddings: List[Dict[str, Any]], 
                                    fusion_method: str = "rrf") -> List[Dict[str, Any]]:
        """Retrieve evidence for multiple queries and fuse results."""
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.EVIDENCE_RETRIEVAL,
            parent_trace_id,
            {
                "multi_query_retrieval": True,
                "query_count": len(query_embeddings),
                "candidate_count": len(candidate_embeddings),
                "fusion_method": fusion_method
            }
        ) as multi_retrieval_trace_id:
            
            all_evidence = []
            query_results = []
            
            # Retrieve evidence for each query
            for i, query_embedding in enumerate(query_embeddings):
                with self.trace_manager.trace_context(
                    TraceEventType.EVIDENCE_RETRIEVAL,
                    multi_retrieval_trace_id,
                    {
                        "query_index": i,
                        "query_id": query_embedding.get("embedding_id"),
                        "is_sub_query": True
                    }
                ) as sub_query_trace_id:
                    
                    evidence = self.retrieve_evidence(query_embedding, candidate_embeddings)
                    query_results.append(evidence)
                    all_evidence.extend(evidence)
            
            # Fuse results
            if fusion_method == "rrf":  # Reciprocal Rank Fusion
                fused_evidence = self._reciprocal_rank_fusion(query_results)
            else:  # Simple score averaging
                fused_evidence = self._average_score_fusion(query_results)
            
            # Update lineage for fused results
            for evidence in fused_evidence:
                evidence["multi_query_trace_id"] = multi_retrieval_trace_id
            
            return fused_evidence
    
    @trace_pipeline_stage("evidence_retrieval")
    def filter_evidence_by_criteria(self, evidence: List[Dict[str, Any]], 
                                  min_similarity: Optional[float] = None,
                                  required_sections: Optional[List[str]] = None,
                                  max_chunk_age: Optional[int] = None) -> List[Dict[str, Any]]:
        """Filter evidence based on various criteria with trace tracking."""
        
        min_similarity = min_similarity or self.similarity_threshold
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.EVIDENCE_RETRIEVAL,
            parent_trace_id,
            {
                "filtering": True,
                "input_count": len(evidence),
                "min_similarity": min_similarity,
                "required_sections": required_sections,
                "max_chunk_age": max_chunk_age
            }
        ) as filter_trace_id:
            
            filtered_evidence = []
            
            for evidence_item in evidence:
                keep = True
                filter_reasons = []
                
                # Similarity filter
                if evidence_item["similarity_score"] < min_similarity:
                    keep = False
                    filter_reasons.append("low_similarity")
                
                # Section filter
                if required_sections and evidence_item.get("source_section") not in required_sections:
                    keep = False
                    filter_reasons.append("section_mismatch")
                
                if keep:
                    # Update trace information
                    evidence_item["filter_trace_id"] = filter_trace_id
                    filtered_evidence.append(evidence_item)
                else:
                    # Log filtered out evidence
                    self.trace_manager.end_trace(
                        filter_trace_id,
                        "success",
                        additional_metadata={
                            "filtered_evidence_id": evidence_item.get("evidence_id"),
                            "filter_reasons": filter_reasons
                        }
                    )
            
            return filtered_evidence
    
    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors."""
        dot_product = np.dot(a, b)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        
        if norm_a == 0 or norm_b == 0:
            return 0.0
        
        return dot_product / (norm_a * norm_b)
    
    def _get_chunk_text(self, candidate: Dict[str, Any]) -> str:
        """Extract text from candidate (simplified)."""
        # In practice, this would retrieve text from the candidate data
        return candidate.get("text", candidate.get("chunk_text", ""))
    
    def _reciprocal_rank_fusion(self, query_results: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Fuse multiple query results using reciprocal rank fusion."""
        evidence_scores = {}
        k = 60  # RRF parameter
        
        for results in query_results:
            for rank, evidence in enumerate(results):
                evidence_id = evidence["evidence_id"]
                rrf_score = 1 / (k + rank + 1)
                
                if evidence_id not in evidence_scores:
                    evidence_scores[evidence_id] = {"evidence": evidence, "score": 0}
                
                evidence_scores[evidence_id]["score"] += rrf_score
        
        # Sort by fused score
        fused_results = sorted(evidence_scores.values(), key=lambda x: x["score"], reverse=True)
        
        # Update ranks and scores
        final_results = []
        for i, item in enumerate(fused_results[:self.top_k]):
            evidence = item["evidence"].copy()
            evidence["fused_rank"] = i + 1
            evidence["fused_score"] = item["score"]
            final_results.append(evidence)
        
        return final_results
    
    def _average_score_fusion(self, query_results: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Fuse multiple query results using average similarity scores."""
        evidence_scores = {}
        
        for results in query_results:
            for evidence in results:
                evidence_id = evidence["evidence_id"]
                similarity = evidence["similarity_score"]
                
                if evidence_id not in evidence_scores:
                    evidence_scores[evidence_id] = {"evidence": evidence, "scores": [], "count": 0}
                
                evidence_scores[evidence_id]["scores"].append(similarity)
                evidence_scores[evidence_id]["count"] += 1
        
        # Calculate average scores
        for evidence_id, data in evidence_scores.items():
            data["avg_score"] = sum(data["scores"]) / len(data["scores"])
        
        # Sort by average score
        fused_results = sorted(evidence_scores.values(), key=lambda x: x["avg_score"], reverse=True)
        
        # Update ranks and scores
        final_results = []
        for i, item in enumerate(fused_results[:self.top_k]):
            evidence = item["evidence"].copy()
            evidence["fused_rank"] = i + 1
            evidence["fused_score"] = item["avg_score"]
            evidence["query_appearances"] = item["count"]
            final_results.append(evidence)
        
        return final_results