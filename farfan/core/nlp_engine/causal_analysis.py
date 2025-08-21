"""
Causal Analysis Module for extracting and mapping causal relationships from text.
"""

import re
import math
from typing import List, Dict, Tuple, Any, Set
from collections import defaultdict, Counter
from dataclasses import dataclass

try:
    import networkx as nx
except ImportError:
    print("NetworkX not available. Install with: pip install networkx")
    nx = None

try:
    import numpy as np
except ImportError:
    print("NumPy not available. Using Python math instead.")
    np = None


@dataclass
class CausalRelation:
    """Represents a causal relationship between two concepts."""
    cause: str
    effect: str
    confidence: float
    context: str
    supporting_phrases: List[str]


@dataclass
class CausalChain:
    """Represents a chain of causal relationships."""
    relations: List[CausalRelation]
    overall_confidence: float
    key_concepts: List[str]


class TextRankExtractor:
    """TextRank algorithm implementation for keyword extraction."""
    
    def __init__(self, window_size: int = 4, damping_factor: float = 0.85, iterations: int = 30):
        self.window_size = window_size
        self.damping_factor = damping_factor
        self.iterations = iterations
    
    def extract_keywords(self, text: str, top_k: int = 10) -> List[Tuple[str, float]]:
        """Extract keywords using TextRank algorithm."""
        # Simple tokenization and preprocessing
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        if len(words) < 2:
            return []
        
        # Build co-occurrence graph
        if nx is None:
            # Fallback to simple frequency-based scoring
            word_counts = Counter(words)
            sorted_keywords = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)
            return [(word, float(count)) for word, count in sorted_keywords[:top_k]]
            
        graph = nx.Graph()
        word_set = set(words)
        
        # Add nodes
        for word in word_set:
            graph.add_node(word)
        
        # Add edges based on co-occurrence within window
        for i in range(len(words)):
            for j in range(i + 1, min(i + self.window_size + 1, len(words))):
                if words[i] != words[j]:
                    if graph.has_edge(words[i], words[j]):
                        graph[words[i]][words[j]]['weight'] += 1
                    else:
                        graph.add_edge(words[i], words[j], weight=1)
        
        if len(graph.nodes()) == 0:
            return []
        
        # Run PageRank
        try:
            scores = nx.pagerank(graph, alpha=self.damping_factor, max_iter=self.iterations)
            sorted_keywords = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            return sorted_keywords[:top_k]
        except Exception as e:
            from ingestion_engine.exception_telemetry import log_structured_exception
            log_structured_exception(
                type(e), e, e.__traceback__,
                context={
                    "word_set_size": len(word_set),
                    "top_k": top_k,
                    "graph_nodes": graph.number_of_nodes() if 'graph' in locals() else 0,
                    "graph_edges": graph.number_of_edges() if 'graph' in locals() else 0
                },
                component="textrank_extractor",
                operation="extract_keywords"
            )
            return [(word, 1.0) for word in list(word_set)[:top_k]]


class RAKEExtractor:
    """RAKE (Rapid Automatic Keyword Extraction) algorithm implementation."""
    
    def __init__(self):
        self.stop_words = set([
            'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from',
            'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the',
            'to', 'was', 'will', 'with', 'would', 'could', 'should', 'may',
            'might', 'can', 'must', 'shall', 'this', 'these', 'those', 'they',
            'them', 'their', 'we', 'our', 'you', 'your', 'i', 'me', 'my'
        ])
        self.delimiters = re.compile(r'[^\w\s]')
    
    def extract_keywords(self, text: str, top_k: int = 10) -> List[Tuple[str, float]]:
        """Extract keywords using RAKE algorithm."""
        # Split text into candidate phrases
        text = self.delimiters.sub(' ', text.lower())
        phrases = []
        current_phrase = []
        
        for word in text.split():
            if word in self.stop_words:
                if current_phrase:
                    phrases.append(' '.join(current_phrase))
                    current_phrase = []
            else:
                current_phrase.append(word)
        
        if current_phrase:
            phrases.append(' '.join(current_phrase))
        
        # Calculate word scores
        word_freq = Counter()
        word_degree = Counter()
        
        for phrase in phrases:
            words = phrase.split()
            for word in words:
                word_freq[word] += 1
                word_degree[word] += len(words) - 1
        
        # Calculate phrase scores
        phrase_scores = []
        for phrase in phrases:
            words = phrase.split()
            if len(words) == 1:
                score = word_freq[words[0]]
            else:
                score = sum((word_degree[word] + word_freq[word]) / word_freq[word] for word in words)
            phrase_scores.append((phrase, score))
        
        # Sort and return top k
        phrase_scores.sort(key=lambda x: x[1], reverse=True)
        return phrase_scores[:top_k]


class CausalPatternDetector:
    """Detects causal patterns in text using rule-based and statistical approaches."""
    
    def __init__(self):
        # Causal connectives and patterns
        self.causal_connectives = [
            r'\bcause[sd]?\b', r'\bbecause\b', r'\bdue to\b', r'\bowing to\b',
            r'\bresult[sd]? in\b', r'\bresult[sd]? from\b', r'\blead[s]? to\b',
            r'\bbring[s]? about\b', r'\btrigger[sd]?\b', r'\bproduce[sd]?\b',
            r'\bgenerate[sd]?\b', r'\bcreate[sd]?\b', r'\binduced?\b',
            r'\bconsequently\b', r'\btherefore\b', r'\bthus\b', r'\bhence\b',
            r'\bso\b', r'\bthen\b', r'\bif.*then\b', r'\bwhen.*then\b'
        ]
        
        # Compile patterns for efficiency
        self.causal_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.causal_connectives]
    
    def detect_causal_relations(self, text: str, key_phrases: List[str]) -> List[CausalRelation]:
        """Detect causal relationships in text."""
        relations = []
        sentences = re.split(r'[.!?]+', text)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 10:
                continue
                
            # Check for causal patterns
            for pattern in self.causal_patterns:
                matches = list(pattern.finditer(sentence))
                if matches:
                    relations.extend(self._extract_relations_from_sentence(
                        sentence, matches, key_phrases
                    ))
        
        return relations
    
    def _extract_relations_from_sentence(self, sentence: str, matches: List, key_phrases: List[str]) -> List[CausalRelation]:
        """Extract causal relations from a sentence with detected patterns."""
        relations = []
        
        for match in matches:
            # Simple heuristic: look for key phrases before and after the causal connective
            connective_pos = match.start()
            before_text = sentence[:connective_pos].strip()
            after_text = sentence[connective_pos + len(match.group()):].strip()
            
            # Find key phrases in before and after text
            cause_phrases = [phrase for phrase in key_phrases if phrase.lower() in before_text.lower()]
            effect_phrases = [phrase for phrase in key_phrases if phrase.lower() in after_text.lower()]
            
            # Create relations
            for cause_phrase in cause_phrases:
                for effect_phrase in effect_phrases:
                    if cause_phrase != effect_phrase:
                        confidence = self._calculate_confidence(sentence, cause_phrase, effect_phrase, match.group())
                        relations.append(CausalRelation(
                            cause=cause_phrase,
                            effect=effect_phrase,
                            confidence=confidence,
                            context=sentence,
                            supporting_phrases=[match.group()]
                        ))
        
        return relations
    
    def _calculate_confidence(self, sentence: str, cause: str, effect: str, connective: str) -> float:
        """Calculate confidence score for a causal relation."""
        base_confidence = 0.5
        
        # Boost confidence based on connective strength
        strong_connectives = ['because', 'cause', 'result in', 'lead to', 'due to']
        if any(conn in connective.lower() for conn in strong_connectives):
            base_confidence += 0.2
        
        # Boost if phrases are close to connective
        cause_distance = abs(sentence.lower().find(cause.lower()) - sentence.lower().find(connective.lower()))
        effect_distance = abs(sentence.lower().find(effect.lower()) - sentence.lower().find(connective.lower()))
        
        if cause_distance < 50:
            base_confidence += 0.1
        if effect_distance < 50:
            base_confidence += 0.1
        
        return min(1.0, base_confidence)


class KnowledgeGraphBuilder:
    """Builds knowledge graphs using NetworkX from causal relationships."""
    
    def __init__(self):
        self.graph = nx.DiGraph() if nx is not None else None
    
    def build_graph(self, relations: List[CausalRelation]):
        """Build a directed graph from causal relations."""
        if nx is None:
            print("NetworkX not available. Graph functionality limited.")
            return None
            
        self.graph.clear()
        
        # Add nodes and edges
        for relation in relations:
            self.graph.add_node(relation.cause, type='concept')
            self.graph.add_node(relation.effect, type='concept')
            
            # Add edge with attributes
            self.graph.add_edge(
                relation.cause,
                relation.effect,
                confidence=relation.confidence,
                context=relation.context,
                supporting_phrases=relation.supporting_phrases
            )
        
        return self.graph
    
    def get_causal_chains(self, max_length: int = 5) -> List[CausalChain]:
        """Extract causal chains from the knowledge graph."""
        chains = []
        
        if nx is None or not self.graph:
            return chains
        
        # Find all simple paths up to max_length
        for source in self.graph.nodes():
            for target in self.graph.nodes():
                if source != target:
                    try:
                        paths = list(nx.all_simple_paths(
                            self.graph, source, target, cutoff=max_length-1
                        ))
                        
                        for path in paths:
                            if len(path) > 1:
                                chain_relations = []
                                total_confidence = 1.0
                                
                                for i in range(len(path) - 1):
                                    edge_data = self.graph[path[i]][path[i+1]]
                                    confidence = edge_data.get('confidence', 0.5)
                                    total_confidence *= confidence
                                    
                                    chain_relations.append(CausalRelation(
                                        cause=path[i],
                                        effect=path[i+1],
                                        confidence=confidence,
                                        context=edge_data.get('context', ''),
                                        supporting_phrases=edge_data.get('supporting_phrases', [])
                                    ))
                                
                                chains.append(CausalChain(
                                    relations=chain_relations,
                                    overall_confidence=total_confidence,
                                    key_concepts=path
                                ))
                    except Exception as e:
                        from ingestion_engine.exception_telemetry import log_structured_exception
                        log_structured_exception(
                            type(e), e, e.__traceback__,
                            context={
                                "source_concept": source,
                                "target_concept": target,
                                "path": path if 'path' in locals() else None,
                                "graph_nodes": self.graph.number_of_nodes(),
                                "graph_edges": self.graph.number_of_edges()
                            },
                            component="causal_graph",
                            operation="build_causal_chain"
                        )
                        continue
        
        # Sort chains by confidence
        chains.sort(key=lambda x: x.overall_confidence, reverse=True)
        return chains
    
    def get_influential_concepts(self, top_k: int = 10) -> List[Tuple[str, float]]:
        """Get most influential concepts based on centrality measures."""
        if nx is None or not self.graph or len(self.graph.nodes()) == 0:
            return []
        
        try:
            # Calculate various centrality measures
            in_degree = dict(self.graph.in_degree())
            out_degree = dict(self.graph.out_degree())
            betweenness = nx.betweenness_centrality(self.graph)
            
            # Combine measures
            influence_scores = {}
            for node in self.graph.nodes():
                score = (
                    in_degree.get(node, 0) * 0.3 +
                    out_degree.get(node, 0) * 0.4 +
                    betweenness.get(node, 0) * 0.3
                )
                influence_scores[node] = score
            
            sorted_concepts = sorted(influence_scores.items(), key=lambda x: x[1], reverse=True)
            return sorted_concepts[:top_k]
        except Exception as e:
            from ingestion_engine.exception_telemetry import log_structured_exception
            log_structured_exception(
                type(e), e, e.__traceback__,
                context={
                    "graph_nodes": self.graph.number_of_nodes(),
                    "graph_edges": self.graph.number_of_edges(),
                    "top_k": top_k,
                    "nx_available": nx is not None
                },
                component="causal_graph",
                operation="get_influential_concepts"
            )
            return [(node, 1.0) for node in list(self.graph.nodes())[:top_k]]


class CausalAnalysisModule:
    """Main causal analysis module that orchestrates all components."""
    
    def __init__(self):
        self.textrank_extractor = TextRankExtractor()
        self.rake_extractor = RAKEExtractor()
        self.pattern_detector = CausalPatternDetector()
        self.graph_builder = KnowledgeGraphBuilder()
    
    def analyze_text(self, text: str, top_phrases: int = 15, max_chain_length: int = 5) -> Dict[str, Any]:
        """
        Perform comprehensive causal analysis on input text.
        
        Args:
            text: Input text to analyze
            top_phrases: Number of top key phrases to extract
            max_chain_length: Maximum length of causal chains to extract
            
        Returns:
            Dictionary containing analysis results
        """
        # Extract key phrases using both TextRank and RAKE
        textrank_phrases = self.textrank_extractor.extract_keywords(text, top_phrases)
        rake_phrases = self.rake_extractor.extract_keywords(text, top_phrases)
        
        # Combine and deduplicate key phrases
        all_phrases = {}
        for phrase, score in textrank_phrases:
            all_phrases[phrase] = score
        
        for phrase, score in rake_phrases:
            if phrase in all_phrases:
                all_phrases[phrase] = max(all_phrases[phrase], score)
            else:
                all_phrases[phrase] = score
        
        # Get top combined phrases
        key_phrases = [phrase for phrase, _ in sorted(all_phrases.items(), key=lambda x: x[1], reverse=True)[:top_phrases]]
        
        # Detect causal relations
        causal_relations = self.pattern_detector.detect_causal_relations(text, key_phrases)
        
        # Build knowledge graph
        knowledge_graph = self.graph_builder.build_graph(causal_relations)
        
        # Extract causal chains
        causal_chains = self.graph_builder.get_causal_chains(max_chain_length)
        
        # Get influential concepts
        influential_concepts = self.graph_builder.get_influential_concepts()
        
        # Calculate graph metrics
        graph_metrics = {
            'num_nodes': 0,
            'num_edges': 0,
            'density': 0,
            'is_connected': False
        }
        
        if knowledge_graph is not None:
            graph_metrics = {
                'num_nodes': knowledge_graph.number_of_nodes(),
                'num_edges': knowledge_graph.number_of_edges(),
                'density': nx.density(knowledge_graph) if nx is not None and knowledge_graph.number_of_nodes() > 0 else 0,
                'is_connected': nx.is_weakly_connected(knowledge_graph) if nx is not None and knowledge_graph.number_of_nodes() > 0 else False
            }

        return {
            'key_phrases': {
                'textrank': textrank_phrases,
                'rake': rake_phrases,
                'combined': [(phrase, all_phrases[phrase]) for phrase in key_phrases]
            },
            'causal_relations': [
                {
                    'cause': rel.cause,
                    'effect': rel.effect,
                    'confidence': rel.confidence,
                    'context': rel.context,
                    'supporting_phrases': rel.supporting_phrases
                }
                for rel in causal_relations
            ],
            'causal_chains': [
                {
                    'relations': [
                        {
                            'cause': rel.cause,
                            'effect': rel.effect,
                            'confidence': rel.confidence
                        }
                        for rel in chain.relations
                    ],
                    'overall_confidence': chain.overall_confidence,
                    'key_concepts': chain.key_concepts
                }
                for chain in causal_chains
            ],
            'influential_concepts': influential_concepts,
            'graph_metrics': graph_metrics
        }
    
    def get_causal_evidence(self, cause: str, effect: str, text: str) -> Dict[str, Any]:
        """
        Extract evidence for a specific causal relationship.
        
        Args:
            cause: The potential cause
            effect: The potential effect
            text: Text to search for evidence
            
        Returns:
            Evidence analysis results
        """
        analysis = self.analyze_text(text)
        
        # Find direct relations
        direct_relations = []
        for rel in analysis['causal_relations']:
            if rel['cause'].lower() == cause.lower() and rel['effect'].lower() == effect.lower():
                direct_relations.append(rel)
        
        # Find indirect relations through chains
        indirect_paths = []
        for chain in analysis['causal_chains']:
            concepts = [c.lower() for c in chain['key_concepts']]
            if cause.lower() in concepts and effect.lower() in concepts:
                cause_idx = concepts.index(cause.lower())
                effect_idx = concepts.index(effect.lower())
                if cause_idx < effect_idx:
                    indirect_paths.append(chain)
        
        # Calculate overall evidence score
        evidence_score = 0.0
        if direct_relations:
            evidence_score = max(rel['confidence'] for rel in direct_relations)
        elif indirect_paths:
            evidence_score = max(path['overall_confidence'] for path in indirect_paths) * 0.8
        
        return {
            'cause': cause,
            'effect': effect,
            'evidence_score': evidence_score,
            'direct_relations': direct_relations,
            'indirect_paths': indirect_paths,
            'supporting_context': [rel['context'] for rel in direct_relations]
        }