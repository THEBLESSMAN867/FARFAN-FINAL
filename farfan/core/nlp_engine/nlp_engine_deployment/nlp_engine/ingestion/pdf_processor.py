"""PDF document processing and ingestion."""
import io
from typing import List, Dict, Any, Optional
from datetime import datetime
import PyPDF2
from nlp_engine.models.document import Document, DocumentChunk
import uuid
import os


class PDFProcessor:
    """Handles PDF document ingestion and processing."""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 100):
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    async def ingest_pdf(self, file_path: str) -> Document:
        """Ingest a PDF file and create a Document object."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found: {file_path}")
        
        file_size = os.path.getsize(file_path)
        filename = os.path.basename(file_path)
        
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            content = ""
            metadata = {
                "pages": len(reader.pages),
                "title": reader.metadata.get("/Title", "") if reader.metadata else "",
                "author": reader.metadata.get("/Author", "") if reader.metadata else "",
            }
            
            for page in reader.pages:
                content += page.extract_text() + "\n"
        
        document = Document(
            id=str(uuid.uuid4()),
            filename=filename,
            content=content,
            file_path=file_path,
            file_size=file_size,
            mime_type="application/pdf",
            created_at=datetime.now(),
            processed_at=datetime.now(),
            metadata=metadata
        )
        
        # Create chunks
        document.chunks = self._create_chunks(document)
        return document
    
    def _create_chunks(self, document: Document) -> List[DocumentChunk]:
        """Create text chunks from document content."""
        chunks = []
        content = document.content
        
        start = 0
        chunk_index = 0
        
        while start < len(content):
            end = min(start + self.chunk_size, len(content))
            
            # Try to break at word boundary
            if end < len(content):
                last_space = content.rfind(' ', start, end)
                if last_space > start:
                    end = last_space
            
            chunk_content = content[start:end].strip()
            
            if chunk_content:
                chunk = DocumentChunk(
                    id=str(uuid.uuid4()),
                    document_id=document.id,
                    content=chunk_content,
                    chunk_index=chunk_index,
                    start_position=start,
                    end_position=end,
                    metadata={"document_filename": document.filename}
                )
                chunks.append(chunk)
                chunk_index += 1
            
            start = max(start + self.chunk_size - self.overlap, end)
        
        return chunks