from typing import List, Dict, Any, Optional, Tuple
import hashlib
import numpy as np
from farfan.microservices.tracing import TraceManager, TraceEventType
from tracing.decorators import trace_pipeline_stage


class Scorer:
    def __init__(self):
        self.trace_manager = TraceManager()
    
    @trace_pipeline_stage("scoring_calculation")
    def calculate_relevance_scores(self, evidence: List[Dict[str, Any]], 
                                 query_context: Dict[str, Any],
                                 scoring_method: str = "weighted") -> List[Dict[str, Any]]:
        """Calculate relevance scores for evidence pieces."""
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.SCORING_CALCULATION,
            parent_trace_id,
            {
                "scoring_method": scoring_method,
                "evidence_count": len(evidence),
                "query_context": query_context.get("query", "")[:100]
            }
        ) as scoring_trace_id:
            
            scored_evidence = []
            score_ids = []
            
            for evidence_item in evidence:
                # Create individual score trace
                with self.trace_manager.trace_context(
                    TraceEventType.SCORING_CALCULATION,
                    scoring_trace_id,
                    {
                        "evidence_id": evidence_item.get("evidence_id"),
                        "chunk_id": evidence_item.get("chunk_id"),
                        "source_similarity": evidence_item.get("similarity_score", 0)
                    }
                ) as individual_score_trace_id:
                    
                    # Calculate various score components
                    similarity_score = evidence_item.get("similarity_score", 0)
                    position_score = self._calculate_position_score(evidence_item.get("rank", 1))
                    section_score = self._calculate_section_score(evidence_item.get("source_section", ""))
                    length_score = self._calculate_length_score(evidence_item.get("text", ""))
                    
                    # Combine scores based on method
                    if scoring_method == "weighted":
                        final_score = self._weighted_score_combination(
                            similarity_score, position_score, section_score, length_score
                        )
                    elif scoring_method == "linear":
                        final_score = (similarity_score + position_score + section_score + length_score) / 4
                    else:  # simple - just use similarity
                        final_score = similarity_score
                    
                    # Create score ID
                    score_id = hashlib.md5(
                        f"score_{evidence_item.get('evidence_id')}_{final_score:.6f}_{scoring_method}".encode()
                    ).hexdigest()
                    score_ids.append(score_id)
                    
                    # Update evidence lineage
                    evidence_trace_id = evidence_item.get("trace_id")
                    if evidence_trace_id:
                        try:
                            self.trace_manager.update_lineage(evidence_trace_id, score_ids=[score_id])
                        except ValueError:
                            pass
                    
                    # Create lineage for score
                    if evidence_trace_id:
                        evidence_lineage = self.trace_manager.get_lineage(evidence_trace_id)
                        if evidence_lineage:
                            self.trace_manager.create_lineage(
                                trace_id=individual_score_trace_id,
                                source_document=evidence_lineage.source_document,
                                document_section=evidence_lineage.document_section
                            )
                            self.trace_manager.update_lineage(
                                individual_score_trace_id,
                                chunk_ids=evidence_lineage.chunk_ids,
                                embedding_ids=evidence_lineage.embedding_ids,
                                evidence_ids=evidence_lineage.evidence_ids + [evidence_item.get("evidence_id")],
                                score_ids=[score_id]
                            )
                    
                    scored_item = evidence_item.copy()
                    scored_item.update({
                        "score_id": score_id,
                        "relevance_score": final_score,
                        "score_components": {
                            "similarity": similarity_score,
                            "position": position_score,
                            "section": section_score,
                            "length": length_score
                        },
                        "scoring_method": scoring_method,
                        "score_trace_id": individual_score_trace_id,
                        "scoring_trace_id": scoring_trace_id
                    })
                    
                    scored_evidence.append(scored_item)
            
            # Sort by relevance score
            scored_evidence.sort(key=lambda x: x["relevance_score"], reverse=True)
            
            # Update ranks based on scores
            for i, item in enumerate(scored_evidence):
                item["score_rank"] = i + 1
            
            # Update scoring trace with summary
            self.trace_manager.end_trace(
                scoring_trace_id,
                "success",
                additional_metadata={
                    "scores_calculated": len(scored_evidence),
                    "score_ids": score_ids,
                    "avg_score": np.mean([item["relevance_score"] for item in scored_evidence]) if scored_evidence else 0,
                    "score_range": {
                        "min": min([item["relevance_score"] for item in scored_evidence]) if scored_evidence else 0,
                        "max": max([item["relevance_score"] for item in scored_evidence]) if scored_evidence else 0
                    }
                }
            )
            
            return scored_evidence
    
    @trace_pipeline_stage("scoring_calculation")
    def calculate_aggregate_scores(self, scored_evidence: List[Dict[str, Any]], 
                                 aggregation_method: str = "top_k_mean") -> Dict[str, Any]:
        """Calculate aggregate scores across multiple evidence pieces."""
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.SCORING_CALCULATION,
            parent_trace_id,
            {
                "aggregation_method": aggregation_method,
                "evidence_count": len(scored_evidence),
                "aggregate_calculation": True
            }
        ) as aggregate_trace_id:
            
            if not scored_evidence:
                return {
                    "aggregate_score": 0.0,
                    "confidence": 0.0,
                    "evidence_count": 0,
                    "method": aggregation_method,
                    "trace_id": aggregate_trace_id
                }
            
            scores = [item["relevance_score"] for item in scored_evidence]
            
            # Calculate aggregate based on method
            if aggregation_method == "top_k_mean":
                k = min(5, len(scores))  # Top 5 or all if fewer
                top_scores = sorted(scores, reverse=True)[:k]
                aggregate_score = np.mean(top_scores)
                confidence = self._calculate_confidence(top_scores, scores)
                
            elif aggregation_method == "weighted_mean":
                weights = [1 / (i + 1) for i in range(len(scores))]  # Decreasing weights by rank
                aggregate_score = np.average(scores, weights=weights)
                confidence = self._calculate_weighted_confidence(scores, weights)
                
            elif aggregation_method == "harmonic_mean":
                # Add small epsilon to avoid division by zero
                safe_scores = [max(score, 0.001) for score in scores]
                aggregate_score = len(safe_scores) / sum(1/score for score in safe_scores)
                confidence = min(aggregate_score, 1.0)
                
            else:  # simple mean
                aggregate_score = np.mean(scores)
                confidence = 1.0 - np.std(scores)  # Lower std = higher confidence
            
            # Create aggregate score ID
            aggregate_score_id = hashlib.md5(
                f"aggregate_{aggregate_score:.6f}_{aggregation_method}_{len(scored_evidence)}".encode()
            ).hexdigest()
            
            # Update lineage for all contributing evidence
            all_source_docs = set()
            all_score_ids = []
            
            for evidence in scored_evidence:
                score_trace_id = evidence.get("score_trace_id")
                if score_trace_id:
                    try:
                        lineage = self.trace_manager.get_lineage(score_trace_id)
                        if lineage:
                            all_source_docs.add(lineage.source_document)
                            all_score_ids.extend(lineage.score_ids)
                    except Exception as e:
                        from ingestion_engine.exception_telemetry import log_structured_exception
                        log_structured_exception(
                            type(e), e, e.__traceback__,
                            context={
                                "score_id": score_id,
                                "trace_manager_available": hasattr(self, 'trace_manager')
                            },
                            component="scorer",
                            operation="get_score_lineage"
                        )
            
            # Create aggregate lineage
            self.trace_manager.create_lineage(
                trace_id=aggregate_trace_id,
                source_document=f"aggregate_of_{len(all_source_docs)}_docs",
                document_section="multiple_sections"
            )
            self.trace_manager.update_lineage(
                aggregate_trace_id,
                score_ids=all_score_ids + [aggregate_score_id]
            )
            
            return {
                "aggregate_score_id": aggregate_score_id,
                "aggregate_score": aggregate_score,
                "confidence": max(0.0, min(1.0, confidence)),  # Clamp to [0, 1]
                "evidence_count": len(scored_evidence),
                "method": aggregation_method,
                "score_distribution": {
                    "mean": np.mean(scores),
                    "std": np.std(scores),
                    "min": min(scores),
                    "max": max(scores),
                    "median": np.median(scores)
                },
                "contributing_evidence_ids": [item.get("evidence_id") for item in scored_evidence],
                "trace_id": aggregate_trace_id
            }
    
    @trace_pipeline_stage("scoring_calculation")
    def calculate_section_scores(self, scored_evidence: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        """Calculate scores grouped by document section."""
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.SCORING_CALCULATION,
            parent_trace_id,
            {
                "section_scoring": True,
                "evidence_count": len(scored_evidence)
            }
        ) as section_scoring_trace_id:
            
            section_groups = {}
            
            # Group evidence by section
            for evidence in scored_evidence:
                section = evidence.get("source_section", "unknown")
                if section not in section_groups:
                    section_groups[section] = []
                section_groups[section].append(evidence)
            
            section_scores = {}
            
            for section, evidence_list in section_groups.items():
                # Calculate section aggregate
                with self.trace_manager.trace_context(
                    TraceEventType.SCORING_CALCULATION,
                    section_scoring_trace_id,
                    {
                        "section": section,
                        "section_evidence_count": len(evidence_list)
                    }
                ) as section_trace_id:
                    
                    section_aggregate = self.calculate_aggregate_scores(evidence_list, "top_k_mean")
                    section_aggregate["section"] = section
                    section_aggregate["section_trace_id"] = section_trace_id
                    
                    section_scores[section] = section_aggregate
            
            return section_scores
    
    def _calculate_position_score(self, rank: int) -> float:
        """Calculate score based on evidence position/rank."""
        # Higher rank = lower position score (exponential decay)
        return 1.0 / (1.0 + np.log(rank))
    
    def _calculate_section_score(self, section: str) -> float:
        """Calculate score based on document section importance."""
        # Simplified section weighting
        section_weights = {
            "executive_summary": 1.0,
            "introduction": 0.8,
            "methodology": 0.9,
            "results": 1.0,
            "conclusions": 0.9,
            "recommendations": 1.0,
            "appendix": 0.6,
            "references": 0.3,
            "unknown": 0.7
        }
        
        section_lower = section.lower().replace(" ", "_")
        return section_weights.get(section_lower, 0.7)
    
    def _calculate_length_score(self, text: str) -> float:
        """Calculate score based on text length (optimal range)."""
        length = len(text)
        
        # Optimal length range: 100-500 characters
        if 100 <= length <= 500:
            return 1.0
        elif length < 100:
            return length / 100  # Penalty for too short
        else:
            return 500 / length  # Penalty for too long (diminishing)
    
    def _weighted_score_combination(self, similarity: float, position: float, 
                                  section: float, length: float) -> float:
        """Combine score components with weights."""
        weights = {
            "similarity": 0.5,
            "position": 0.2,
            "section": 0.2,
            "length": 0.1
        }
        
        return (
            similarity * weights["similarity"] +
            position * weights["position"] +
            section * weights["section"] +
            length * weights["length"]
        )
    
    def _calculate_confidence(self, top_scores: List[float], all_scores: List[float]) -> float:
        """Calculate confidence based on score distribution."""
        if len(top_scores) < 2:
            return 0.5
        
        # Higher confidence if top scores are consistent and separated from lower scores
        top_mean = np.mean(top_scores)
        top_std = np.std(top_scores)
        all_mean = np.mean(all_scores)
        
        # Confidence increases with: high top scores, low variance in top scores, good separation
        separation = top_mean - all_mean
        consistency = 1.0 - min(top_std, 0.5)  # Cap the penalty for high variance
        
        confidence = (top_mean + separation + consistency) / 3
        return max(0.0, min(1.0, confidence))
    
    def _calculate_weighted_confidence(self, scores: List[float], weights: List[float]) -> float:
        """Calculate confidence for weighted scoring."""
        if not scores:
            return 0.0
        
        weighted_mean = np.average(scores, weights=weights)
        # Confidence based on weighted mean and top score consistency
        top_scores = sorted(scores, reverse=True)[:3]
        consistency = 1.0 - np.std(top_scores) if len(top_scores) > 1 else 1.0
        
        return (weighted_mean + consistency) / 2