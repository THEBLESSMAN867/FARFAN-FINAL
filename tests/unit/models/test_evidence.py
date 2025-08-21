"""Unit tests for evidence data models."""
import pytest
from nlp_engine.models.evidence import Evidence, EvidenceType, EvidenceCluster, EvidenceResponse


class TestEvidenceType:
    """Test cases for EvidenceType enum."""
    
    def test_evidence_types(self):
        """Test all evidence type values."""
        assert EvidenceType.DIRECT_QUOTE.value == "direct_quote"
        assert EvidenceType.PARAPHRASE.value == "paraphrase"
        assert EvidenceType.INFERENCE.value == "inference"
        assert EvidenceType.SUMMARY.value == "summary"
    
    def test_enum_membership(self):
        """Test enum membership."""
        assert EvidenceType.DIRECT_QUOTE in EvidenceType
        assert EvidenceType.PARAPHRASE in EvidenceType
        assert EvidenceType.INFERENCE in EvidenceType
        assert EvidenceType.SUMMARY in EvidenceType


class TestEvidence:
    """Test cases for Evidence model."""
    
    def test_evidence_creation(self):
        """Test creating an evidence object."""
        evidence = Evidence(
            id="evidence-1",
            content="This is evidence content",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.85,
            relevance_score=0.92,
            start_position=100,
            end_position=125,
            context="This is context around evidence",
            metadata={"extraction_method": "direct"}
        )
        
        assert evidence.id == "evidence-1"
        assert evidence.content == "This is evidence content"
        assert evidence.source_document_id == "doc-1"
        assert evidence.source_chunk_id == "chunk-1"
        assert evidence.evidence_type == EvidenceType.DIRECT_QUOTE
        assert evidence.confidence_score == 0.85
        assert evidence.relevance_score == 0.92
        assert evidence.start_position == 100
        assert evidence.end_position == 125
        assert evidence.context == "This is context around evidence"
        assert evidence.metadata["extraction_method"] == "direct"
    
    def test_evidence_with_different_types(self):
        """Test evidence with different types."""
        for evidence_type in EvidenceType:
            evidence = Evidence(
                id=f"evidence-{evidence_type.value}",
                content="Content",
                source_document_id="doc-1",
                source_chunk_id="chunk-1",
                evidence_type=evidence_type,
                confidence_score=0.8,
                relevance_score=0.9,
                start_position=0,
                end_position=10,
                context="Context",
                metadata={}
            )
            assert evidence.evidence_type == evidence_type


class TestEvidenceCluster:
    """Test cases for EvidenceCluster model."""
    
    def test_cluster_creation(self):
        """Test creating an evidence cluster."""
        evidence1 = Evidence(
            id="evidence-1",
            content="Evidence 1",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.85,
            relevance_score=0.92,
            start_position=0,
            end_position=10,
            context="Context 1",
            metadata={}
        )
        
        evidence2 = Evidence(
            id="evidence-2",
            content="Evidence 2",
            source_document_id="doc-1",
            source_chunk_id="chunk-2",
            evidence_type=EvidenceType.PARAPHRASE,
            confidence_score=0.78,
            relevance_score=0.88,
            start_position=20,
            end_position=30,
            context="Context 2",
            metadata={}
        )
        
        cluster = EvidenceCluster(
            id="cluster-1",
            evidence_list=[evidence1, evidence2],
            cluster_score=0.85,
            topic="Natural Language Processing",
            summary="Evidence about NLP concepts",
            metadata={"evidence_count": 2}
        )
        
        assert cluster.id == "cluster-1"
        assert len(cluster.evidence_list) == 2
        assert cluster.cluster_score == 0.85
        assert cluster.topic == "Natural Language Processing"
        assert cluster.summary == "Evidence about NLP concepts"
        assert cluster.metadata["evidence_count"] == 2
    
    def test_empty_cluster(self):
        """Test empty evidence cluster."""
        cluster = EvidenceCluster(
            id="empty-cluster",
            evidence_list=[],
            cluster_score=0.0,
            topic="Empty",
            summary="No evidence",
            metadata={}
        )
        
        assert len(cluster.evidence_list) == 0
        assert cluster.cluster_score == 0.0


class TestEvidenceResponse:
    """Test cases for EvidenceResponse model."""
    
    def test_response_creation(self):
        """Test creating an evidence response."""
        evidence = Evidence(
            id="evidence-1",
            content="Evidence content",
            source_document_id="doc-1",
            source_chunk_id="chunk-1",
            evidence_type=EvidenceType.DIRECT_QUOTE,
            confidence_score=0.85,
            relevance_score=0.92,
            start_position=0,
            end_position=15,
            context="Context",
            metadata={}
        )
        
        cluster = EvidenceCluster(
            id="cluster-1",
            evidence_list=[evidence],
            cluster_score=0.85,
            topic="Test Topic",
            summary="Test summary",
            metadata={}
        )
        
        response = EvidenceResponse(
            query="test query",
            evidence_clusters=[cluster],
            total_evidence_count=1,
            execution_time=0.5,
            confidence_threshold=0.7,
            metadata={"search_results": 10}
        )
        
        assert response.query == "test query"
        assert len(response.evidence_clusters) == 1
        assert response.total_evidence_count == 1
        assert response.execution_time == 0.5
        assert response.confidence_threshold == 0.7
        assert response.metadata["search_results"] == 10
    
    def test_empty_response(self):
        """Test empty evidence response."""
        response = EvidenceResponse(
            query="empty query",
            evidence_clusters=[],
            total_evidence_count=0,
            execution_time=0.1,
            confidence_threshold=0.5,
            metadata={}
        )
        
        assert response.query == "empty query"
        assert len(response.evidence_clusters) == 0
        assert response.total_evidence_count == 0
        assert response.execution_time == 0.1
        assert response.confidence_threshold == 0.5
    
    def test_response_with_multiple_clusters(self):
        """Test response with multiple evidence clusters."""
        clusters = []
        for i in range(3):
            evidence = Evidence(
                id=f"evidence-{i}",
                content=f"Evidence {i}",
                source_document_id="doc-1",
                source_chunk_id=f"chunk-{i}",
                evidence_type=EvidenceType.DIRECT_QUOTE,
                confidence_score=0.8,
                relevance_score=0.9,
                start_position=i*10,
                end_position=(i+1)*10,
                context=f"Context {i}",
                metadata={}
            )
            
            cluster = EvidenceCluster(
                id=f"cluster-{i}",
                evidence_list=[evidence],
                cluster_score=0.8,
                topic=f"Topic {i}",
                summary=f"Summary {i}",
                metadata={}
            )
            clusters.append(cluster)
        
        response = EvidenceResponse(
            query="multi-cluster query",
            evidence_clusters=clusters,
            total_evidence_count=3,
            execution_time=1.2,
            confidence_threshold=0.6,
            metadata={"clusters": 3}
        )
        
        assert len(response.evidence_clusters) == 3
        assert response.total_evidence_count == 3
        assert response.metadata["clusters"] == 3