"""
Tests for the causal analysis module.
"""

import unittest
from nlp_engine.causal_analysis import (
    CausalAnalysisModule,
    TextRankExtractor,
    RAKEExtractor,
    CausalPatternDetector,
    KnowledgeGraphBuilder,
    CausalRelation,
    CausalChain
)


class TestTextRankExtractor(unittest.TestCase):
    
    def setUp(self):
        self.extractor = TextRankExtractor()
    
    def test_extract_keywords_basic(self):
        text = "The quick brown fox jumps over the lazy dog. The fox is very quick."
        keywords = self.extractor.extract_keywords(text, top_k=3)
        
        self.assertIsInstance(keywords, list)
        self.assertGreater(len(keywords), 0)
        self.assertIsInstance(keywords[0], tuple)
        self.assertEqual(len(keywords[0]), 2)
    
    def test_extract_keywords_empty_text(self):
        text = ""
        keywords = self.extractor.extract_keywords(text)
        
        self.assertEqual(len(keywords), 0)


class TestRAKEExtractor(unittest.TestCase):
    
    def setUp(self):
        self.extractor = RAKEExtractor()
    
    def test_extract_keywords_basic(self):
        text = "Climate change causes global warming and melting ice caps."
        keywords = self.extractor.extract_keywords(text, top_k=5)
        
        self.assertIsInstance(keywords, list)
        self.assertGreater(len(keywords), 0)
        self.assertIsInstance(keywords[0], tuple)
        self.assertEqual(len(keywords[0]), 2)
    
    def test_extract_keywords_phrases(self):
        text = "Machine learning algorithms improve performance over time."
        keywords = self.extractor.extract_keywords(text)
        
        # Should extract multi-word phrases
        phrase_words = [phrase.split() for phrase, _ in keywords]
        multi_word_phrases = [phrase for phrase in phrase_words if len(phrase) > 1]
        self.assertGreater(len(multi_word_phrases), 0)


class TestCausalPatternDetector(unittest.TestCase):
    
    def setUp(self):
        self.detector = CausalPatternDetector()
    
    def test_detect_causal_relations_basic(self):
        text = "Smoking causes lung cancer. Exercise leads to better health."
        key_phrases = ["smoking", "lung cancer", "exercise", "health"]
        
        relations = self.detector.detect_causal_relations(text, key_phrases)
        
        self.assertIsInstance(relations, list)
        self.assertGreater(len(relations), 0)
        self.assertIsInstance(relations[0], CausalRelation)
    
    def test_causal_relation_properties(self):
        text = "Heavy rainfall causes flooding in the city."
        key_phrases = ["heavy rainfall", "flooding", "city"]
        
        relations = self.detector.detect_causal_relations(text, key_phrases)
        
        if relations:
            relation = relations[0]
            self.assertIsInstance(relation.cause, str)
            self.assertIsInstance(relation.effect, str)
            self.assertIsInstance(relation.confidence, float)
            self.assertGreater(relation.confidence, 0)
            self.assertLessEqual(relation.confidence, 1)


class TestKnowledgeGraphBuilder(unittest.TestCase):
    
    def setUp(self):
        self.builder = KnowledgeGraphBuilder()
    
    def test_build_graph_basic(self):
        relations = [
            CausalRelation("rain", "flooding", 0.8, "Rain causes flooding.", ["causes"]),
            CausalRelation("flooding", "damage", 0.7, "Flooding results in damage.", ["results in"])
        ]
        
        graph = self.builder.build_graph(relations)
        
        self.assertEqual(graph.number_of_nodes(), 3)
        self.assertEqual(graph.number_of_edges(), 2)
        self.assertTrue(graph.has_edge("rain", "flooding"))
        self.assertTrue(graph.has_edge("flooding", "damage"))
    
    def test_get_causal_chains(self):
        relations = [
            CausalRelation("A", "B", 0.8, "A causes B", ["causes"]),
            CausalRelation("B", "C", 0.7, "B leads to C", ["leads to"])
        ]
        
        self.builder.build_graph(relations)
        chains = self.builder.get_causal_chains(max_length=3)
        
        self.assertIsInstance(chains, list)
        # Should find chain A -> B -> C
        if chains:
            self.assertIsInstance(chains[0], CausalChain)
    
    def test_get_influential_concepts(self):
        relations = [
            CausalRelation("A", "B", 0.8, "A causes B", ["causes"]),
            CausalRelation("A", "C", 0.7, "A causes C", ["causes"]),
            CausalRelation("B", "D", 0.6, "B causes D", ["causes"])
        ]
        
        self.builder.build_graph(relations)
        concepts = self.builder.get_influential_concepts(top_k=3)
        
        self.assertIsInstance(concepts, list)
        if concepts:
            self.assertIsInstance(concepts[0], tuple)
            self.assertEqual(len(concepts[0]), 2)


class TestCausalAnalysisModule(unittest.TestCase):
    
    def setUp(self):
        self.module = CausalAnalysisModule()
    
    def test_analyze_text_basic(self):
        text = "Climate change causes global warming. Global warming leads to melting ice caps."
        
        result = self.module.analyze_text(text)
        
        # Check required keys
        required_keys = ['key_phrases', 'causal_relations', 'causal_chains', 
                        'influential_concepts', 'graph_metrics']
        for key in required_keys:
            self.assertIn(key, result)
        
        # Check key_phrases structure
        self.assertIn('textrank', result['key_phrases'])
        self.assertIn('rake', result['key_phrases'])
        self.assertIn('combined', result['key_phrases'])
        
        # Check causal_relations structure
        if result['causal_relations']:
            relation = result['causal_relations'][0]
            required_rel_keys = ['cause', 'effect', 'confidence', 'context', 'supporting_phrases']
            for key in required_rel_keys:
                self.assertIn(key, relation)
        
        # Check graph_metrics structure
        metrics = result['graph_metrics']
        required_metric_keys = ['num_nodes', 'num_edges', 'density', 'is_connected']
        for key in required_metric_keys:
            self.assertIn(key, metrics)
    
    def test_get_causal_evidence(self):
        text = "Smoking causes lung cancer. Lung cancer leads to death."
        
        evidence = self.module.get_causal_evidence("smoking", "death", text)
        
        # Check required keys
        required_keys = ['cause', 'effect', 'evidence_score', 'direct_relations', 
                        'indirect_paths', 'supporting_context']
        for key in required_keys:
            self.assertIn(key, evidence)
        
        self.assertEqual(evidence['cause'], "smoking")
        self.assertEqual(evidence['effect'], "death")
        self.assertIsInstance(evidence['evidence_score'], float)
        self.assertGreaterEqual(evidence['evidence_score'], 0)
        self.assertLessEqual(evidence['evidence_score'], 1)
    
    def test_analyze_text_complex(self):
        text = """
        Air pollution is caused by industrial emissions and vehicle exhaust. 
        This pollution leads to respiratory problems in humans. 
        Respiratory problems can result in increased healthcare costs.
        Therefore, industrial emissions ultimately contribute to higher healthcare expenses.
        """
        
        result = self.module.analyze_text(text, top_phrases=10, max_chain_length=4)
        
        # Should detect multiple causal relations
        self.assertGreater(len(result['causal_relations']), 0)
        
        # Should have meaningful key phrases
        combined_phrases = result['key_phrases']['combined']
        self.assertGreater(len(combined_phrases), 0)
        
        # Should detect causal chains
        if result['causal_chains']:
            chain = result['causal_chains'][0]
            self.assertIn('relations', chain)
            self.assertIn('overall_confidence', chain)
            self.assertIn('key_concepts', chain)


if __name__ == '__main__':
    unittest.main()