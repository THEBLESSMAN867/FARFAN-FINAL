from typing import List, Dict, Any, Optional
import hashlib
import datetime
from farfan.microservices.tracing import TraceManager, TraceEventType
from tracing.decorators import trace_pipeline_stage
from .conjunctive_model import ConjunctiveModel


class ReportCompiler:
    def __init__(self):
        self.trace_manager = TraceManager()
        self.conjunctive_model = ConjunctiveModel()
    
    @trace_pipeline_stage("report_compilation")
    def compile_final_report(self, scored_evidence: List[Dict[str, Any]], 
                           aggregate_scores: Dict[str, Any],
                           query_context: Dict[str, Any],
                           report_config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Compile final report with complete lineage tracing."""
        
        report_config = report_config or {}
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.REPORT_COMPILATION,
            parent_trace_id,
            {
                "evidence_count": len(scored_evidence),
                "query": query_context.get("query", "")[:100],
                "report_type": report_config.get("type", "standard"),
                "include_lineage": report_config.get("include_lineage", True)
            }
        ) as report_trace_id:
            
            # Generate report ID
            report_id = hashlib.md5(
                f"report_{report_trace_id}_{datetime.datetime.utcnow().isoformat()}".encode()
            ).hexdigest()
            
            # PASO INTERMEDIO: Evaluación conjuntiva de satisfacibilidad
            conjunctive_result = None
            if report_config.get("enable_conjunctive_evaluation", True):
                evaluation_rubric = report_config.get("evaluation_rubric")
                conjunctive_result = self.conjunctive_model.evaluate_satisfiability(
                    aggregate_scores, evaluation_rubric
                )
            
            # Compile report sections
            executive_summary = self._compile_executive_summary(scored_evidence, aggregate_scores)
            detailed_findings = self._compile_detailed_findings(scored_evidence)
            methodology = self._compile_methodology_section(query_context, report_config)
            appendices = self._compile_appendices(scored_evidence, report_config)
            
            # Create lineage trace for the report
            all_source_docs = set()
            all_chunk_ids = []
            all_embedding_ids = []
            all_evidence_ids = []
            all_score_ids = []
            
            # Collect lineage information from all evidence
            for evidence in scored_evidence:
                evidence_trace_id = evidence.get("trace_id")
                score_trace_id = evidence.get("score_trace_id")
                
                # Try to get lineage from evidence trace
                if evidence_trace_id:
                    try:
                        lineage = self.trace_manager.get_lineage(evidence_trace_id)
                        if lineage:
                            all_source_docs.add(lineage.source_document)
                            all_chunk_ids.extend(lineage.chunk_ids)
                            all_embedding_ids.extend(lineage.embedding_ids)
                            all_evidence_ids.extend(lineage.evidence_ids)
                    except Exception as e:
                        from ingestion_engine.exception_telemetry import log_structured_exception
                        log_structured_exception(
                            type(e), e, e.__traceback__,
                            context={
                                "evidence_trace_id": evidence_trace_id,
                                "evidence_keys": list(evidence.keys())
                            },
                            component="report_compiler",
                            operation="get_evidence_lineage"
                        )
                
                # Try to get lineage from score trace
                if score_trace_id:
                    try:
                        lineage = self.trace_manager.get_lineage(score_trace_id)
                        if lineage:
                            all_score_ids.extend(lineage.score_ids)
                    except Exception as e:
                        from ingestion_engine.exception_telemetry import log_structured_exception
                        log_structured_exception(
                            type(e), e, e.__traceback__,
                            context={
                                "score_trace_id": score_trace_id,
                                "lineage_available": lineage is not None if 'lineage' in locals() else False
                            },
                            component="report_compiler",
                            operation="get_score_lineage"
                        )
                
                # Collect direct IDs
                if evidence.get("chunk_id"):
                    all_chunk_ids.append(evidence["chunk_id"])
                if evidence.get("embedding_id"):
                    all_embedding_ids.append(evidence["embedding_id"])
                if evidence.get("evidence_id"):
                    all_evidence_ids.append(evidence["evidence_id"])
                if evidence.get("score_id"):
                    all_score_ids.append(evidence["score_id"])
            
            # Create comprehensive lineage for the report
            self.trace_manager.create_lineage(
                trace_id=report_trace_id,
                source_document=f"compilation_of_{len(all_source_docs)}_documents",
                document_section="final_report"
            )
            
            self.trace_manager.update_lineage(
                report_trace_id,
                chunk_ids=list(set(all_chunk_ids)),
                embedding_ids=list(set(all_embedding_ids)),
                evidence_ids=list(set(all_evidence_ids)),
                score_ids=list(set(all_score_ids)),
                final_report_id=report_id
            )
            
            # Build complete lineage trace if requested
            lineage_info = None
            if report_config.get("include_lineage", True):
                lineage_info = self._build_complete_lineage_trace(report_trace_id)
            
            # Compile final report
            final_report = {
                "report_id": report_id,
                "generated_at": datetime.datetime.utcnow().isoformat(),
                "query_context": query_context,
                "aggregate_scores": aggregate_scores,
                
                # Report sections
                "executive_summary": executive_summary,
                "detailed_findings": detailed_findings,
                "methodology": methodology,
                "appendices": appendices,
                
                # Metadata
                "evidence_count": len(scored_evidence),
                "source_document_count": len(all_source_docs),
                "processing_stats": {
                    "unique_chunks": len(set(all_chunk_ids)),
                    "unique_embeddings": len(set(all_embedding_ids)),
                    "unique_evidence": len(set(all_evidence_ids)),
                    "unique_scores": len(set(all_score_ids))
                },
                
                # Tracing information
                "trace_id": report_trace_id,
                "lineage_trace": lineage_info,
                "source_documents": list(all_source_docs),
                
                # Quality metrics
                "confidence_score": aggregate_scores.get("confidence", 0.0),
                "coverage_score": self._calculate_coverage_score(scored_evidence),
                "consistency_score": self._calculate_consistency_score(scored_evidence)
            }
            
            # INTEGRACIÓN NO DISRUPTIVA: Agregar metadata conjuntiva preservando backward compatibility
            if conjunctive_result:
                final_report["satisfiability_status"] = conjunctive_result["satisfiability_status"]
                final_report["unsatisfied_requirements"] = conjunctive_result["unsatisfied_requirements"]
                final_report["conjunctive_evaluation"] = {
                    "evaluation_id": conjunctive_result["evaluation_id"],
                    "requirement_details": conjunctive_result["requirement_details"],
                    "evaluation_metadata": conjunctive_result["evaluation_metadata"],
                    "trace_id": conjunctive_result["trace_id"]
                }
            
            return final_report
    
    @trace_pipeline_stage("report_compilation")
    def compile_section_report(self, section_scores: Dict[str, Dict[str, Any]], 
                             query_context: Dict[str, Any]) -> Dict[str, Any]:
        """Compile a report focused on specific sections."""
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.REPORT_COMPILATION,
            parent_trace_id,
            {
                "report_type": "section_focused",
                "section_count": len(section_scores),
                "query": query_context.get("query", "")[:100]
            }
        ) as section_report_trace_id:
            
            report_id = hashlib.md5(
                f"section_report_{section_report_trace_id}_{datetime.datetime.utcnow().isoformat()}".encode()
            ).hexdigest()
            
            # Analyze sections
            best_section = max(section_scores.items(), key=lambda x: x[1]["aggregate_score"]) if section_scores else (None, None)
            section_analysis = self._analyze_section_performance(section_scores)
            
            section_report = {
                "report_id": report_id,
                "report_type": "section_analysis",
                "generated_at": datetime.datetime.utcnow().isoformat(),
                "query_context": query_context,
                
                "section_scores": section_scores,
                "best_performing_section": {
                    "section": best_section[0],
                    "score": best_section[1]["aggregate_score"] if best_section[1] else 0,
                    "confidence": best_section[1]["confidence"] if best_section[1] else 0
                } if best_section[0] else None,
                
                "section_analysis": section_analysis,
                "recommendations": self._generate_section_recommendations(section_scores),
                
                "trace_id": section_report_trace_id
            }
            
            return section_report
    
    @trace_pipeline_stage("report_compilation")
    def compile_lineage_report(self, trace_id: str, include_full_tree: bool = True) -> Dict[str, Any]:
        """Compile a detailed lineage report for a specific trace."""
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.REPORT_COMPILATION,
            parent_trace_id,
            {
                "report_type": "lineage_analysis",
                "target_trace_id": trace_id,
                "include_full_tree": include_full_tree
            }
        ) as lineage_report_trace_id:
            
            # Get complete lineage information
            source_lineage = self.trace_manager.get_source_lineage(trace_id)
            trace_tree = self.trace_manager.get_trace_tree(trace_id) if include_full_tree else None
            
            # Build lineage summary
            lineage_summary = self._build_lineage_summary(source_lineage)
            
            lineage_report = {
                "report_id": hashlib.md5(f"lineage_{trace_id}_{lineage_report_trace_id}".encode()).hexdigest(),
                "report_type": "lineage_analysis",
                "generated_at": datetime.datetime.utcnow().isoformat(),
                "target_trace_id": trace_id,
                
                "lineage_chain": source_lineage,
                "trace_tree": trace_tree,
                "lineage_summary": lineage_summary,
                
                "trace_id": lineage_report_trace_id
            }
            
            return lineage_report
    
    def _compile_executive_summary(self, scored_evidence: List[Dict[str, Any]], 
                                 aggregate_scores: Dict[str, Any]) -> Dict[str, Any]:
        """Compile executive summary section."""
        if not scored_evidence:
            return {
                "overall_score": 0.0,
                "confidence": 0.0,
                "key_findings": [],
                "recommendation": "No relevant evidence found."
            }
        
        top_evidence = scored_evidence[:3]  # Top 3 pieces of evidence
        
        return {
            "overall_score": aggregate_scores.get("aggregate_score", 0.0),
            "confidence": aggregate_scores.get("confidence", 0.0),
            "evidence_count": len(scored_evidence),
            "top_evidence_sources": [
                {
                    "source": evidence.get("source_path", "Unknown"),
                    "section": evidence.get("source_section", "Unknown"),
                    "score": evidence.get("relevance_score", 0.0),
                    "preview": (evidence.get("text", "")[:100] + "...") if evidence.get("text") else ""
                }
                for evidence in top_evidence
            ],
            "key_findings": self._extract_key_findings(top_evidence),
            "recommendation": self._generate_recommendation(aggregate_scores)
        }
    
    def _compile_detailed_findings(self, scored_evidence: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Compile detailed findings section."""
        return {
            "evidence_details": [
                {
                    "evidence_id": evidence.get("evidence_id"),
                    "rank": evidence.get("score_rank", evidence.get("rank")),
                    "relevance_score": evidence.get("relevance_score"),
                    "similarity_score": evidence.get("similarity_score"),
                    "source_document": evidence.get("source_path"),
                    "source_section": evidence.get("source_section"),
                    "text_preview": (evidence.get("text", "")[:200] + "...") if evidence.get("text") else "",
                    "score_components": evidence.get("score_components", {}),
                    "chunk_position": {
                        "start": evidence.get("chunk_start"),
                        "end": evidence.get("chunk_end")
                    }
                }
                for evidence in scored_evidence
            ]
        }
    
    def _compile_methodology_section(self, query_context: Dict[str, Any], 
                                   report_config: Dict[str, Any]) -> Dict[str, Any]:
        """Compile methodology section."""
        return {
            "query_processing": {
                "original_query": query_context.get("query", ""),
                "query_type": query_context.get("type", "standard"),
                "preprocessing": query_context.get("preprocessing", [])
            },
            "retrieval_method": {
                "similarity_threshold": report_config.get("similarity_threshold", 0.7),
                "top_k": report_config.get("top_k", 10),
                "embedding_model": report_config.get("embedding_model", "default")
            },
            "scoring_method": {
                "algorithm": report_config.get("scoring_method", "weighted"),
                "components": ["similarity", "position", "section", "length"],
                "aggregation": report_config.get("aggregation_method", "top_k_mean")
            }
        }
    
    def _compile_appendices(self, scored_evidence: List[Dict[str, Any]], 
                          report_config: Dict[str, Any]) -> Dict[str, Any]:
        """Compile appendices section."""
        appendices = {}
        
        if report_config.get("include_full_text", False):
            appendices["full_evidence_text"] = [
                {
                    "evidence_id": evidence.get("evidence_id"),
                    "full_text": evidence.get("text", "")
                }
                for evidence in scored_evidence[:10]  # Limit to top 10
            ]
        
        if report_config.get("include_statistics", True):
            scores = [evidence.get("relevance_score", 0) for evidence in scored_evidence]
            appendices["statistical_analysis"] = {
                "score_distribution": {
                    "mean": sum(scores) / len(scores) if scores else 0,
                    "min": min(scores) if scores else 0,
                    "max": max(scores) if scores else 0,
                    "count": len(scores)
                },
                "source_distribution": self._analyze_source_distribution(scored_evidence)
            }
        
        return appendices
    
    def _build_complete_lineage_trace(self, report_trace_id: str) -> Dict[str, Any]:
        """Build complete lineage trace information."""
        try:
            source_lineage = self.trace_manager.get_source_lineage(report_trace_id)
            
            # Group by processing stage
            stages = {}
            for item in source_lineage:
                stage = item.get("event_type", "unknown")
                if stage not in stages:
                    stages[stage] = []
                stages[stage].append(item)
            
            return {
                "total_traces": len(source_lineage),
                "processing_stages": list(stages.keys()),
                "stage_details": stages,
                "lineage_chain_length": len(source_lineage)
            }
        except Exception as e:
            from ingestion_engine.exception_telemetry import log_structured_exception
            log_structured_exception(
                type(e), e, e.__traceback__,
                context={
                    "report_trace_id": report_trace_id,
                    "trace_manager_available": hasattr(self, 'trace_manager')
                },
                component="report_compiler",
                operation="build_complete_lineage_trace"
            )
            return {"error": "Could not build complete lineage trace"}
    
    def _calculate_coverage_score(self, scored_evidence: List[Dict[str, Any]]) -> float:
        """Calculate coverage score based on source diversity."""
        if not scored_evidence:
            return 0.0
        
        unique_sources = set(evidence.get("source_path", "") for evidence in scored_evidence)
        unique_sections = set(evidence.get("source_section", "") for evidence in scored_evidence)
        
        # Coverage increases with source and section diversity
        source_diversity = len(unique_sources)
        section_diversity = len(unique_sections)
        
        # Normalize to [0, 1] range (assuming max of 10 sources and 10 sections is very good)
        coverage = (min(source_diversity, 10) / 10 + min(section_diversity, 10) / 10) / 2
        return coverage
    
    def _calculate_consistency_score(self, scored_evidence: List[Dict[str, Any]]) -> float:
        """Calculate consistency score based on score variance."""
        if not scored_evidence:
            return 0.0
        
        scores = [evidence.get("relevance_score", 0) for evidence in scored_evidence]
        if len(scores) < 2:
            return 1.0
        
        import numpy as np
        score_std = np.std(scores)
        # Lower standard deviation = higher consistency
        consistency = max(0.0, 1.0 - score_std)
        return consistency
    
    def _extract_key_findings(self, top_evidence: List[Dict[str, Any]]) -> List[str]:
        """Extract key findings from top evidence."""
        findings = []
        for evidence in top_evidence:
            text = evidence.get("text", "")
            if text:
                # Simplified key finding extraction
                sentences = text.split(". ")
                key_sentence = sentences[0] if sentences else text[:100]
                findings.append(key_sentence.strip() + "...")
        
        return findings
    
    def _generate_recommendation(self, aggregate_scores: Dict[str, Any]) -> str:
        """Generate recommendation based on aggregate scores."""
        score = aggregate_scores.get("aggregate_score", 0.0)
        confidence = aggregate_scores.get("confidence", 0.0)
        
        if score >= 0.8 and confidence >= 0.7:
            return "Strong evidence supports the query. High confidence in findings."
        elif score >= 0.6 and confidence >= 0.5:
            return "Moderate evidence supports the query. Reasonable confidence in findings."
        elif score >= 0.4:
            return "Limited evidence available. Consider additional sources or refined query."
        else:
            return "Insufficient relevant evidence found. Recommend query refinement or additional data sources."
    
    def _analyze_section_performance(self, section_scores: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze performance across different sections."""
        if not section_scores:
            return {}
        
        scores_by_section = {section: data["aggregate_score"] for section, data in section_scores.items()}
        
        return {
            "best_section": max(scores_by_section.items(), key=lambda x: x[1]),
            "worst_section": min(scores_by_section.items(), key=lambda x: x[1]),
            "score_range": max(scores_by_section.values()) - min(scores_by_section.values()),
            "average_score": sum(scores_by_section.values()) / len(scores_by_section)
        }
    
    def _generate_section_recommendations(self, section_scores: Dict[str, Dict[str, Any]]) -> List[str]:
        """Generate recommendations based on section analysis."""
        recommendations = []
        
        if not section_scores:
            return ["No section data available for analysis."]
        
        best_section = max(section_scores.items(), key=lambda x: x[1]["aggregate_score"])
        worst_section = min(section_scores.items(), key=lambda x: x[1]["aggregate_score"])
        
        recommendations.append(f"Focus on '{best_section[0]}' section for strongest evidence (score: {best_section[1]['aggregate_score']:.3f})")
        
        if worst_section[1]["aggregate_score"] < 0.3:
            recommendations.append(f"Consider excluding '{worst_section[0]}' section due to low relevance (score: {worst_section[1]['aggregate_score']:.3f})")
        
        return recommendations
    
    def _build_lineage_summary(self, source_lineage: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Build summary of lineage information."""
        if not source_lineage:
            return {}
        
        # Count by stage
        stage_counts = {}
        for item in source_lineage:
            stage = item.get("event_type", "unknown")
            stage_counts[stage] = stage_counts.get(stage, 0) + 1
        
        return {
            "total_processing_steps": len(source_lineage),
            "processing_stages": stage_counts,
            "earliest_timestamp": min(item.get("timestamp", "") for item in source_lineage),
            "latest_timestamp": max(item.get("timestamp", "") for item in source_lineage),
            "source_documents": list(set(item.get("source_document", "") for item in source_lineage if item.get("source_document")))
        }
    
    def _analyze_source_distribution(self, scored_evidence: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze distribution of evidence across sources."""
        source_counts = {}
        section_counts = {}
        
        for evidence in scored_evidence:
            source = evidence.get("source_path", "Unknown")
            section = evidence.get("source_section", "Unknown")
            
            source_counts[source] = source_counts.get(source, 0) + 1
            section_counts[section] = section_counts.get(section, 0) + 1
        
        return {
            "sources": source_counts,
            "sections": section_counts,
            "unique_source_count": len(source_counts),
            "unique_section_count": len(section_counts)
        }