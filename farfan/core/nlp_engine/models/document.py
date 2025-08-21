"""Document data models."""
from dataclasses import dataclass
from typing import List, Dict, Optional, Any
from datetime import datetime
import uuid


@dataclass
class DocumentChunk:
    """Represents a chunk of text from a document."""
    id: str
    document_id: str
    content: str
    chunk_index: int
    start_position: int
    end_position: int
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())


@dataclass
class Document:
    """Represents a processed document."""
    id: str
    filename: str
    content: str
    file_path: str
    file_size: int
    mime_type: str
    created_at: datetime
    processed_at: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None
    chunks: Optional[List[DocumentChunk]] = None
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if self.metadata is None:
            self.metadata = {}
        if self.chunks is None:
            self.chunks = []


@dataclass
class QueryResult:
    """Represents search results for a query."""
    query: str
    documents: List[Document]
    chunks: List[DocumentChunk]
    scores: List[float]
    total_results: int
    execution_time: float
    metadata: Dict[str, Any]