from typing import Dict, List, Any, Optional
from enum import Enum

from pydantic import BaseModel, Field


class VectorDBType(str, Enum):
    """Supported vector database types."""
    PINECONE = "pinecone"
    WEAVIATE = "weaviate" 
    CHROMA = "chroma"
    QDRANT = "qdrant"
    MILVUS = "milvus"
    ELASTICSEARCH = "elasticsearch"


class DistanceMetric(str, Enum):
    """Distance metrics for vector similarity."""
    COSINE = "cosine"
    EUCLIDEAN = "euclidean"
    DOT_PRODUCT = "dot_product"
    MANHATTAN = "manhattan"


class IndexConfiguration(BaseModel):
    """Vector index configuration."""
    
    name: str = Field(..., description="Index name")
    dimension: int = Field(..., gt=0, description="Vector dimension")
    metric: DistanceMetric = Field(default=DistanceMetric.COSINE, description="Distance metric")
    
    # Index-specific parameters
    replicas: int = Field(default=1, ge=1, description="Number of replicas")
    shards: int = Field(default=1, ge=1, description="Number of shards")
    
    # Performance tuning
    ef_construction: Optional[int] = Field(None, description="HNSW ef_construction parameter")
    max_connections: Optional[int] = Field(None, description="HNSW max connections parameter")
    
    # Metadata configuration
    metadata_schema: Dict[str, str] = Field(default_factory=dict, description="Metadata field types")
    filterable_fields: List[str] = Field(default_factory=list, description="Fields that can be filtered")
    searchable_fields: List[str] = Field(default_factory=list, description="Full-text searchable fields")


class VectorRecord(BaseModel):
    """Vector database record structure."""
    
    id: str = Field(..., description="Unique record identifier")
    vector: List[float] = Field(..., description="Dense vector embedding")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Associated metadata")
    
    # Content fields for hybrid search
    text_content: Optional[str] = Field(None, description="Text content for full-text search")
    title: Optional[str] = Field(None, description="Record title")
    summary: Optional[str] = Field(None, description="Content summary")
    
    # Classification fields
    category: Optional[str] = Field(None, description="Primary category")
    tags: List[str] = Field(default_factory=list, description="Classification tags")
    
    # Quality metrics
    quality_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Overall quality score")
    relevance_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Relevance score")
    
    # Temporal information
    created_timestamp: Optional[str] = Field(None, description="Creation timestamp")
    updated_timestamp: Optional[str] = Field(None, description="Last update timestamp")
    
    # Source information
    source_type: Optional[str] = Field(None, description="Source type")
    source_id: Optional[str] = Field(None, description="Source identifier")
    document_id: Optional[str] = Field(None, description="Parent document ID")


class SearchQuery(BaseModel):
    """Vector search query configuration."""
    
    # Vector search
    query_vector: Optional[List[float]] = Field(None, description="Query vector for similarity search")
    top_k: int = Field(default=10, ge=1, le=1000, description="Number of results to return")
    
    # Hybrid search
    text_query: Optional[str] = Field(None, description="Text query for hybrid search")
    alpha: float = Field(default=0.5, ge=0.0, le=1.0, description="Balance between vector and text search")
    
    # Filtering
    filters: Dict[str, Any] = Field(default_factory=dict, description="Metadata filters")
    where_conditions: List[Dict[str, Any]] = Field(default_factory=list, description="Complex filter conditions")
    
    # Search parameters
    ef: Optional[int] = Field(None, description="HNSW ef search parameter")
    nprobe: Optional[int] = Field(None, description="IVF nprobe parameter")
    
    # Result configuration
    include_metadata: bool = Field(default=True, description="Include metadata in results")
    include_vectors: bool = Field(default=False, description="Include vectors in results")
    min_score: Optional[float] = Field(None, description="Minimum similarity score")


class VectorDBSchema(BaseModel):
    """Vector database schema and configuration."""
    
    db_type: VectorDBType = Field(..., description="Vector database type")
    indexes: List[IndexConfiguration] = Field(default_factory=list, description="Index configurations")
    
    def __init__(self, **data):
        super().__init__(**data)
        self._initialize_indexes()
    
    def _initialize_indexes(self):
        """Initialize vector database indexes for the NLP engine."""
        
        # Primary evidence embedding index
        evidence_index = IndexConfiguration(
            name="evidence_embeddings",
            dimension=768,  # Common dimension for many embedding models
            metric=DistanceMetric.COSINE,
            replicas=2,
            shards=1,
            ef_construction=200,
            max_connections=32,
            metadata_schema={
                "evidence_id": "string",
                "document_id": "string", 
                "document_title": "string",
                "content_type": "string",
                "content_language": "string",
                "source_organization": "string",
                "relevance_score": "float",
                "credibility_score": "float",
                "completeness_score": "float",
                "composite_quality_score": "float",
                "word_count": "int",
                "character_count": "int",
                "topics": "string[]",
                "keywords": "string[]",
                "sentiment_score": "float",
                "created_timestamp": "string",
                "updated_timestamp": "string"
            },
            filterable_fields=[
                "content_type", "content_language", "source_organization",
                "relevance_score", "credibility_score", "completeness_score",
                "composite_quality_score", "topics", "keywords"
            ],
            searchable_fields=["content_summary", "document_title", "topics", "keywords"]
        )
        
        # Normative reference index
        normative_index = IndexConfiguration(
            name="normative_references",
            dimension=768,
            metric=DistanceMetric.COSINE,
            replicas=1,
            shards=1,
            metadata_schema={
                "evidence_id": "string",
                "normative_reference_id": "string",
                "decalogo_points_referenced": "string[]",
                "dnp_elements_referenced": "string[]",
                "strongest_decalogo_point": "string",
                "strongest_decalogo_score": "float",
                "strongest_dnp_element": "string", 
                "strongest_dnp_score": "float",
                "overall_alignment_score": "float",
                "normative_completeness": "float",
                "consistency_score": "float",
                "decalogo_coverage_percentage": "float",
                "dnp_coverage_percentage": "float",
                "critical_gaps_count": "int",
                "validation_status": "string",
                "approval_status": "string"
            },
            filterable_fields=[
                "decalogo_points_referenced", "dnp_elements_referenced",
                "strongest_decalogo_point", "strongest_dnp_element",
                "overall_alignment_score", "normative_completeness",
                "validation_status", "approval_status"
            ],
            searchable_fields=["decalogo_points_referenced", "dnp_elements_referenced"]
        )
        
        # Document metadata index (for document-level search)
        document_index = IndexConfiguration(
            name="document_metadata",
            dimension=384,  # Smaller dimension for document-level embeddings
            metric=DistanceMetric.COSINE,
            replicas=1,
            shards=1,
            metadata_schema={
                "document_id": "string",
                "title": "string",
                "document_type": "string",
                "language": "string",
                "author": "string",
                "organization": "string",
                "source_system": "string",
                "publication_date": "string",
                "processing_status": "string",
                "page_count": "int",
                "word_count": "int",
                "tags": "string[]",
                "categories": "string[]",
                "checksum_md5": "string",
                "file_size_bytes": "int"
            },
            filterable_fields=[
                "document_type", "language", "author", "organization",
                "source_system", "processing_status", "tags", "categories"
            ],
            searchable_fields=["title", "author", "organization", "tags", "categories"]
        )
        
        # Scoring patterns index (for finding similar scoring patterns)
        scoring_index = IndexConfiguration(
            name="scoring_patterns",
            dimension=256,  # Smaller dimension for scoring pattern embeddings
            metric=DistanceMetric.COSINE,
            replicas=1,
            shards=1,
            metadata_schema={
                "evidence_id": "string",
                "scoring_id": "string",
                "scoring_method": "string",
                "confidence_level": "string",
                "final_score": "float",
                "quality_score": "float",
                "reliability_score": "float",
                "completeness_percentage": "float",
                "coherence_score": "float",
                "ahp_score": "float",
                "topsis_score": "float",
                "criteria_used": "string[]",
                "key_strengths": "string[]",
                "key_weaknesses": "string[]"
            },
            filterable_fields=[
                "scoring_method", "confidence_level", "final_score",
                "quality_score", "reliability_score", "criteria_used"
            ],
            searchable_fields=["criteria_used", "key_strengths", "key_weaknesses"]
        )
        
        self.indexes = [evidence_index, normative_index, document_index, scoring_index]
    
    def get_index_config(self, name: str) -> Optional[IndexConfiguration]:
        """Get index configuration by name."""
        for index in self.indexes:
            if index.name == name:
                return index
        return None
    
    def get_primary_index(self) -> IndexConfiguration:
        """Get the primary evidence embeddings index."""
        return self.get_index_config("evidence_embeddings")
    
    def create_evidence_record(self, evidence_data: Dict[str, Any]) -> VectorRecord:
        """Create a vector record for evidence data."""
        primary_embedding = evidence_data.get("embedding_vector", [])
        
        return VectorRecord(
            id=evidence_data["id"],
            vector=primary_embedding,
            text_content=evidence_data.get("content_summary", ""),
            title=evidence_data.get("source_document_title", ""),
            summary=evidence_data.get("content_summary", ""),
            category=evidence_data.get("content_type", ""),
            tags=evidence_data.get("topics", []),
            quality_score=evidence_data.get("composite_quality_score", 0.0),
            relevance_score=evidence_data.get("relevance_score", 0.0),
            created_timestamp=evidence_data.get("created_at", ""),
            updated_timestamp=evidence_data.get("updated_at", ""),
            source_type="evidence",
            source_id=evidence_data["id"],
            document_id=evidence_data.get("source_document_id", ""),
            metadata={
                "evidence_id": evidence_data["id"],
                "document_id": evidence_data.get("source_document_id", ""),
                "document_title": evidence_data.get("source_document_title", ""),
                "content_type": evidence_data.get("content_type", ""),
                "content_language": evidence_data.get("content_language", ""),
                "source_organization": evidence_data.get("source_organization", ""),
                "relevance_score": evidence_data.get("relevance_score", 0.0),
                "credibility_score": evidence_data.get("credibility_score", 0.0),
                "completeness_score": evidence_data.get("completeness_score", 0.0),
                "composite_quality_score": evidence_data.get("composite_quality_score", 0.0),
                "word_count": evidence_data.get("word_count", 0),
                "character_count": evidence_data.get("character_count", 0),
                "topics": evidence_data.get("topics", []),
                "keywords": evidence_data.get("keywords", []),
                "sentiment_score": evidence_data.get("sentiment_score", 0.0)
            }
        )
    
    def create_normative_record(self, normative_data: Dict[str, Any]) -> VectorRecord:
        """Create a vector record for normative reference data."""
        # Create a synthetic embedding based on alignment patterns
        # (In practice, this would be generated by an embedding model)
        synthetic_vector = [0.0] * 768  # Placeholder
        
        alignment_summary = normative_data.get("alignment_summary", {})
        
        return VectorRecord(
            id=normative_data["id"],
            vector=synthetic_vector,
            text_content=f"Normative reference for evidence {normative_data['evidence_id']}",
            category="normative_reference",
            tags=normative_data.get("decalogo_points_referenced", []) + 
                  normative_data.get("dnp_elements_referenced", []),
            quality_score=normative_data.get("overall_alignment_score", 0.0),
            created_timestamp=normative_data.get("created_at", ""),
            updated_timestamp=normative_data.get("updated_at", ""),
            source_type="normative_reference",
            source_id=normative_data["id"],
            metadata={
                "evidence_id": normative_data["evidence_id"],
                "normative_reference_id": normative_data["id"],
                "decalogo_points_referenced": normative_data.get("decalogo_points_referenced", []),
                "dnp_elements_referenced": normative_data.get("dnp_elements_referenced", []),
                "strongest_decalogo_point": normative_data.get("strongest_decalogo_point", ""),
                "strongest_decalogo_score": normative_data.get("strongest_decalogo_score", 0.0),
                "strongest_dnp_element": normative_data.get("strongest_dnp_element", ""),
                "strongest_dnp_score": normative_data.get("strongest_dnp_score", 0.0),
                "overall_alignment_score": normative_data.get("overall_alignment_score", 0.0),
                "normative_completeness": normative_data.get("normative_completeness", 0.0),
                "consistency_score": normative_data.get("consistency_score", 0.0),
                "decalogo_coverage_percentage": alignment_summary.get("decalogo_coverage_percentage", 0.0),
                "dnp_coverage_percentage": alignment_summary.get("dnp_coverage_percentage", 0.0),
                "critical_gaps_count": alignment_summary.get("critical_gaps_count", 0),
                "validation_status": normative_data.get("validation_status", ""),
                "approval_status": normative_data.get("approval_status", "")
            }
        )
    
    def create_search_filters(self, **criteria) -> Dict[str, Any]:
        """Create search filters from criteria."""
        filters = {}
        
        # Content type filtering
        if "content_types" in criteria:
            filters["content_type"] = {"$in": criteria["content_types"]}
        
        # Language filtering
        if "languages" in criteria:
            filters["content_language"] = {"$in": criteria["languages"]}
        
        # Quality score filtering
        if "min_quality_score" in criteria:
            filters["composite_quality_score"] = {"$gte": criteria["min_quality_score"]}
        
        # Date range filtering
        if "date_from" in criteria or "date_to" in criteria:
            date_filter = {}
            if "date_from" in criteria:
                date_filter["$gte"] = criteria["date_from"]
            if "date_to" in criteria:
                date_filter["$lte"] = criteria["date_to"]
            filters["created_timestamp"] = date_filter
        
        # Topic filtering
        if "topics" in criteria:
            filters["topics"] = {"$in": criteria["topics"]}
        
        # Organization filtering
        if "organizations" in criteria:
            filters["source_organization"] = {"$in": criteria["organizations"]}
        
        # Normative reference filtering
        if "decalogo_points" in criteria:
            filters["decalogo_points_referenced"] = {"$in": criteria["decalogo_points"]}
        
        if "dnp_elements" in criteria:
            filters["dnp_elements_referenced"] = {"$in": criteria["dnp_elements"]}
        
        return filters
    
    def generate_config(self, db_type: VectorDBType) -> Dict[str, Any]:
        """Generate database-specific configuration."""
        base_config = {
            "db_type": db_type.value,
            "indexes": []
        }
        
        for index in self.indexes:
            index_config = {
                "name": index.name,
                "dimension": index.dimension,
                "metric": index.metric.value,
                "replicas": index.replicas,
                "metadata_schema": index.metadata_schema,
                "filterable_fields": index.filterable_fields,
                "searchable_fields": index.searchable_fields
            }
            
            # Add database-specific parameters
            if db_type == VectorDBType.PINECONE:
                index_config["pods"] = index.shards
                index_config["pod_type"] = "p1.x1"
                
            elif db_type == VectorDBType.WEAVIATE:
                index_config["vectorizer"] = "none"  # Using external embeddings
                index_config["vector_index_type"] = "hnsw"
                if index.ef_construction:
                    index_config["ef_construction"] = index.ef_construction
                if index.max_connections:
                    index_config["max_connections"] = index.max_connections
                    
            elif db_type == VectorDBType.QDRANT:
                index_config["hnsw_config"] = {
                    "m": index.max_connections or 16,
                    "ef_construct": index.ef_construction or 100
                }
                index_config["quantization"] = {
                    "scalar": {
                        "type": "int8",
                        "always_ram": True
                    }
                }
            
            base_config["indexes"].append(index_config)
        
        return base_config