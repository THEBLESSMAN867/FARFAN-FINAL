"""Text processing and document ingestion components."""

import re
from typing import List, Dict, Any
from datetime import datetime
import hashlib
from .data_models import Document, Chunk


class TextProcessor:
    """Handles text cleaning and preprocessing."""
    
    def __init__(self, remove_stopwords: bool = True):
        self.remove_stopwords = remove_stopwords
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep punctuation
        text = re.sub(r'[^\w\s\.\!\?\,\;\:\-]', ' ', text)
        
        return text.strip()
    
    def preprocess(self, text: str) -> str:
        """Full preprocessing pipeline."""
        text = self.clean_text(text)
        return text


class SemanticChunker:
    """Splits documents into semantic chunks."""
    
    def __init__(self, max_chunk_size: int = 500, overlap_size: int = 50):
        self.max_chunk_size = max_chunk_size
        self.overlap_size = overlap_size
    
    def chunk_document(self, document: Document) -> List[Chunk]:
        """Split document into chunks."""
        if not document.content:
            return []
        
        chunks = []
        text = document.content
        
        # Simple sentence-based chunking
        sentences = re.split(r'[.!?]+', text)
        
        current_chunk = ""
        start_pos = 0
        
        for i, sentence in enumerate(sentences):
            sentence = sentence.strip()
            if not sentence:
                continue
                
            if len(current_chunk) + len(sentence) > self.max_chunk_size and current_chunk:
                # Create chunk
                chunk_id = self._generate_chunk_id(document.id, len(chunks))
                chunks.append(Chunk(
                    id=chunk_id,
                    document_id=document.id,
                    content=current_chunk.strip(),
                    start_pos=start_pos,
                    end_pos=start_pos + len(current_chunk),
                    metadata={"sentence_count": current_chunk.count('.') + current_chunk.count('!') + current_chunk.count('?')}
                ))
                
                # Start new chunk with overlap
                overlap_text = self._get_overlap(current_chunk)
                current_chunk = overlap_text + " " + sentence
                start_pos = start_pos + len(current_chunk) - len(overlap_text) - len(sentence) - 1
            else:
                current_chunk += " " + sentence if current_chunk else sentence
        
        # Add final chunk
        if current_chunk.strip():
            chunk_id = self._generate_chunk_id(document.id, len(chunks))
            chunks.append(Chunk(
                id=chunk_id,
                document_id=document.id,
                content=current_chunk.strip(),
                start_pos=start_pos,
                end_pos=start_pos + len(current_chunk),
                metadata={"sentence_count": current_chunk.count('.') + current_chunk.count('!') + current_chunk.count('?')}
            ))
        
        return chunks
    
    def _generate_chunk_id(self, doc_id: str, chunk_index: int) -> str:
        """Generate unique chunk ID."""
        return f"{doc_id}_chunk_{chunk_index}"
    
    def _get_overlap(self, text: str) -> str:
        """Get overlap text for continuity."""
        words = text.split()
        if len(words) <= self.overlap_size:
            return text
        return " ".join(words[-self.overlap_size:])


class PDFIngester:
    """Handles PDF document ingestion."""
    
    def __init__(self):
        self.text_processor = TextProcessor()
    
    def ingest_pdf(self, file_path: str, metadata: Dict[str, Any] = None) -> Document:
        """Ingest PDF file and create Document."""
        if metadata is None:
            metadata = {}
        
        # Mock PDF extraction - in real implementation would use PyPDF2 or similar
        doc_id = self._generate_document_id(file_path)
        
        # Simulate PDF text extraction
        content = f"Mock PDF content from {file_path}"
        
        metadata.update({
            "file_type": "pdf",
            "file_path": file_path,
            "extraction_method": "mock"
        })
        
        return Document(
            id=doc_id,
            content=self.text_processor.preprocess(content),
            metadata=metadata,
            created_at=datetime.now(),
            file_path=file_path
        )
    
    def _generate_document_id(self, file_path: str) -> str:
        """Generate unique document ID from file path."""
        return hashlib.md5(file_path.encode()).hexdigest()[:16]