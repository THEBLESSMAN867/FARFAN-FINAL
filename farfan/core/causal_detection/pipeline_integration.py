"""
Integration component for incorporating causal analysis into NLP processing pipelines.
"""

import json
import hashlib
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime

from .causal_graph import CausalGraph
from .pattern_matcher import CausalPatternMatcher
from .theory_validator import TheoryOfChangeValidator, ValidationFinding


@dataclass
class TextChunk:
    """Represents a chunk of text for processing."""
    id: str
    text: str
    metadata: Dict[str, Any]
    embeddings: Optional[List[float]] = None


@dataclass
class CausalAnalysisResult:
    """Results of causal analysis for a text chunk."""
    chunk_id: str
    causal_graph: Dict[str, Any]  # Serialized graph
    validation_findings: List[Dict[str, Any]]
    confidence_scores: Dict[str, float]
    processing_metadata: Dict[str, Any]
    timestamp: str


class CausalAnalysisPipeline:
    """Integrates causal analysis into NLP processing pipeline."""
    
    def __init__(self, 
                 spacy_model: str = "en_core_web_sm",
                 theory_of_change_path: Optional[str] = None):
        self.pattern_matcher = CausalPatternMatcher(spacy_model)
        self.theory_validator = TheoryOfChangeValidator()
        
        if theory_of_change_path:
            self.theory_validator.load_theory_from_file(theory_of_change_path)
        
        self.results_cache: Dict[str, CausalAnalysisResult] = {}
    
    def process_text_chunk(self, chunk: TextChunk) -> CausalAnalysisResult:
        """Process a single text chunk for causal relationships."""
        # Check cache first
        cache_key = self._generate_cache_key(chunk)
        if cache_key in self.results_cache:
            return self.results_cache[cache_key]
        
        # Extract entities and relationships
        entities = self.pattern_matcher.extract_entities(chunk.text)
        relationships = self.pattern_matcher.detect_causal_relationships(chunk.text, entities)
        
        # Build causal graph
        causal_graph = CausalGraph()
        for entity in entities:
            causal_graph.add_node(entity)
        for relationship in relationships:
            causal_graph.add_edge(relationship)
        
        # Validate against theory of change
        validation_findings = []
        if self.theory_validator.theory_steps:
            validation_findings = self.theory_validator.validate_causal_graph(causal_graph)
        
        # Calculate confidence scores
        confidence_scores = self._calculate_confidence_scores(causal_graph, validation_findings)
        
        # Create analysis result
        result = CausalAnalysisResult(
            chunk_id=chunk.id,
            causal_graph=causal_graph.to_dict(),
            validation_findings=[self._serialize_finding(f) for f in validation_findings],
            confidence_scores=confidence_scores,
            processing_metadata={
                'entities_count': len(entities),
                'relationships_count': len(relationships),
                'processing_time': datetime.now().isoformat(),
                'spacy_model': self.pattern_matcher.nlp.meta['name']
            },
            timestamp=datetime.now().isoformat()
        )
        
        # Cache result
        self.results_cache[cache_key] = result
        return result
    
    def process_batch(self, chunks: List[TextChunk]) -> List[CausalAnalysisResult]:
        """Process multiple text chunks in batch."""
        results = []
        for chunk in chunks:
            result = self.process_text_chunk(chunk)
            results.append(result)
        return results
    
    def merge_causal_graphs(self, results: List[CausalAnalysisResult]) -> CausalGraph:
        """Merge causal graphs from multiple text chunks."""
        merged_graph = CausalGraph()
        node_id_mapping = {}
        
        for result in results:
            graph_data = result.causal_graph
            chunk_graph = CausalGraph.from_dict(graph_data)
            
            # Add nodes with unique IDs
            for node_id in chunk_graph.graph.nodes():
                node = chunk_graph.get_node(node_id)
                if node:
                    # Create a unique merged ID
                    merged_id = f"{result.chunk_id}_{node_id}"
                    node_id_mapping[node_id] = merged_id
                    
                    # Create new node with merged ID
                    from dataclasses import replace
                    merged_node = replace(node, id=merged_id)
                    merged_graph.add_node(merged_node)
            
            # Add edges with updated node IDs
            for u, v, key, edge_data in chunk_graph.graph.edges(data=True, keys=True):
                edge = edge_data.get('edge_obj')
                if edge:
                    new_source = node_id_mapping.get(edge.source, edge.source) 
                    new_target = node_id_mapping.get(edge.target, edge.target)
                    
                    if merged_graph.graph.has_node(new_source) and merged_graph.graph.has_node(new_target):
                        # Create new edge with updated node references
                        from dataclasses import replace
                        merged_edge = replace(edge, source=new_source, target=new_target)
                        merged_graph.add_edge(merged_edge, key)
        
        return merged_graph
    
    def score_evidence_relevance(self, 
                                query: str, 
                                results: List[CausalAnalysisResult],
                                embeddings_scorer: Optional[Any] = None) -> List[Tuple[str, float]]:
        """Score causal analysis results for evidence relevance."""
        scores = []
        
        for result in results:
            base_score = 0.0
            
            # Score based on causal graph relevance
            graph = CausalGraph.from_dict(result.causal_graph)
            graph_score = self._score_graph_relevance(query, graph)
            base_score += graph_score * 0.4
            
            # Score based on validation findings
            validation_score = self._score_validation_relevance(query, result.validation_findings)
            base_score += validation_score * 0.3
            
            # Score based on confidence scores
            confidence_score = result.confidence_scores.get('overall', 0.0)
            base_score += confidence_score * 0.3
            
            # Use embeddings if available
            if embeddings_scorer and hasattr(result, 'embeddings'):
                embedding_score = embeddings_scorer.calculate_similarity(query, result.embeddings)
                base_score = base_score * 0.7 + embedding_score * 0.3
            
            scores.append((result.chunk_id, base_score))
        
        return sorted(scores, key=lambda x: x[1], reverse=True)
    
    def get_causal_insights(self, results: List[CausalAnalysisResult]) -> Dict[str, Any]:
        """Extract high-level causal insights from analysis results."""
        merged_graph = self.merge_causal_graphs(results)
        
        # Calculate centrality measures
        centrality = merged_graph.calculate_centrality_measures()
        
        # Identify key causal factors
        root_causes = merged_graph.get_root_causes()
        terminal_effects = merged_graph.get_terminal_effects()
        
        # Analyze validation patterns
        all_findings = []
        for result in results:
            all_findings.extend(result.validation_findings)
        
        validation_summary = self._summarize_validation_findings(all_findings)
        
        return {
            'key_insights': {
                'most_influential_entities': self._get_top_entities_by_centrality(centrality, 5),
                'root_causes': [merged_graph.get_node(node_id).text for node_id in root_causes[:5]],
                'terminal_effects': [merged_graph.get_node(node_id).text for node_id in terminal_effects[:5]],
                'longest_causal_chains': self._get_longest_chains(merged_graph, 3)
            },
            'validation_summary': validation_summary,
            'graph_statistics': {
                'total_nodes': merged_graph.graph.number_of_nodes(),
                'total_edges': merged_graph.graph.number_of_edges(),
                'connected_components': len(list(merged_graph.graph.weakly_connected_components())),
                'average_confidence': self._calculate_average_confidence(results)
            }
        }
    
    def _generate_cache_key(self, chunk: TextChunk) -> str:
        """Generate cache key for a text chunk."""
        content = f"{chunk.text}{json.dumps(chunk.metadata, sort_keys=True)}"
        return hashlib.sha256(content.encode()).hexdigest()
    
    def _serialize_finding(self, finding: ValidationFinding) -> Dict[str, Any]:
        """Serialize validation finding to dictionary."""
        return {
            'result': finding.result.value,
            'confidence': finding.confidence,
            'explanation': finding.explanation,
            'expected_step_id': finding.expected_step.id if finding.expected_step else None,
            'detected_chain': finding.detected_chain,
            'evidence_spans': finding.evidence_spans
        }
    
    def _calculate_confidence_scores(self, 
                                   graph: CausalGraph, 
                                   findings: List[ValidationFinding]) -> Dict[str, float]:
        """Calculate various confidence scores for the analysis."""
        scores = {}
        
        # Node confidence (average of all nodes)
        nodes = [graph.get_node(node_id) for node_id in graph.graph.nodes()]
        nodes = [n for n in nodes if n is not None]
        if nodes:
            node_confidences = [node.confidence for node in nodes]
            scores['nodes_avg'] = sum(node_confidences) / len(node_confidences)
        else:
            scores['nodes_avg'] = 0.0
        
        # Edge confidence (average of all edges)
        edges = []
        for u, v, key, edge_data in graph.graph.edges(data=True, keys=True):
            edge = edge_data.get('edge_obj')
            if edge:
                edges.append(edge)
        if edges:
            edge_confidences = [edge.confidence for edge in edges]
            scores['edges_avg'] = sum(edge_confidences) / len(edge_confidences)
        else:
            scores['edges_avg'] = 0.0
        
        # Validation confidence (average of consistent findings)
        consistent_findings = [f for f in findings if f.confidence > 0.5]
        if consistent_findings:
            scores['validation_avg'] = sum(f.confidence for f in consistent_findings) / len(consistent_findings)
        else:
            scores['validation_avg'] = 0.0
        
        # Overall confidence (weighted average)
        scores['overall'] = (
            scores['nodes_avg'] * 0.3 + 
            scores['edges_avg'] * 0.4 + 
            scores['validation_avg'] * 0.3
        )
        
        return scores
    
    def _score_graph_relevance(self, query: str, graph: CausalGraph) -> float:
        """Score causal graph relevance to query."""
        query_words = set(query.lower().split())
        total_score = 0.0
        
        for node_id in graph.graph.nodes():
            node = graph.get_node(node_id)
            if node:
                node_words = set(node.text.lower().split())
                overlap = len(query_words & node_words)
                if overlap > 0:
                    total_score += overlap * node.confidence
        
        return min(total_score / len(query_words) if query_words else 0.0, 1.0)
    
    def _score_validation_relevance(self, query: str, findings: List[Dict[str, Any]]) -> float:
        """Score validation findings relevance to query."""
        query_words = set(query.lower().split())
        total_score = 0.0
        
        for finding in findings:
            explanation_words = set(finding['explanation'].lower().split())
            overlap = len(query_words & explanation_words)
            if overlap > 0:
                total_score += overlap * finding['confidence']
        
        return min(total_score / len(query_words) if query_words else 0.0, 1.0)
    
    def _get_top_entities_by_centrality(self, centrality: Dict[str, Dict[str, float]], top_k: int) -> List[str]:
        """Get top entities by combined centrality measures."""
        entity_scores = {}
        
        for measure, scores in centrality.items():
            for entity, score in scores.items():
                if entity not in entity_scores:
                    entity_scores[entity] = 0.0
                entity_scores[entity] += score
        
        sorted_entities = sorted(entity_scores.items(), key=lambda x: x[1], reverse=True)
        return [entity for entity, _ in sorted_entities[:top_k]]
    
    def _get_longest_chains(self, graph: CausalGraph, top_k: int) -> List[List[str]]:
        """Get the longest causal chains from the graph."""
        chains = graph.get_causal_chains()
        sorted_chains = sorted(chains, key=len, reverse=True)
        
        return [[graph.get_node(node_id).text for node_id in chain] 
                for chain in sorted_chains[:top_k]]
    
    def _calculate_average_confidence(self, results: List[CausalAnalysisResult]) -> float:
        """Calculate average confidence across all results."""
        if not results:
            return 0.0
        
        total_confidence = sum(result.confidence_scores.get('overall', 0.0) for result in results)
        return total_confidence / len(results)
    
    def _summarize_validation_findings(self, findings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize validation findings across all results."""
        if not findings:
            return {'status': 'no_validation_performed'}
        
        result_counts = {}
        for finding in findings:
            result_type = finding['result']
            result_counts[result_type] = result_counts.get(result_type, 0) + 1
        
        return {
            'total_findings': len(findings),
            'result_distribution': result_counts,
            'average_confidence': sum(f['confidence'] for f in findings) / len(findings)
        }