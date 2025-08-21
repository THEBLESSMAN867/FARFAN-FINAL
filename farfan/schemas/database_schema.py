from typing import Dict, List, Any, Optional
from enum import Enum

from pydantic import BaseModel, Field

from models import Evidence, Metadata, Scoring, NormativeReference


class IndexType(str, Enum):
    """Database index types."""
    BTREE = "btree"
    HASH = "hash"
    GIN = "gin"  # Generalized Inverted Index (PostgreSQL)
    GIST = "gist"  # Generalized Search Tree (PostgreSQL)
    FULLTEXT = "fulltext"


class FieldDefinition(BaseModel):
    """Database field definition."""
    
    name: str = Field(..., description="Field name")
    type: str = Field(..., description="Database field type")
    nullable: bool = Field(default=True, description="Whether field can be null")
    primary_key: bool = Field(default=False, description="Whether field is primary key")
    foreign_key: Optional[str] = Field(None, description="Foreign key reference (table.field)")
    unique: bool = Field(default=False, description="Whether field must be unique")
    indexed: bool = Field(default=False, description="Whether field should be indexed")
    index_type: Optional[IndexType] = Field(None, description="Type of index to create")
    default_value: Optional[Any] = Field(None, description="Default value")
    constraints: List[str] = Field(default_factory=list, description="Additional constraints")


class TableDefinition(BaseModel):
    """Database table definition."""
    
    name: str = Field(..., description="Table name")
    fields: List[FieldDefinition] = Field(..., description="Field definitions")
    indexes: List[Dict[str, Any]] = Field(default_factory=list, description="Additional indexes")
    constraints: List[str] = Field(default_factory=list, description="Table constraints")
    partitioning: Optional[Dict[str, Any]] = Field(None, description="Partitioning configuration")


class DatabaseSchema(BaseModel):
    """Complete database schema definition."""
    
    tables: List[TableDefinition] = Field(default_factory=list)
    version: str = Field(default="1.0.0", description="Schema version")
    
    def __init__(self, **data):
        super().__init__(**data)
        self._initialize_schema()
    
    def _initialize_schema(self):
        """Initialize the database schema from Pydantic models."""
        
        # Evidence table
        evidence_table = TableDefinition(
            name="evidence",
            fields=[
                FieldDefinition(name="id", type="UUID", nullable=False, primary_key=True),
                FieldDefinition(name="created_at", type="TIMESTAMP", nullable=False, indexed=True),
                FieldDefinition(name="updated_at", type="TIMESTAMP", nullable=True, indexed=True),
                FieldDefinition(name="version", type="INTEGER", nullable=False, default_value=1),
                
                # Content fields
                FieldDefinition(name="content", type="TEXT", nullable=False),
                FieldDefinition(name="content_type", type="VARCHAR(50)", nullable=False, indexed=True),
                FieldDefinition(name="content_format", type="VARCHAR(50)", nullable=False),
                FieldDefinition(name="content_language", type="VARCHAR(2)", nullable=False, indexed=True),
                FieldDefinition(name="word_count", type="INTEGER", nullable=False),
                FieldDefinition(name="character_count", type="INTEGER", nullable=False),
                FieldDefinition(name="sentence_count", type="INTEGER", nullable=True),
                
                # Source metadata (embedded JSON)
                FieldDefinition(name="source_metadata", type="JSONB", nullable=False, index_type=IndexType.GIN),
                
                # Classification
                FieldDefinition(name="topics", type="TEXT[]", nullable=True, index_type=IndexType.GIN),
                FieldDefinition(name="keywords", type="TEXT[]", nullable=True, index_type=IndexType.GIN),
                FieldDefinition(name="entities", type="JSONB", nullable=True, index_type=IndexType.GIN),
                FieldDefinition(name="sentiment_score", type="DECIMAL(3,2)", nullable=True),
                
                # Quality scores
                FieldDefinition(name="relevance_score", type="DECIMAL(3,2)", nullable=False, indexed=True),
                FieldDefinition(name="credibility_score", type="DECIMAL(3,2)", nullable=False, indexed=True),
                FieldDefinition(name="completeness_score", type="DECIMAL(3,2)", nullable=False, indexed=True),
                
                # Processed content
                FieldDefinition(name="processed_content", type="TEXT", nullable=True),
                FieldDefinition(name="processing_notes", type="TEXT[]", nullable=True),
                
                # Relationships
                FieldDefinition(name="related_evidence_ids", type="UUID[]", nullable=True, index_type=IndexType.GIN),
                FieldDefinition(name="parent_evidence_id", type="UUID", nullable=True, foreign_key="evidence.id", indexed=True),
                FieldDefinition(name="child_evidence_ids", type="UUID[]", nullable=True, index_type=IndexType.GIN),
                
                # Custom attributes
                FieldDefinition(name="custom_attributes", type="JSONB", nullable=True, index_type=IndexType.GIN)
            ],
            indexes=[
                {"name": "idx_evidence_content_fulltext", "type": IndexType.FULLTEXT, "fields": ["content"]},
                {"name": "idx_evidence_quality_composite", "type": IndexType.BTREE, 
                 "fields": ["relevance_score", "credibility_score", "completeness_score"]},
                {"name": "idx_evidence_source_doc", "type": IndexType.BTREE, 
                 "expression": "(source_metadata->>'document_id')"}
            ]
        )
        
        # Metadata table
        metadata_table = TableDefinition(
            name="metadata", 
            fields=[
                FieldDefinition(name="id", type="UUID", nullable=False, primary_key=True),
                FieldDefinition(name="created_at", type="TIMESTAMP", nullable=False, indexed=True),
                FieldDefinition(name="updated_at", type="TIMESTAMP", nullable=True, indexed=True),
                FieldDefinition(name="version", type="INTEGER", nullable=False, default_value=1),
                
                # Document identification
                FieldDefinition(name="document_id", type="VARCHAR(255)", nullable=False, unique=True, indexed=True),
                FieldDefinition(name="title", type="VARCHAR(500)", nullable=False, indexed=True),
                FieldDefinition(name="filename", type="VARCHAR(255)", nullable=True),
                
                # Document properties
                FieldDefinition(name="document_type", type="VARCHAR(50)", nullable=False, indexed=True),
                FieldDefinition(name="language", type="VARCHAR(2)", nullable=False, indexed=True),
                FieldDefinition(name="page_count", type="INTEGER", nullable=True),
                FieldDefinition(name="word_count", type="INTEGER", nullable=True),
                FieldDefinition(name="character_count", type="INTEGER", nullable=True),
                
                # Source information
                FieldDefinition(name="source_url", type="TEXT", nullable=True),
                FieldDefinition(name="source_system", type="VARCHAR(100)", nullable=True, indexed=True),
                FieldDefinition(name="author", type="VARCHAR(255)", nullable=True, indexed=True),
                FieldDefinition(name="organization", type="VARCHAR(255)", nullable=True, indexed=True),
                FieldDefinition(name="publication_date", type="TIMESTAMP", nullable=True, indexed=True),
                
                # Processing information
                FieldDefinition(name="processing_status", type="VARCHAR(50)", nullable=False, indexed=True),
                FieldDefinition(name="processing_started_at", type="TIMESTAMP", nullable=True, indexed=True),
                FieldDefinition(name="processing_completed_at", type="TIMESTAMP", nullable=True, indexed=True),
                FieldDefinition(name="processing_duration_seconds", type="DECIMAL(10,3)", nullable=True),
                FieldDefinition(name="processing_errors", type="TEXT[]", nullable=True),
                
                # Technical metadata
                FieldDefinition(name="file_size_bytes", type="BIGINT", nullable=True),
                FieldDefinition(name="checksum_md5", type="VARCHAR(32)", nullable=True, indexed=True),
                FieldDefinition(name="checksum_sha256", type="VARCHAR(64)", nullable=True, indexed=True),
                
                # Classification
                FieldDefinition(name="tags", type="TEXT[]", nullable=True, index_type=IndexType.GIN),
                FieldDefinition(name="categories", type="TEXT[]", nullable=True, index_type=IndexType.GIN),
                
                # Custom attributes
                FieldDefinition(name="custom_attributes", type="JSONB", nullable=True, index_type=IndexType.GIN)
            ],
            indexes=[
                {"name": "idx_metadata_title_fulltext", "type": IndexType.FULLTEXT, "fields": ["title"]},
                {"name": "idx_metadata_processing", "type": IndexType.BTREE,
                 "fields": ["processing_status", "processing_started_at"]}
            ]
        )
        
        # Scoring table
        scoring_table = TableDefinition(
            name="scoring",
            fields=[
                FieldDefinition(name="id", type="UUID", nullable=False, primary_key=True),
                FieldDefinition(name="created_at", type="TIMESTAMP", nullable=False, indexed=True),
                FieldDefinition(name="updated_at", type="TIMESTAMP", nullable=True, indexed=True),
                FieldDefinition(name="version", type="INTEGER", nullable=False, default_value=1),
                
                # Foreign key
                FieldDefinition(name="evidence_id", type="UUID", nullable=False, 
                               foreign_key="evidence.id", indexed=True, unique=True),
                
                # Basic scoring
                FieldDefinition(name="scoring_method", type="VARCHAR(50)", nullable=False, indexed=True),
                FieldDefinition(name="confidence_level", type="VARCHAR(50)", nullable=False, indexed=True),
                
                # Method-specific scores (JSON)
                FieldDefinition(name="ahp_scores", type="JSONB", nullable=True, index_type=IndexType.GIN),
                FieldDefinition(name="topsis_scores", type="JSONB", nullable=True, index_type=IndexType.GIN),
                
                # Quality metrics (JSON)
                FieldDefinition(name="completeness_metrics", type="JSONB", nullable=False, index_type=IndexType.GIN),
                FieldDefinition(name="coherence_metrics", type="JSONB", nullable=False, index_type=IndexType.GIN),
                
                # Final scores
                FieldDefinition(name="final_score", type="DECIMAL(3,2)", nullable=False, indexed=True),
                FieldDefinition(name="quality_score", type="DECIMAL(3,2)", nullable=False, indexed=True),
                FieldDefinition(name="reliability_score", type="DECIMAL(3,2)", nullable=False, indexed=True),
                
                # Metadata
                FieldDefinition(name="criteria_used", type="TEXT[]", nullable=True, index_type=IndexType.GIN),
                FieldDefinition(name="weights_applied", type="JSONB", nullable=True),
                FieldDefinition(name="normalization_method", type="VARCHAR(100)", nullable=True),
                
                # Explanation
                FieldDefinition(name="scoring_rationale", type="TEXT", nullable=True),
                FieldDefinition(name="key_strengths", type="TEXT[]", nullable=True),
                FieldDefinition(name="key_weaknesses", type="TEXT[]", nullable=True),
                FieldDefinition(name="improvement_suggestions", type="TEXT[]", nullable=True)
            ],
            indexes=[
                {"name": "idx_scoring_composite", "type": IndexType.BTREE,
                 "fields": ["final_score", "quality_score", "reliability_score"]},
                {"name": "idx_scoring_method_confidence", "type": IndexType.BTREE,
                 "fields": ["scoring_method", "confidence_level"]}
            ]
        )
        
        # Normative Reference table
        normative_reference_table = TableDefinition(
            name="normative_reference",
            fields=[
                FieldDefinition(name="id", type="UUID", nullable=False, primary_key=True),
                FieldDefinition(name="created_at", type="TIMESTAMP", nullable=False, indexed=True),
                FieldDefinition(name="updated_at", type="TIMESTAMP", nullable=True, indexed=True),
                FieldDefinition(name="version", type="INTEGER", nullable=False, default_value=1),
                
                # Foreign key
                FieldDefinition(name="evidence_id", type="UUID", nullable=False,
                               foreign_key="evidence.id", indexed=True),
                
                # References (JSON arrays)
                FieldDefinition(name="decalogo_references", type="JSONB", nullable=True, index_type=IndexType.GIN),
                FieldDefinition(name="dnp_references", type="JSONB", nullable=True, index_type=IndexType.GIN),
                FieldDefinition(name="cross_reference_mappings", type="JSONB", nullable=True, index_type=IndexType.GIN),
                
                # Assessment scores
                FieldDefinition(name="overall_alignment_score", type="DECIMAL(3,2)", nullable=False, indexed=True),
                FieldDefinition(name="normative_completeness", type="DECIMAL(3,2)", nullable=False, indexed=True),
                FieldDefinition(name="consistency_score", type="DECIMAL(3,2)", nullable=False, indexed=True),
                
                # Gaps
                FieldDefinition(name="decalogo_gaps", type="TEXT[]", nullable=True, index_type=IndexType.GIN),
                FieldDefinition(name="dnp_gaps", type="TEXT[]", nullable=True, index_type=IndexType.GIN),
                FieldDefinition(name="critical_gaps", type="TEXT[]", nullable=True, index_type=IndexType.GIN),
                
                # Recommendations
                FieldDefinition(name="alignment_recommendations", type="TEXT[]", nullable=True),
                FieldDefinition(name="improvement_priorities", type="TEXT[]", nullable=True),
                
                # Metadata
                FieldDefinition(name="analysis_methodology", type="VARCHAR(100)", nullable=True),
                FieldDefinition(name="analyst_notes", type="TEXT[]", nullable=True),
                FieldDefinition(name="validation_status", type="VARCHAR(50)", nullable=True, indexed=True),
                FieldDefinition(name="last_review_date", type="TIMESTAMP", nullable=True, indexed=True),
                
                # Quality assurance
                FieldDefinition(name="review_comments", type="TEXT[]", nullable=True),
                FieldDefinition(name="approval_status", type="VARCHAR(50)", nullable=True, indexed=True),
                FieldDefinition(name="reviewer_id", type="VARCHAR(100)", nullable=True, indexed=True)
            ],
            indexes=[
                {"name": "idx_normative_alignment_composite", "type": IndexType.BTREE,
                 "fields": ["overall_alignment_score", "normative_completeness", "consistency_score"]},
                {"name": "idx_normative_decalogo_points", "type": IndexType.GIN,
                 "expression": "(decalogo_references->jsonb_path_query_array('$[*].point'))"},
                {"name": "idx_normative_dnp_elements", "type": IndexType.GIN,
                 "expression": "(dnp_references->jsonb_path_query_array('$[*].element'))"}
            ]
        )
        
        # Semantic Embeddings table (separate for optimization)
        embeddings_table = TableDefinition(
            name="semantic_embeddings",
            fields=[
                FieldDefinition(name="id", type="UUID", nullable=False, primary_key=True),
                FieldDefinition(name="evidence_id", type="UUID", nullable=False,
                               foreign_key="evidence.id", indexed=True),
                FieldDefinition(name="vector", type="VECTOR(768)", nullable=False),  # Assuming 768-dim embeddings
                FieldDefinition(name="model_name", type="VARCHAR(100)", nullable=False, indexed=True),
                FieldDefinition(name="model_version", type="VARCHAR(50)", nullable=False),
                FieldDefinition(name="dimensionality", type="INTEGER", nullable=False),
                FieldDefinition(name="embedding_timestamp", type="TIMESTAMP", nullable=False, indexed=True),
                FieldDefinition(name="preprocessing_steps", type="TEXT[]", nullable=True),
                FieldDefinition(name="normalization_applied", type="BOOLEAN", nullable=False, default_value=True),
                FieldDefinition(name="embedding_quality_score", type="DECIMAL(3,2)", nullable=True, indexed=True),
                FieldDefinition(name="semantic_density", type="DECIMAL(6,4)", nullable=True)
            ],
            indexes=[
                {"name": "idx_embeddings_vector", "type": "ivfflat", "fields": ["vector"]},  # For pgvector
                {"name": "idx_embeddings_model", "type": IndexType.BTREE, 
                 "fields": ["model_name", "model_version", "dimensionality"]}
            ]
        )
        
        self.tables = [
            evidence_table,
            metadata_table, 
            scoring_table,
            normative_reference_table,
            embeddings_table
        ]
    
    def get_table(self, name: str) -> Optional[TableDefinition]:
        """Get table definition by name."""
        for table in self.tables:
            if table.name == name:
                return table
        return None
    
    def get_foreign_key_relationships(self) -> List[Dict[str, str]]:
        """Get all foreign key relationships."""
        relationships = []
        for table in self.tables:
            for field in table.fields:
                if field.foreign_key:
                    relationships.append({
                        "source_table": table.name,
                        "source_field": field.name,
                        "target": field.foreign_key
                    })
        return relationships
    
    def generate_ddl(self, dialect: str = "postgresql") -> List[str]:
        """Generate DDL statements for the schema."""
        ddl_statements = []
        
        for table in self.tables:
            # CREATE TABLE statement
            fields_ddl = []
            for field in table.fields:
                field_ddl = f"{field.name} {field.type}"
                if not field.nullable:
                    field_ddl += " NOT NULL"
                if field.primary_key:
                    field_ddl += " PRIMARY KEY"
                if field.unique and not field.primary_key:
                    field_ddl += " UNIQUE"
                if field.default_value is not None:
                    field_ddl += f" DEFAULT {field.default_value}"
                fields_ddl.append(field_ddl)
            
            create_table = f"CREATE TABLE {table.name} (\n  " + ",\n  ".join(fields_ddl) + "\n);"
            ddl_statements.append(create_table)
            
            # CREATE INDEX statements
            for field in table.fields:
                if field.indexed and not field.primary_key:
                    index_type = field.index_type.value if field.index_type else "btree"
                    index_name = f"idx_{table.name}_{field.name}"
                    create_index = f"CREATE INDEX {index_name} ON {table.name} USING {index_type} ({field.name});"
                    ddl_statements.append(create_index)
            
            # Additional indexes
            for index in table.indexes:
                index_name = index["name"]
                index_type = index.get("type", IndexType.BTREE)
                if "fields" in index:
                    fields = ", ".join(index["fields"])
                    create_index = f"CREATE INDEX {index_name} ON {table.name} USING {index_type.value} ({fields});"
                elif "expression" in index:
                    expression = index["expression"]
                    create_index = f"CREATE INDEX {index_name} ON {table.name} USING {index_type.value} {expression};"
                ddl_statements.append(create_index)
            
            # Foreign key constraints
            for field in table.fields:
                if field.foreign_key:
                    constraint_name = f"fk_{table.name}_{field.name}"
                    alter_table = f"ALTER TABLE {table.name} ADD CONSTRAINT {constraint_name} FOREIGN KEY ({field.name}) REFERENCES {field.foreign_key};"
                    ddl_statements.append(alter_table)
        
        return ddl_statements