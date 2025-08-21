from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum

from pydantic import Field, HttpUrl, validator

from .base import BaseModel


class DocumentType(str, Enum):
    """Supported document types."""
    PDF = "pdf"
    WORD = "word"
    TEXT = "text"
    HTML = "html"
    XML = "xml"
    JSON = "json"


class ProcessingStatus(str, Enum):
    """Document processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    ARCHIVED = "archived"


class Metadata(BaseModel):
    """Document metadata and processing information."""
    
    # Document identification
    document_id: str = Field(..., description="Unique document identifier")
    title: str = Field(..., min_length=1, max_length=500, description="Document title")
    filename: Optional[str] = Field(None, description="Original filename")
    
    # Document properties
    document_type: DocumentType = Field(..., description="Type of document")
    language: str = Field("es", regex=r"^[a-z]{2}$", description="ISO 639-1 language code")
    page_count: Optional[int] = Field(None, ge=0, description="Number of pages")
    word_count: Optional[int] = Field(None, ge=0, description="Total word count")
    character_count: Optional[int] = Field(None, ge=0, description="Total character count")
    
    # Source information
    source_url: Optional[HttpUrl] = Field(None, description="Source URL if available")
    source_system: Optional[str] = Field(None, description="Originating system")
    author: Optional[str] = Field(None, description="Document author")
    organization: Optional[str] = Field(None, description="Publishing organization")
    publication_date: Optional[datetime] = Field(None, description="Original publication date")
    
    # Processing information
    processing_status: ProcessingStatus = Field(default=ProcessingStatus.PENDING)
    processing_started_at: Optional[datetime] = Field(None, description="Processing start time")
    processing_completed_at: Optional[datetime] = Field(None, description="Processing completion time")
    processing_duration_seconds: Optional[float] = Field(None, ge=0, description="Processing duration")
    processing_errors: List[str] = Field(default_factory=list, description="Processing error messages")
    
    # Technical metadata
    file_size_bytes: Optional[int] = Field(None, ge=0, description="File size in bytes")
    checksum_md5: Optional[str] = Field(None, regex=r"^[a-f0-9]{32}$", description="MD5 checksum")
    checksum_sha256: Optional[str] = Field(None, regex=r"^[a-f0-9]{64}$", description="SHA-256 checksum")
    
    # Classification tags
    tags: List[str] = Field(default_factory=list, description="Classification tags")
    categories: List[str] = Field(default_factory=list, description="Content categories")
    
    # Custom attributes
    custom_attributes: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    
    @validator('processing_completed_at')
    def validate_processing_completed(cls, v, values):
        """Ensure processing completion time is after start time."""
        if v and values.get('processing_started_at') and v < values['processing_started_at']:
            raise ValueError('Processing completion time must be after start time')
        return v
    
    @validator('processing_duration_seconds')
    def calculate_duration(cls, v, values):
        """Calculate processing duration if not provided."""
        if v is None:
            start = values.get('processing_started_at')
            end = values.get('processing_completed_at')
            if start and end:
                return (end - start).total_seconds()
        return v
    
    def mark_processing_started(self) -> None:
        """Mark document processing as started."""
        self.processing_status = ProcessingStatus.PROCESSING
        self.processing_started_at = datetime.utcnow()
        self.update_timestamp()
    
    def mark_processing_completed(self) -> None:
        """Mark document processing as completed."""
        self.processing_status = ProcessingStatus.COMPLETED
        self.processing_completed_at = datetime.utcnow()
        if self.processing_started_at:
            self.processing_duration_seconds = (
                self.processing_completed_at - self.processing_started_at
            ).total_seconds()
        self.update_timestamp()
    
    def mark_processing_failed(self, error_message: str) -> None:
        """Mark document processing as failed."""
        self.processing_status = ProcessingStatus.FAILED
        self.processing_errors.append(error_message)
        self.update_timestamp()