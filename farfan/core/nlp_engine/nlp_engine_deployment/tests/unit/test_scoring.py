"""Unit tests for scoring functionality."""

import pytest
from unittest.mock import Mock

from nlp_engine.scoring import MultiCriteriaScorer, EvidenceRetriever


class TestEvidenceRetriever:
    """Test EvidenceRetriever class."""
    
    def test_init_default_threshold(self):
        """Test initialization with default threshold."""
        retriever = EvidenceRetriever()
        assert retriever.evidence_threshold == 0.7
    
    def test_init_custom_threshold(self):
        """Test initialization with custom threshold."""
        retriever = EvidenceRetriever(evidence_threshold=0.8)
        assert retriever.evidence_threshold == 0.8
    
    def test_retrieve_evidence_above_threshold(self, evidence_retriever, sample_search_results):
        """Test retrieving evidence above threshold."""
        # Set high threshold
        retriever = EvidenceRetriever(evidence_threshold=0.6)
        evidence = retriever.retrieve_evidence(sample_search_results, max_evidence=10)
        
        assert len(evidence) <= len(sample_search_results)
        # All results above 0.6 should be included
        expected_count = sum(1 for result in sample_search_results if result.similarity_score >= 0.6)
        assert len(evidence) == min(expected_count, 10)
    
    def test_retrieve_evidence_max_limit(self, evidence_retriever, sample_search_results):
        """Test evidence retrieval respects max limit."""
        evidence = evidence_retriever.retrieve_evidence(sample_search_results, max_evidence=2)
        assert len(evidence) <= 2
    
    def test_retrieve_evidence_empty_results(self, evidence_retriever):
        """Test evidence retrieval with empty results."""
        evidence = evidence_retriever.retrieve_evidence([])
        assert len(evidence) == 0
    
    def test_retrieve_evidence_no_qualifying(self, evidence_retriever, sample_search_results):
        """Test evidence retrieval when no results meet threshold."""
        retriever = EvidenceRetriever(evidence_threshold=0.99)
        evidence = retriever.retrieve_evidence(sample_search_results)
        assert len(evidence) == 0
    
    def test_rank_evidence_basic(self, evidence_retriever):
        """Test basic evidence ranking."""
        evidence = ["Evidence 1", "Evidence 2", "Evidence 3"]
        criteria = {"importance": 0.8, "relevance": 0.9}
        
        ranked = evidence_retriever.rank_evidence(evidence, criteria)
        assert len(ranked) == len(evidence)
        assert all(item in ranked for item in evidence)


class TestMultiCriteriaScorer:
    """Test MultiCriteriaScorer class."""
    
    def test_init_default_weights(self):
        """Test initialization with default criteria weights."""
        scorer = MultiCriteriaScorer()
        
        expected_weights = {"relevance": 0.4, "completeness": 0.3, "accuracy": 0.3}
        assert scorer.criteria_weights == expected_weights
    
    def test_init_custom_weights(self):
        """Test initialization with custom weights."""
        custom_weights = {"relevance": 0.5, "completeness": 0.3, "accuracy": 0.2}
        scorer = MultiCriteriaScorer(criteria_weights=custom_weights)
        
        assert scorer.criteria_weights == custom_weights
    
    def test_init_invalid_weights_sum(self):
        """Test initialization with invalid weight sum."""
        invalid_weights = {"relevance": 0.5, "completeness": 0.3, "accuracy": 0.3}  # Sums to 1.1
        
        with pytest.raises(ValueError, match="Criteria weights must sum to 1.0"):
            MultiCriteriaScorer(criteria_weights=invalid_weights)
    
    def test_score_document_with_results(self, multi_criteria_scorer, sample_search_results):
        """Test scoring document with search results."""
        evidence = ["Evidence 1", "Evidence 2"]
        
        result = multi_criteria_scorer.score_document(
            document_id="doc123",
            search_results=sample_search_results,
            evidence=evidence
        )
        
        assert result.document_id == "doc123"
        assert 0 <= result.total_score <= 1
        assert 0 <= result.confidence <= 1
        assert len(result.evidence) == len(evidence)
        
        # Check that all criteria are scored
        expected_criteria = ["relevance", "completeness", "accuracy"]
        for criterion in expected_criteria:
            assert criterion in result.criteria_scores
            assert 0 <= result.criteria_scores[criterion] <= 1
    
    def test_score_document_empty_results(self, multi_criteria_scorer):
        """Test scoring document with no search results."""
        result = multi_criteria_scorer.score_document(
            document_id="doc123",
            search_results=[],
            evidence=[]
        )
        
        assert result.document_id == "doc123"
        assert result.total_score == 0.0
        assert result.confidence == 0.0
        assert len(result.evidence) == 0
        
        # All criteria scores should be 0
        for score in result.criteria_scores.values():
            assert score == 0.0
    
    def test_calculate_relevance_score_empty(self, multi_criteria_scorer):
        """Test relevance score calculation with empty results."""
        score = multi_criteria_scorer._calculate_relevance_score([])
        assert score == 0.0
    
    def test_calculate_relevance_score_weighted(self, multi_criteria_scorer, sample_search_results):
        """Test relevance score uses weighted average."""
        score = multi_criteria_scorer._calculate_relevance_score(sample_search_results)
        
        assert 0 <= score <= 1
        # Score should be influenced by top results more than later ones
        if len(sample_search_results) > 1:
            # First result should have more influence
            first_score = sample_search_results[0].similarity_score
            assert score <= first_score  # Should be weighted down by lower scores
    
    def test_calculate_completeness_score_empty(self, multi_criteria_scorer):
        """Test completeness score with empty evidence."""
        score = multi_criteria_scorer._calculate_completeness_score([])
        assert score == 0.0
    
    def test_calculate_completeness_score_evidence(self, multi_criteria_scorer):
        """Test completeness score with evidence."""
        evidence = ["Short evidence", "This is a longer piece of evidence with more content"]
        score = multi_criteria_scorer._calculate_completeness_score(evidence)
        
        assert 0 <= score <= 1
        
        # More evidence should generally give higher score
        single_evidence = ["Short evidence"]
        single_score = multi_criteria_scorer._calculate_completeness_score(single_evidence)
        assert score >= single_score
    
    def test_calculate_accuracy_score_empty(self, multi_criteria_scorer):
        """Test accuracy score with empty results."""
        score = multi_criteria_scorer._calculate_accuracy_score([])
        assert score == 0.0
    
    def test_calculate_accuracy_score_high_similarity(self, multi_criteria_scorer):
        """Test accuracy score with high similarity results."""
        from nlp_engine.data_models import SearchResult
        
        high_sim_results = [
            SearchResult(
                chunk_id=f"chunk{i}",
                document_id="doc1",
                content=f"Content {i}",
                similarity_score=0.9,
                metadata={}
            ) for i in range(3)
        ]
        
        score = multi_criteria_scorer._calculate_accuracy_score(high_sim_results)
        assert score > 0.5  # Should be high with consistent high scores
    
    def test_calculate_confidence_empty(self, multi_criteria_scorer):
        """Test confidence calculation with empty scores."""
        confidence = multi_criteria_scorer._calculate_confidence({})
        assert confidence == 0.0
    
    def test_calculate_confidence_consistent_scores(self, multi_criteria_scorer):
        """Test confidence with consistent high scores."""
        scores = {"relevance": 0.9, "completeness": 0.9, "accuracy": 0.9}
        confidence = multi_criteria_scorer._calculate_confidence(scores)
        
        assert 0 <= confidence <= 1
        assert confidence > 0.5  # Should be high with consistent scores
    
    def test_calculate_confidence_inconsistent_scores(self, multi_criteria_scorer):
        """Test confidence with inconsistent scores."""
        scores = {"relevance": 0.9, "completeness": 0.1, "accuracy": 0.5}
        confidence = multi_criteria_scorer._calculate_confidence(scores)
        
        assert 0 <= confidence <= 1
        # Should be lower due to high variance
        consistent_confidence = multi_criteria_scorer._calculate_confidence(
            {"relevance": 0.5, "completeness": 0.5, "accuracy": 0.5}
        )
        assert confidence <= consistent_confidence
    
    def test_weighted_total_score_calculation(self):
        """Test that total score is correctly weighted."""
        weights = {"relevance": 0.6, "completeness": 0.4}
        scorer = MultiCriteriaScorer(criteria_weights=weights)
        
        from nlp_engine.data_models import SearchResult
        results = [SearchResult(
            chunk_id="chunk1",
            document_id="doc1", 
            content="test",
            similarity_score=0.8,
            metadata={}
        )]
        
        score_result = scorer.score_document("doc1", results, ["evidence"])
        
        # Total should be weighted combination
        expected_total = (
            score_result.criteria_scores["relevance"] * 0.6 +
            score_result.criteria_scores["completeness"] * 0.4
        )
        
        assert abs(score_result.total_score - expected_total) < 1e-6