#!/usr/bin/env python3
"""
Test script for the refactored causal graph implementation.
"""

import sys
import os
sys.path.insert(0, os.path.abspath('.'))

from causal_detection.causal_graph import (
    CausalGraph, CausalNode, CausalEdge, CausalRelationType
)

def test_basic_functionality():
    """Test basic graph functionality."""
    print("=== Testing Basic Functionality ===")
    
    # Create graph
    graph = CausalGraph()
    print("✓ Graph created")
    
    # Create nodes
    node1 = CausalNode(
        id="investment",
        text="increased government investment in technology",
        entity_type="policy",
        confidence=0.9,
        attributes={"sector": "technology", "amount": "high"},
        cpt={"high": 0.3, "medium": 0.5, "low": 0.2}
    )
    
    node2 = CausalNode(
        id="tech_development", 
        text="accelerated technological development",
        entity_type="outcome",
        confidence=0.85,
        attributes={"innovation_rate": "high"}
    )
    
    # Add nodes
    graph.add_node(node1)
    graph.add_node(node2)
    print("✓ Nodes added")
    
    # Test node retrieval
    retrieved_node = graph.get_node("investment")
    assert retrieved_node is not None
    assert retrieved_node.text == "increased government investment in technology"
    print("✓ Node retrieval works")
    
    # Create and add edge
    edge = CausalEdge(
        source="investment",
        target="tech_development",
        relation_type=CausalRelationType.DIRECT_CAUSE,
        confidence=0.9,
        evidence_spans=[(10, 45)],
        linguistic_patterns=["X led to Y"],
        evidence_text="The increased investment led to rapid technological advancement",
        context="Government policy analysis section discussing innovation outcomes",
        metadata_llm={"certainty": "high", "modality": "strong_causal"},
        strength=0.85
    )
    
    edge_key = graph.add_edge(edge, "policy_to_tech")
    print("✓ Edge added")
    
    # Test edge retrieval
    retrieved_edge = graph.get_edge("investment", "tech_development", "policy_to_tech")
    assert retrieved_edge is not None
    assert retrieved_edge.evidence_text == "The increased investment led to rapid technological advancement"
    print("✓ Edge retrieval works")
    
    # Test graph statistics
    assert graph.graph.number_of_nodes() == 2
    assert graph.graph.number_of_edges() == 1
    print("✓ Graph statistics correct")

def test_advanced_functionality():
    """Test advanced causal analysis functionality."""
    print("\n=== Testing Advanced Functionality ===")
    
    # Create a more complex graph
    graph = CausalGraph()
    
    # Add nodes
    nodes = [
        CausalNode("A", "Policy intervention", "policy", 0.9),
        CausalNode("B", "Technology development", "process", 0.8),
        CausalNode("C", "Market expansion", "outcome", 0.85),
        CausalNode("D", "Economic growth", "outcome", 0.7)
    ]
    
    for node in nodes:
        graph.add_node(node)
    
    # Add edges to create a chain: A -> B -> C -> D
    edges = [
        CausalEdge("A", "B", CausalRelationType.DIRECT_CAUSE, 0.9),
        CausalEdge("B", "C", CausalRelationType.ENABLING_CONDITION, 0.8),
        CausalEdge("C", "D", CausalRelationType.DIRECT_CAUSE, 0.7)
    ]
    
    for i, edge in enumerate(edges):
        graph.add_edge(edge, f"edge_{i}")
    
    print("✓ Complex graph created")
    
    # Test causal chains
    chains = graph.get_causal_chains(min_length=2)
    assert len(chains) > 0
    print(f"✓ Found {len(chains)} causal chains")
    
    # Test from specific starting node
    chains_from_a = graph.get_causal_chains(min_length=2, start_node="A")
    assert len(chains_from_a) > 0
    print(f"✓ Found {len(chains_from_a)} chains starting from A")
    
    # Test root causes and terminal effects
    root_causes = graph.get_root_causes()
    terminal_effects = graph.get_terminal_effects()
    assert "A" in root_causes
    assert "D" in terminal_effects
    print("✓ Root causes and terminal effects identified")
    
    # Test mediators
    mediators = graph.find_mediators("A", "D")
    assert "B" in mediators or "C" in mediators
    print(f"✓ Found mediators: {mediators}")
    
    # Test interventions
    intervened_graph = graph.intervene({"B": "fixed_value"})
    assert intervened_graph.graph.number_of_nodes() == 4
    # Should have fewer edges (incoming edges to B removed)
    print("✓ Intervention simulation works")
    
    # Test natural language explanation
    path = ["A", "B", "C"]
    explanation = graph.explain_path(path)
    assert len(explanation) > 0
    print(f"✓ Path explanation: {explanation}")

def test_serialization():
    """Test serialization and deserialization."""
    print("\n=== Testing Serialization ===")
    
    # Create original graph
    graph = CausalGraph()
    
    node = CausalNode(
        id="test_node",
        text="test text",
        entity_type="test",
        confidence=0.8,
        attributes={"key": "value"},
        cpt={"state1": 0.3, "state2": 0.7}
    )
    graph.add_node(node)
    
    # Test serialization
    graph_dict = graph.to_dict()
    assert 'nodes' in graph_dict
    assert 'edges' in graph_dict
    assert 'metadata' in graph_dict
    print("✓ Serialization works")
    
    # Test deserialization
    reconstructed_graph = CausalGraph.from_dict(graph_dict)
    assert reconstructed_graph.graph.number_of_nodes() == 1
    
    reconstructed_node = reconstructed_graph.get_node("test_node")
    assert reconstructed_node is not None
    assert reconstructed_node.text == "test text"
    assert reconstructed_node.cpt == {"state1": 0.3, "state2": 0.7}
    print("✓ Deserialization works")

def test_node_edge_removal():
    """Test node and edge removal functionality."""
    print("\n=== Testing Node/Edge Removal ===")
    
    graph = CausalGraph()
    
    # Add nodes
    node1 = CausalNode("node1", "Node 1", "type1", 0.8)
    node2 = CausalNode("node2", "Node 2", "type2", 0.7)
    graph.add_node(node1)
    graph.add_node(node2)
    
    # Add edge
    edge = CausalEdge("node1", "node2", CausalRelationType.DIRECT_CAUSE, 0.9)
    graph.add_edge(edge, "test_edge")
    
    assert graph.graph.number_of_nodes() == 2
    assert graph.graph.number_of_edges() == 1
    
    # Remove edge
    graph.remove_edge("node1", "node2", "test_edge")
    assert graph.graph.number_of_edges() == 0
    print("✓ Edge removal works")
    
    # Remove node
    graph.remove_node("node1")
    assert graph.graph.number_of_nodes() == 1
    assert graph.get_node("node1") is None
    print("✓ Node removal works")

def run_all_tests():
    """Run all tests."""
    print("Starting Refactored Causal Graph Tests...\n")
    
    try:
        test_basic_functionality()
        test_advanced_functionality()
        test_serialization()
        test_node_edge_removal()
        
        print("\n=== ALL TESTS PASSED ===")
        return True
        
    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)