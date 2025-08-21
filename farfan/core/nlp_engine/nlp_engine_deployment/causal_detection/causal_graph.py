"""
NetworkX-based directed graph implementation for representing causal relationships.
"""

import networkx as nx
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum


class CausalRelationType(Enum):
    """Types of causal relationships."""
    DIRECT_CAUSE = "direct_cause"
    ENABLING_CONDITION = "enabling_condition" 
    INHIBITING_CONDITION = "inhibiting_condition"
    TEMPORAL_SEQUENCE = "temporal_sequence"
    CORRELATION = "correlation"


@dataclass
class CausalNode:
    """Represents an entity/concept in the causal graph."""
    id: str
    text: str
    entity_type: str
    confidence: float
    attributes: Dict[str, Any]
    
    def __hash__(self):
        return hash(self.id)


@dataclass
class CausalEdge:
    """Represents a causal relationship between nodes."""
    source: str
    target: str
    relation_type: CausalRelationType
    confidence: float
    evidence_spans: List[Tuple[int, int]]  # Text spans supporting this relationship
    linguistic_patterns: List[str]
    
    def __hash__(self):
        return hash((self.source, self.target, self.relation_type))


class CausalGraph:
    """NetworkX-based directed graph for causal relationships."""
    
    def __init__(self):
        self.graph = nx.DiGraph()
        self._nodes: Dict[str, CausalNode] = {}
        self._edges: Dict[Tuple[str, str], CausalEdge] = {}
        
    def add_node(self, node: CausalNode) -> None:
        """Add a causal node to the graph."""
        self._nodes[node.id] = node
        self.graph.add_node(
            node.id,
            text=node.text,
            entity_type=node.entity_type,
            confidence=node.confidence,
            attributes=node.attributes
        )
    
    def add_edge(self, edge: CausalEdge) -> None:
        """Add a causal relationship edge to the graph."""
        if edge.source not in self._nodes or edge.target not in self._nodes:
            raise ValueError("Source and target nodes must exist before adding edge")
            
        key = (edge.source, edge.target)
        self._edges[key] = edge
        self.graph.add_edge(
            edge.source,
            edge.target,
            relation_type=edge.relation_type,
            confidence=edge.confidence,
            evidence_spans=edge.evidence_spans,
            linguistic_patterns=edge.linguistic_patterns
        )
    
    def get_node(self, node_id: str) -> Optional[CausalNode]:
        """Retrieve a node by ID."""
        return self._nodes.get(node_id)
    
    def get_edge(self, source: str, target: str) -> Optional[CausalEdge]:
        """Retrieve an edge by source and target nodes."""
        return self._edges.get((source, target))
    
    def get_causal_chains(self, min_length: int = 2) -> List[List[str]]:
        """Extract causal chains (paths) from the graph."""
        chains = []
        for source in self.graph.nodes():
            for target in self.graph.nodes():
                if source != target:
                    try:
                        paths = list(nx.all_simple_paths(
                            self.graph, source, target, cutoff=10
                        ))
                        chains.extend([path for path in paths if len(path) >= min_length])
                    except nx.NetworkXNoPath:
                        continue
        return chains
    
    def get_root_causes(self) -> List[str]:
        """Identify root cause nodes (nodes with no incoming edges)."""
        return [node for node in self.graph.nodes() if self.graph.in_degree(node) == 0]
    
    def get_terminal_effects(self) -> List[str]:
        """Identify terminal effect nodes (nodes with no outgoing edges)."""
        return [node for node in self.graph.nodes() if self.graph.out_degree(node) == 0]
    
    def get_strongly_connected_components(self) -> List[List[str]]:
        """Identify circular causal relationships."""
        return list(nx.strongly_connected_components(self.graph))
    
    def calculate_centrality_measures(self) -> Dict[str, Dict[str, float]]:
        """Calculate various centrality measures for nodes."""
        centrality = {}
        centrality['betweenness'] = nx.betweenness_centrality(self.graph)
        centrality['closeness'] = nx.closeness_centrality(self.graph)
        centrality['pagerank'] = nx.pagerank(self.graph)
        centrality['in_degree'] = dict(self.graph.in_degree())
        centrality['out_degree'] = dict(self.graph.out_degree())
        
        return centrality
    
    def filter_by_confidence(self, min_confidence: float) -> 'CausalGraph':
        """Create a filtered graph containing only high-confidence relationships."""
        filtered_graph = CausalGraph()
        
        # Add all nodes
        for node in self._nodes.values():
            if node.confidence >= min_confidence:
                filtered_graph.add_node(node)
        
        # Add edges with sufficient confidence
        for edge in self._edges.values():
            if (edge.confidence >= min_confidence and 
                edge.source in filtered_graph._nodes and 
                edge.target in filtered_graph._nodes):
                filtered_graph.add_edge(edge)
                
        return filtered_graph
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert graph to dictionary representation."""
        return {
            'nodes': [
                {
                    'id': node.id,
                    'text': node.text,
                    'entity_type': node.entity_type,
                    'confidence': node.confidence,
                    'attributes': node.attributes
                }
                for node in self._nodes.values()
            ],
            'edges': [
                {
                    'source': edge.source,
                    'target': edge.target,
                    'relation_type': edge.relation_type.value,
                    'confidence': edge.confidence,
                    'evidence_spans': edge.evidence_spans,
                    'linguistic_patterns': edge.linguistic_patterns
                }
                for edge in self._edges.values()
            ]
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CausalGraph':
        """Create graph from dictionary representation."""
        graph = cls()
        
        # Add nodes
        for node_data in data['nodes']:
            node = CausalNode(
                id=node_data['id'],
                text=node_data['text'],
                entity_type=node_data['entity_type'],
                confidence=node_data['confidence'],
                attributes=node_data['attributes']
            )
            graph.add_node(node)
        
        # Add edges
        for edge_data in data['edges']:
            edge = CausalEdge(
                source=edge_data['source'],
                target=edge_data['target'],
                relation_type=CausalRelationType(edge_data['relation_type']),
                confidence=edge_data['confidence'],
                evidence_spans=edge_data['evidence_spans'],
                linguistic_patterns=edge_data['linguistic_patterns']
            )
            graph.add_edge(edge)
            
        return graph