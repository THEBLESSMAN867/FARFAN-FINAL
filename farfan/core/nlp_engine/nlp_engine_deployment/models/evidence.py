from typing import Dict, List, Optional, Any
from enum import Enum
from uuid import UUID

import numpy as np
from pydantic import Field, HttpUrl, validator

from .base import BaseModel


class EvidenceType(str, Enum):
    """Types of evidence content."""
    TEXT = "text"
    NUMERICAL = "numerical"
    REGULATORY = "regulatory"
    POLICY = "policy"
    TECHNICAL = "technical"
    PROCEDURAL = "procedural"
    STRATEGIC = "strategic"


class ContentFormat(str, Enum):
    """Content format types."""
    PLAIN_TEXT = "plain_text"
    MARKDOWN = "markdown"
    HTML = "html"
    STRUCTURED_DATA = "structured_data"
    MIXED = "mixed"


class ExtractionMethod(str, Enum):
    """Evidence extraction methods."""
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    HYBRID = "hybrid"
    AI_ASSISTED = "ai_assisted"


class PageReference(BaseModel):
    """Reference to specific pages in a document."""
    
    page_number: int = Field(..., ge=1, description="Page number (1-based)")
    start_line: Optional[int] = Field(None, ge=1, description="Starting line number")
    end_line: Optional[int] = Field(None, ge=1, description="Ending line number")
    section_title: Optional[str] = Field(None, description="Section or heading title")
    paragraph_index: Optional[int] = Field(None, ge=0, description="Paragraph index within page")
    
    @validator('end_line')
    def validate_line_order(cls, v, values):
        """Ensure end line is after start line."""
        start_line = values.get('start_line')
        if v and start_line and v < start_line:
            raise ValueError('End line must be greater than or equal to start line')
        return v


class SourceMetadata(BaseModel):
    """Metadata about the source of evidence."""
    
    # Document identification
    document_id: str = Field(..., description="Source document identifier")
    document_title: str = Field(..., description="Source document title")
    document_url: Optional[HttpUrl] = Field(None, description="Source document URL")
    
    # Source details
    organization: Optional[str] = Field(None, description="Publishing organization")
    author: Optional[str] = Field(None, description="Document author")
    publication_date: Optional[str] = Field(None, description="Publication date")
    version: Optional[str] = Field(None, description="Document version")
    
    # Location within source
    page_references: List[PageReference] = Field(default_factory=list, description="Page references")
    chapter: Optional[str] = Field(None, description="Chapter or section")
    subsection: Optional[str] = Field(None, description="Subsection identifier")
    
    # Extraction metadata
    extraction_method: ExtractionMethod = Field(..., description="Method used to extract evidence")
    extraction_timestamp: str = Field(..., description="ISO timestamp of extraction")
    extraction_tool: Optional[str] = Field(None, description="Tool used for extraction")
    extraction_confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in extraction")
    
    # Context information
    surrounding_context: Optional[str] = Field(None, description="Surrounding text context")
    document_section_type: Optional[str] = Field(None, description="Type of document section")


class SemanticEmbedding(BaseModel):
    """Semantic embedding representation."""
    
    # Embedding data
    vector: List[float] = Field(..., description="Dense vector representation")
    model_name: str = Field(..., description="Embedding model used")
    model_version: str = Field(..., description="Version of the embedding model")
    dimensionality: int = Field(..., gt=0, description="Vector dimensionality")
    
    # Embedding metadata
    embedding_timestamp: str = Field(..., description="ISO timestamp when embedding was created")
    preprocessing_steps: List[str] = Field(default_factory=list, description="Applied preprocessing steps")
    normalization_applied: bool = Field(default=True, description="Whether vector is normalized")
    
    # Quality metrics
    embedding_quality_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Quality assessment")
    semantic_density: Optional[float] = Field(None, ge=0.0, description="Semantic information density")
    
    @validator('vector')
    def validate_vector_dimensionality(cls, v, values):
        """Ensure vector matches declared dimensionality."""
        dimensionality = values.get('dimensionality')
        if dimensionality and len(v) != dimensionality:
            raise ValueError(f'Vector length {len(v)} does not match dimensionality {dimensionality}')
        return v
    
    @validator('vector')
    def validate_vector_normalization(cls, v, values):
        """Validate vector normalization if specified."""
        normalization_applied = values.get('normalization_applied', True)
        if normalization_applied and v:
            norm = np.linalg.norm(v)
            if abs(norm - 1.0) > 1e-6:
                raise ValueError('Vector should be normalized when normalization_applied=True')
        return v
    
    def calculate_similarity(self, other: 'SemanticEmbedding', method: str = 'cosine') -> float:
        """Calculate similarity with another embedding."""
        if method == 'cosine':
            return np.dot(self.vector, other.vector)
        elif method == 'euclidean':
            return float(np.linalg.norm(np.array(self.vector) - np.array(other.vector)))
        else:
            raise ValueError(f'Unsupported similarity method: {method}')


class Evidence(BaseModel):
    """Core evidence model with content, metadata, and semantic representation."""
    
    # Content information
    content: str = Field(..., min_length=1, description="Evidence content text")
    content_type: EvidenceType = Field(..., description="Type of evidence content")
    content_format: ContentFormat = Field(default=ContentFormat.PLAIN_TEXT, description="Format of the content")
    content_language: str = Field(default="es", regex=r"^[a-z]{2}$", description="ISO 639-1 language code")
    
    # Content metrics
    word_count: int = Field(..., ge=1, description="Number of words in content")
    character_count: int = Field(..., ge=1, description="Number of characters in content")
    sentence_count: Optional[int] = Field(None, ge=1, description="Number of sentences")
    
    # Source information
    source_metadata: SourceMetadata = Field(..., description="Source document metadata")
    
    # Semantic representation
    semantic_embeddings: List[SemanticEmbedding] = Field(
        default_factory=list, 
        description="Semantic vector embeddings"
    )
    
    # Classification and tagging
    topics: List[str] = Field(default_factory=list, description="Identified topics")
    keywords: List[str] = Field(default_factory=list, description="Extracted keywords")
    entities: List[Dict[str, str]] = Field(default_factory=list, description="Named entities")
    sentiment_score: Optional[float] = Field(None, ge=-1.0, le=1.0, description="Sentiment analysis score")
    
    # Quality indicators
    relevance_score: float = Field(..., ge=0.0, le=1.0, description="Relevance score")
    credibility_score: float = Field(..., ge=0.0, le=1.0, description="Source credibility score")
    completeness_score: float = Field(..., ge=0.0, le=1.0, description="Content completeness score")
    
    # Processing metadata
    processed_content: Optional[str] = Field(None, description="Processed/cleaned content")
    processing_notes: List[str] = Field(default_factory=list, description="Processing notes and warnings")
    
    # Relationships
    related_evidence_ids: List[UUID] = Field(default_factory=list, description="IDs of related evidence")
    parent_evidence_id: Optional[UUID] = Field(None, description="Parent evidence if this is a fragment")
    child_evidence_ids: List[UUID] = Field(default_factory=list, description="Child evidence fragments")
    
    # Custom attributes
    custom_attributes: Dict[str, Any] = Field(default_factory=dict, description="Additional attributes")
    
    @validator('word_count')
    def validate_word_count(cls, v, values):
        """Validate word count against content."""
        content = values.get('content', '')
        if content:
            actual_word_count = len(content.split())
            if abs(v - actual_word_count) > max(1, actual_word_count * 0.1):  # Allow 10% tolerance
                raise ValueError(f'Word count {v} does not match actual content word count {actual_word_count}')
        return v
    
    @validator('character_count')
    def validate_character_count(cls, v, values):
        """Validate character count against content."""
        content = values.get('content', '')
        if content and v != len(content):
            raise ValueError(f'Character count {v} does not match actual content length {len(content)}')
        return v
    
    def get_primary_embedding(self) -> Optional[SemanticEmbedding]:
        """Get the primary semantic embedding (most recent or highest quality)."""
        if not self.semantic_embeddings:
            return None
        
        # Prefer embeddings with quality scores
        quality_embeddings = [emb for emb in self.semantic_embeddings if emb.embedding_quality_score is not None]
        if quality_embeddings:
            return max(quality_embeddings, key=lambda x: x.embedding_quality_score)
        
        # Fall back to most recent
        return max(self.semantic_embeddings, key=lambda x: x.embedding_timestamp)
    
    def add_semantic_embedding(self, embedding: SemanticEmbedding) -> None:
        """Add a new semantic embedding."""
        self.semantic_embeddings.append(embedding)
        self.update_timestamp()
    
    def get_content_summary(self, max_length: int = 200) -> str:
        """Get a truncated content summary."""
        if len(self.content) <= max_length:
            return self.content
        return self.content[:max_length].rsplit(' ', 1)[0] + "..."
    
    def calculate_composite_quality_score(self) -> float:
        """Calculate composite quality score from individual metrics."""
        scores = [self.relevance_score, self.credibility_score, self.completeness_score]
        return np.mean(scores)
    
    def dict_for_vector_db(self) -> Dict[str, Any]:
        """Export model data optimized for vector database storage."""
        data = super().dict_for_vector_db()
        
        # Include primary embedding vector for similarity search
        primary_embedding = self.get_primary_embedding()
        if primary_embedding:
            data['embedding_vector'] = primary_embedding.vector
            data['embedding_model'] = primary_embedding.model_name
        
        # Flatten source metadata for easier querying
        data['source_document_id'] = self.source_metadata.document_id
        data['source_document_title'] = self.source_metadata.document_title
        data['source_organization'] = self.source_metadata.organization
        
        # Add searchable content summary
        data['content_summary'] = self.get_content_summary()
        data['composite_quality_score'] = self.calculate_composite_quality_score()
        
        return data