"""Unit tests for relevance scorer."""
import pytest
from nlp_engine.scoring.relevance_scorer import RelevanceScorer
from nlp_engine.models.document import DocumentChunk
from nlp_engine.models.evidence import Evidence, EvidenceType


class TestRelevanceScorer:
    """Test cases for RelevanceScorer."""
    
    def test_init_default_weights(self):
        """Test default weight initialization."""
        scorer = RelevanceScorer()
        
        assert scorer.semantic_weight == 0.6
        assert scorer.keyword_weight == 0.2
        assert scorer.position_weight == 0.1
        assert scorer.freshness_weight == 0.1
    
    def test_init_custom_weights(self):
        """Test custom weight initialization."""
        scorer = RelevanceScorer(
            semantic_weight=0.5,
            keyword_weight=0.3,
            position_weight=0.15,
            freshness_weight=0.05
        )
        
        assert scorer.semantic_weight == 0.5
        assert scorer.keyword_weight == 0.3
        assert scorer.position_weight == 0.15
        assert scorer.freshness_weight == 0.05
    
    def test_score_chunk_relevance(self):
        """Test chunk relevance scoring."""
        scorer = RelevanceScorer()
        
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Machine learning is a subset of artificial intelligence",
            chunk_index=0,
            start_position=0,
            end_position=55,
            metadata={"document_filename": "ai_overview.pdf"}
        )
        
        query = "machine learning artificial intelligence"
        query_embedding = [0.1, 0.2, 0.3]
        semantic_similarity = 0.85
        
        score = scorer.score_chunk_relevance(
            chunk, query, query_embedding, semantic_similarity
        )
        
        assert 0.0 <= score <= 1.0
        assert score > 0.5  # Should be reasonably high due to keyword matches
    
    def test_calculate_keyword_score(self):
        """Test keyword matching score calculation."""
        scorer = RelevanceScorer()
        
        content = "Natural language processing and machine learning are important"
        query = "machine learning processing"
        
        score = scorer._calculate_keyword_score(content, query)
        
        # All query words are in content
        assert score == 1.0
    
    def test_calculate_keyword_score_partial_match(self):
        """Test partial keyword matching."""
        scorer = RelevanceScorer()
        
        content = "Deep learning is a neural network approach"
        query = "machine learning neural networks"
        
        score = scorer._calculate_keyword_score(content, query)
        
        # Only 2 out of 4 words match ("learning" and "neural")
        assert score == 0.5
    
    def test_calculate_keyword_score_no_match(self):
        """Test keyword score with no matches."""
        scorer = RelevanceScorer()
        
        content = "Computer vision applications"
        query = "natural language processing"
        
        score = scorer._calculate_keyword_score(content, query)
        
        assert score == 0.0
    
    def test_calculate_keyword_score_empty_query(self):
        """Test keyword score with empty query."""
        scorer = RelevanceScorer()
        
        content = "Some content here"
        query = ""
        
        score = scorer._calculate_keyword_score(content, query)
        
        assert score == 0.0
    
    def test_calculate_position_score(self):
        """Test position score calculation."""
        scorer = RelevanceScorer()
        
        # First chunk should get maximum bonus
        score_0 = scorer._calculate_position_score(0)
        assert score_0 == 0.2
        
        # Early chunks get declining bonus
        score_1 = scorer._calculate_position_score(1)
        score_3 = scorer._calculate_position_score(3)
        assert score_1 > score_3
        
        # Later chunks get no bonus
        score_10 = scorer._calculate_position_score(10)
        assert score_10 == 0.0
    
    def test_calculate_freshness_score(self):
        """Test freshness score calculation."""
        scorer = RelevanceScorer()
        
        metadata = {"created_at": "2023-01-01"}
        score = scorer._calculate_freshness_score(metadata)
        
        # Simple implementation returns neutral score
        assert score == 0.5
    
    def test_score_evidence_confidence_direct_quote(self):
        """Test confidence scoring for direct quote evidence."""
        scorer = RelevanceScorer()
        
        evidence = Evidence(
            id="evidence-1",
            content="This is a substantial direct quote from the document",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.0,  # Will be calculated
            relevance_score=0.85,
            start_position=100,
            end_position=150,
            context="Extended context around the evidence for better understanding",
            metadata={}
        )
        
        confidence = scorer.score_evidence_confidence(evidence, context_length=100)
        
        assert 0.0 <= confidence <= 1.0
        assert confidence > 0.7  # Direct quotes should have high confidence
    
    def test_score_evidence_confidence_short_content(self):
        """Test confidence scoring for short evidence."""
        scorer = RelevanceScorer()
        
        evidence = Evidence(
            id="evidence-1",
            content="Short",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.PARAPHRASE,
            confidence_score=0.0,
            relevance_score=0.7,
            start_position=0,
            end_position=5,
            context="Some context",
            metadata={}
        )
        
        confidence = scorer.score_evidence_confidence(evidence)
        
        assert confidence < 0.6  # Short content should have lower confidence
    
    def test_score_evidence_confidence_different_types(self):
        """Test confidence scoring for different evidence types."""
        scorer = RelevanceScorer()
        
        evidence_types = [
            (EvidenceType.DIRECT_QUOTE, 1.0),
            (EvidenceType.PARAPHRASE, 0.8),
            (EvidenceType.SUMMARY, 0.7),
            (EvidenceType.INFERENCE, 0.6)
        ]
        
        for evidence_type, expected_type_score in evidence_types:
            evidence = Evidence(
                id="evidence-1",
                content="Substantial evidence content for testing confidence scoring",
                source_document_id="doc-1",
                source_chunk_id="chunk-1",
                evidence_type=evidence_type,
                confidence_score=0.0,
                relevance_score=0.8,
                start_position=0,
                end_position=50,
                context="Good context around the evidence",
                metadata={}
            )
            
            confidence = scorer.score_evidence_confidence(evidence)
            
            # Higher type scores should generally lead to higher confidence
            assert 0.0 <= confidence <= 1.0
    
    def test_rank_search_results(self):
        """Test search results ranking."""
        scorer = RelevanceScorer()
        
        results = [
            ({"id": "chunk-1", "content": "Machine learning algorithms"}, 0.8),
            ({"id": "chunk-2", "content": "Deep neural networks"}, 0.9),
            ({"id": "chunk-3", "content": "Computer vision applications"}, 0.7)
        ]
        
        query = "machine learning"
        
        ranked_results = scorer.rank_search_results(results, query)
        
        assert len(ranked_results) == 3
        
        # Results should be sorted by final score
        scores = [score for _, score in ranked_results]
        assert scores == sorted(scores, reverse=True)
    
    def test_apply_ranking_factors(self):
        """Test additional ranking factors application."""
        scorer = RelevanceScorer()
        
        result = {
            "id": "chunk-1",
            "content": "Machine learning and artificial intelligence"
        }
        
        initial_score = 0.8
        query = "machine learning"
        
        final_score = scorer._apply_ranking_factors(result, initial_score, query)
        
        assert 0.0 <= final_score <= 1.0
        # With query boost, score might be higher than initial
        assert final_score >= initial_score * 0.9  # Some reasonable lower bound
    
    def test_calculate_query_boost(self):
        """Test query-specific boosting."""
        scorer = RelevanceScorer()
        
        # Content with all query words
        content = "Machine learning and deep learning algorithms"
        query = "machine learning"
        
        boost = scorer._calculate_query_boost(content, query)
        
        assert boost >= 1.0  # Should boost the score
        assert boost <= 1.5  # Should be capped
    
    def test_calculate_query_boost_single_word(self):
        """Test query boost with single word query."""
        scorer = RelevanceScorer()
        
        content = "Machine learning algorithms"
        query = "machine"
        
        boost = scorer._calculate_query_boost(content, query)
        
        assert boost == 1.0  # Single word queries don't get special treatment
    
    def test_calculate_query_boost_no_matches(self):
        """Test query boost with no keyword matches."""
        scorer = RelevanceScorer()
        
        content = "Computer vision applications"
        query = "natural language"
        
        boost = scorer._calculate_query_boost(content, query)
        
        assert boost == 1.0  # No boost for non-matching content
    
    def test_combined_scoring_integration(self):
        """Test integration of all scoring components."""
        scorer = RelevanceScorer(
            semantic_weight=0.5,
            keyword_weight=0.3,
            position_weight=0.1,
            freshness_weight=0.1
        )
        
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Machine learning algorithms for natural language processing",
            chunk_index=0,  # First chunk gets position bonus
            start_position=0,
            end_position=60,
            metadata={"document_filename": "nlp_guide.pdf"}
        )
        
        query = "machine learning natural language"
        query_embedding = [0.1, 0.2, 0.3]
        semantic_similarity = 0.9  # High semantic similarity
        
        score = scorer.score_chunk_relevance(
            chunk, query, query_embedding, semantic_similarity
        )
        
        # Should get high score due to:
        # - High semantic similarity (0.9 * 0.5 = 0.45)
        # - Perfect keyword match (1.0 * 0.3 = 0.3)
        # - Position bonus (0.2 * 0.1 = 0.02)
        # - Freshness (0.5 * 0.1 = 0.05)
        # Expected minimum: 0.82
        assert score >= 0.8
        assert score <= 1.0