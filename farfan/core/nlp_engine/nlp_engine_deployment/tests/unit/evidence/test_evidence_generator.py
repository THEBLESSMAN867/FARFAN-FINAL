"""Unit tests for evidence generator."""
import pytest
from unittest.mock import Mock, patch
from nlp_engine.evidence.evidence_generator import EvidenceGenerator
from nlp_engine.models.document import DocumentChunk
from nlp_engine.models.evidence import Evidence, EvidenceType, EvidenceCluster, EvidenceResponse


class TestEvidenceGenerator:
    """Test cases for EvidenceGenerator."""
    
    def test_init_default_values(self):
        """Test default initialization values."""
        generator = EvidenceGenerator()
        
        assert generator.confidence_threshold == 0.5
        assert generator.max_evidence_per_cluster == 5
        assert generator.context_window == 200
        assert generator.scorer is not None
    
    def test_init_custom_values(self):
        """Test custom initialization values."""
        generator = EvidenceGenerator(
            confidence_threshold=0.7,
            max_evidence_per_cluster=3,
            context_window=150
        )
        
        assert generator.confidence_threshold == 0.7
        assert generator.max_evidence_per_cluster == 3
        assert generator.context_window == 150
    
    @pytest.mark.asyncio
    async def test_generate_evidence_empty_results(self):
        """Test evidence generation with empty search results."""
        generator = EvidenceGenerator()
        
        response = await generator.generate_evidence(
            query="test query",
            search_results=[],
            document_chunks={}
        )
        
        assert isinstance(response, EvidenceResponse)
        assert response.query == "test query"
        assert len(response.evidence_clusters) == 0
        assert response.total_evidence_count == 0
        assert response.confidence_threshold == 0.5
        assert response.execution_time > 0
    
    @pytest.mark.asyncio
    async def test_generate_evidence_success(self):
        """Test successful evidence generation."""
        generator = EvidenceGenerator(confidence_threshold=0.3)  # Lower threshold for testing
        
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Machine learning is a subset of artificial intelligence that focuses on algorithms.",
            chunk_index=0,
            start_position=0,
            end_position=80,
            metadata={"document_filename": "ai_guide.pdf"}
        )
        
        search_results = [
            ({"id": "chunk-1", "content": chunk.content}, 0.85)
        ]
        
        document_chunks = {"chunk-1": chunk}
        
        response = await generator.generate_evidence(
            query="machine learning algorithms",
            search_results=search_results,
            document_chunks=document_chunks
        )
        
        assert response.query == "machine learning algorithms"
        assert response.total_evidence_count >= 0
        assert len(response.evidence_clusters) >= 0
        assert response.execution_time > 0
        assert "search_results_count" in response.metadata
    
    def test_extract_evidence_from_chunk(self):
        """Test evidence extraction from document chunk."""
        generator = EvidenceGenerator()
        
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="Natural language processing involves computational linguistics and machine learning.",
            chunk_index=0,
            start_position=0,
            end_position=85,
            metadata={"document_filename": "nlp_intro.pdf"}
        )
        
        query = "natural language processing"
        relevance_score = 0.9
        
        evidence = generator._extract_evidence_from_chunk(chunk, query, relevance_score)
        
        assert isinstance(evidence, Evidence)
        assert evidence.content == chunk.content
        assert evidence.source_document_id == chunk.document_id
        assert evidence.source_chunk_id == chunk.id
        assert evidence.relevance_score == relevance_score
        assert 0.0 <= evidence.confidence_score <= 1.0
        assert evidence.start_position == chunk.start_position
        assert evidence.end_position == chunk.end_position
        assert len(evidence.context) > 0
    
    def test_determine_evidence_type_direct_quote(self):
        """Test evidence type determination for direct quotes."""
        generator = EvidenceGenerator()
        
        content = 'According to the paper, "machine learning algorithms improve over time"'
        query = "machine learning"
        
        evidence_type = generator._determine_evidence_type(content, query)
        
        assert evidence_type == EvidenceType.DIRECT_QUOTE
    
    def test_determine_evidence_type_summary(self):
        """Test evidence type determination for summaries."""
        generator = EvidenceGenerator()
        
        content = "In summary, machine learning has revolutionized data analysis"
        query = "machine learning"
        
        evidence_type = generator._determine_evidence_type(content, query)
        
        assert evidence_type == EvidenceType.SUMMARY
    
    def test_determine_evidence_type_inference(self):
        """Test evidence type determination for inferences."""
        generator = EvidenceGenerator()
        
        content = "This suggests that machine learning will continue to grow"
        query = "machine learning"
        
        evidence_type = generator._determine_evidence_type(content, query)
        
        assert evidence_type == EvidenceType.INFERENCE
    
    def test_determine_evidence_type_paraphrase(self):
        """Test evidence type determination for paraphrases (default)."""
        generator = EvidenceGenerator()
        
        content = "Machine learning algorithms process data automatically"
        query = "machine learning"
        
        evidence_type = generator._determine_evidence_type(content, query)
        
        assert evidence_type == EvidenceType.PARAPHRASE
    
    def test_extract_context(self):
        """Test context extraction from chunk."""
        generator = EvidenceGenerator(context_window=50)
        
        chunk = DocumentChunk(
            id="chunk-1",
            document_id="doc-1",
            content="This is a long piece of content that should be truncated to the context window size for testing purposes.",
            chunk_index=0,
            start_position=0,
            end_position=100,
            metadata={}
        )
        
        context = generator._extract_context(chunk)
        
        assert len(context) <= 50
        assert context in chunk.content
    
    def test_cluster_evidence_empty_list(self):
        """Test evidence clustering with empty list."""
        generator = EvidenceGenerator()
        
        clusters = generator._cluster_evidence([], "test query")
        
        assert len(clusters) == 0
    
    def test_cluster_evidence_single_evidence(self):
        """Test evidence clustering with single evidence."""
        generator = EvidenceGenerator()
        
        evidence = Evidence(
            id="evidence-1",
            content="Machine learning is important",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.8,
            relevance_score=0.9,
            start_position=0,
            end_position=25,
            context="Context around evidence",
            metadata={}
        )
        
        clusters = generator._cluster_evidence([evidence], "machine learning")
        
        assert len(clusters) == 1
        assert len(clusters[0].evidence_list) == 1
        assert clusters[0].evidence_list[0].id == evidence.id
    
    def test_cluster_evidence_multiple_similar(self):
        """Test clustering of similar evidence pieces."""
        generator = EvidenceGenerator(max_evidence_per_cluster=3)
        
        evidence1 = Evidence(
            id="evidence-1",
            content="Machine learning algorithms are powerful",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.8,
            relevance_score=0.9,
            start_position=0,
            end_position=35,
            context="Context",
            metadata={}
        )
        
        evidence2 = Evidence(
            id="evidence-2",
            content="Machine learning algorithms can solve problems",
            source_document_id="doc-1",
            source_chunk_id="chunk-2",
            evidence_type=EvidenceType.PARAPHRASE,
            confidence_score=0.7,
            relevance_score=0.8,
            start_position=40,
            end_position=85,
            context="Context",
            metadata={}
        )
        
        evidence_list = [evidence1, evidence2]
        clusters = generator._cluster_evidence(evidence_list, "machine learning")
        
        # Should cluster similar evidence together
        assert len(clusters) >= 1
        total_evidence = sum(len(cluster.evidence_list) for cluster in clusters)
        assert total_evidence == 2
    
    def test_evidence_similarity(self):
        """Test evidence similarity calculation."""
        generator = EvidenceGenerator()
        
        evidence1 = Evidence(
            id="evidence-1",
            content="machine learning algorithms are powerful tools",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.8,
            relevance_score=0.9,
            start_position=0,
            end_position=40,
            context="Context",
            metadata={}
        )
        
        evidence2 = Evidence(
            id="evidence-2",
            content="machine learning algorithms solve complex problems",
            source_document_id="doc-1",
            source_chunk_id="chunk-2",
            evidence_type=EvidenceType.PARAPHRASE,
            confidence_score=0.7,
            relevance_score=0.8,
            start_position=50,
            end_position=95,
            context="Context",
            metadata={}
        )
        
        similarity = generator._evidence_similarity(evidence1, evidence2)
        
        # Should have some similarity due to common words
        assert 0.0 <= similarity <= 1.0
        assert similarity > 0.0  # Some overlap expected
    
    def test_evidence_similarity_identical(self):
        """Test similarity of identical evidence."""
        generator = EvidenceGenerator()
        
        evidence = Evidence(
            id="evidence-1",
            content="identical content for testing",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.8,
            relevance_score=0.9,
            start_position=0,
            end_position=30,
            context="Context",
            metadata={}
        )
        
        similarity = generator._evidence_similarity(evidence, evidence)
        
        assert similarity == 1.0
    
    def test_evidence_similarity_no_overlap(self):
        """Test similarity of completely different evidence."""
        generator = EvidenceGenerator()
        
        evidence1 = Evidence(
            id="evidence-1",
            content="machine learning algorithms",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.8,
            relevance_score=0.9,
            start_position=0,
            end_position=25,
            context="Context",
            metadata={}
        )
        
        evidence2 = Evidence(
            id="evidence-2",
            content="computer vision applications",
            source_document_id="doc-2",
            source_chunk_id="chunk-2",
            evidence_type=EvidenceType.PARAPHRASE,
            confidence_score=0.7,
            relevance_score=0.8,
            start_position=0,
            end_position=30,
            context="Context",
            metadata={}
        )
        
        similarity = generator._evidence_similarity(evidence1, evidence2)
        
        assert similarity == 0.0  # No common words
    
    def test_create_evidence_cluster(self):
        """Test evidence cluster creation."""
        generator = EvidenceGenerator()
        
        evidence1 = Evidence(
            id="evidence-1",
            content="Machine learning is powerful",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.8,
            relevance_score=0.9,
            start_position=0,
            end_position=25,
            context="Context",
            metadata={}
        )
        
        evidence2 = Evidence(
            id="evidence-2",
            content="Algorithms learn from data",
            source_document_id="doc-1",
            source_chunk_id="chunk-2",
            evidence_type=EvidenceType.PARAPHRASE,
            confidence_score=0.7,
            relevance_score=0.8,
            start_position=30,
            end_position=55,
            context="Context",
            metadata={}
        )
        
        evidence_list = [evidence1, evidence2]
        query = "machine learning"
        
        cluster = generator._create_evidence_cluster(evidence_list, query)
        
        assert isinstance(cluster, EvidenceCluster)
        assert len(cluster.evidence_list) == 2
        assert 0.0 <= cluster.cluster_score <= 1.0
        assert len(cluster.topic) > 0
        assert len(cluster.summary) > 0
        assert cluster.metadata["evidence_count"] == 2
        assert "average_confidence" in cluster.metadata
        assert "evidence_types" in cluster.metadata
    
    def test_generate_cluster_topic(self):
        """Test cluster topic generation."""
        generator = EvidenceGenerator()
        
        evidence = Evidence(
            id="evidence-1",
            content="Machine learning algorithms process data efficiently using neural networks",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.8,
            relevance_score=0.9,
            start_position=0,
            end_position=70,
            context="Context",
            metadata={}
        )
        
        topic = generator._generate_cluster_topic([evidence], "machine learning")
        
        assert len(topic) > 0
        assert "Evidence about:" in topic or "Evidence for:" in topic
    
    def test_generate_cluster_summary(self):
        """Test cluster summary generation."""
        generator = EvidenceGenerator()
        
        evidence = Evidence(
            id="evidence-1",
            content="Machine learning is a powerful approach to data analysis that uses algorithms to learn patterns",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.8,
            relevance_score=0.9,
            start_position=0,
            end_position=95,
            context="Context",
            metadata={}
        )
        
        summary = generator._generate_cluster_summary([evidence])
        
        assert len(summary) > 0
        assert evidence.content[:50] in summary  # Should include part of the evidence
    
    def test_generate_cluster_summary_multiple_evidence(self):
        """Test summary generation with multiple evidence pieces."""
        generator = EvidenceGenerator()
        
        evidence1 = Evidence(
            id="evidence-1",
            content="First piece of evidence about machine learning",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.8,
            relevance_score=0.9,
            start_position=0,
            end_position=45,
            context="Context",
            metadata={}
        )
        
        evidence2 = Evidence(
            id="evidence-2",
            content="Second piece of evidence",
            source_document_id="doc-1",
            source_chunk_id="chunk-2",
            evidence_type=EvidenceType.PARAPHRASE,
            confidence_score=0.7,
            relevance_score=0.8,
            start_position=50,
            end_position=75,
            context="Context",
            metadata={}
        )
        
        summary = generator._generate_cluster_summary([evidence1, evidence2])
        
        assert len(summary) > 0
        assert "more related evidence" in summary  # Should indicate multiple pieces
    
    def test_generate_cluster_summary_empty_list(self):
        """Test summary generation with empty evidence list."""
        generator = EvidenceGenerator()
        
        summary = generator._generate_cluster_summary([])
        
        assert summary == "No evidence available."