from typing import List, Dict, Any, Optional
import re
import hashlib
from farfan.microservices.tracing import TraceManager, TraceEventType
from tracing.decorators import trace_pipeline_stage


class ChunkExtractor:
    def __init__(self, default_chunk_size: int = 512, overlap: int = 50):
        self.default_chunk_size = default_chunk_size
        self.overlap = overlap
        self.trace_manager = TraceManager()
    
    @trace_pipeline_stage("chunk_extraction")
    def extract_chunks(self, document_data: Dict[str, Any], chunk_size: Optional[int] = None) -> List[Dict[str, Any]]:
        """Extract text chunks from document with trace lineage."""
        chunk_size = chunk_size or self.default_chunk_size
        content = document_data.get("content", "")
        source_trace_id = document_data.get("trace_id")
        
        if not content:
            return []
        
        # Split content into chunks
        chunks = self._split_text(content, chunk_size)
        
        chunk_results = []
        for i, chunk_text in enumerate(chunks):
            # Create trace for each chunk
            parent_trace_id = self.trace_manager.get_current_trace_id()
            
            with self.trace_manager.trace_context(
                TraceEventType.CHUNK_EXTRACTION,
                parent_trace_id,
                {
                    "chunk_index": i,
                    "chunk_size": len(chunk_text),
                    "source_document": document_data.get("path"),
                    "source_section": document_data.get("section", "full_document")
                }
            ) as chunk_trace_id:
                
                chunk_id = hashlib.md5(f"{document_data.get('document_id', '')}_{i}_{chunk_text[:50]}".encode()).hexdigest()
                
                # Update lineage from source document
                if source_trace_id:
                    try:
                        self.trace_manager.update_lineage(source_trace_id, chunk_ids=[chunk_id])
                    except ValueError:
                        pass  # Source lineage might not exist
                
                # Create new lineage for chunk
                if source_trace_id:
                    source_lineage = self.trace_manager.get_lineage(source_trace_id)
                    if source_lineage:
                        self.trace_manager.create_lineage(
                            trace_id=chunk_trace_id,
                            source_document=source_lineage.source_document,
                            document_section=source_lineage.document_section
                        )
                        self.trace_manager.update_lineage(chunk_trace_id, chunk_ids=[chunk_id])
                
                chunk_results.append({
                    "chunk_id": chunk_id,
                    "chunk_index": i,
                    "text": chunk_text,
                    "start_char": i * (chunk_size - self.overlap),
                    "end_char": i * (chunk_size - self.overlap) + len(chunk_text),
                    "source_document_id": document_data.get("document_id"),
                    "source_path": document_data.get("path"),
                    "source_section": document_data.get("section"),
                    "trace_id": chunk_trace_id,
                    "source_trace_id": source_trace_id
                })
        
        return chunk_results
    
    @trace_pipeline_stage("chunk_extraction")
    def extract_semantic_chunks(self, document_data: Dict[str, Any], min_chunk_size: int = 100) -> List[Dict[str, Any]]:
        """Extract chunks based on semantic boundaries (paragraphs, sentences)."""
        content = document_data.get("content", "")
        source_trace_id = document_data.get("trace_id")
        
        if not content:
            return []
        
        # Split by paragraphs first, then by sentences if needed
        paragraphs = self._split_by_paragraphs(content)
        chunks = []
        
        for paragraph in paragraphs:
            if len(paragraph) <= min_chunk_size:
                # Paragraph is small enough, use as-is
                chunks.append(paragraph)
            else:
                # Split large paragraphs by sentences
                sentences = self._split_by_sentences(paragraph)
                current_chunk = ""
                
                for sentence in sentences:
                    if len(current_chunk + sentence) <= self.default_chunk_size:
                        current_chunk += sentence + " "
                    else:
                        if current_chunk:
                            chunks.append(current_chunk.strip())
                        current_chunk = sentence + " "
                
                if current_chunk:
                    chunks.append(current_chunk.strip())
        
        chunk_results = []
        char_position = 0
        
        for i, chunk_text in enumerate(chunks):
            if not chunk_text.strip():
                continue
            
            parent_trace_id = self.trace_manager.get_current_trace_id()
            
            with self.trace_manager.trace_context(
                TraceEventType.CHUNK_EXTRACTION,
                parent_trace_id,
                {
                    "chunk_type": "semantic",
                    "chunk_index": i,
                    "chunk_size": len(chunk_text),
                    "source_document": document_data.get("path"),
                    "source_section": document_data.get("section", "full_document")
                }
            ) as chunk_trace_id:
                
                chunk_id = hashlib.md5(f"{document_data.get('document_id', '')}_{i}_{chunk_text[:50]}".encode()).hexdigest()
                
                # Update lineage
                if source_trace_id:
                    try:
                        self.trace_manager.update_lineage(source_trace_id, chunk_ids=[chunk_id])
                    except ValueError:
                        pass
                
                if source_trace_id:
                    source_lineage = self.trace_manager.get_lineage(source_trace_id)
                    if source_lineage:
                        self.trace_manager.create_lineage(
                            trace_id=chunk_trace_id,
                            source_document=source_lineage.source_document,
                            document_section=source_lineage.document_section
                        )
                        self.trace_manager.update_lineage(chunk_trace_id, chunk_ids=[chunk_id])
                
                chunk_results.append({
                    "chunk_id": chunk_id,
                    "chunk_index": i,
                    "text": chunk_text,
                    "start_char": char_position,
                    "end_char": char_position + len(chunk_text),
                    "chunk_type": "semantic",
                    "source_document_id": document_data.get("document_id"),
                    "source_path": document_data.get("path"),
                    "source_section": document_data.get("section"),
                    "trace_id": chunk_trace_id,
                    "source_trace_id": source_trace_id
                })
                
                char_position += len(chunk_text)
        
        return chunk_results
    
    def _split_text(self, text: str, chunk_size: int) -> List[str]:
        """Split text into fixed-size chunks with overlap."""
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            
            # Try to break at word boundary if not at end of text
            if end < len(text):
                last_space = chunk.rfind(' ')
                if last_space > chunk_size * 0.8:  # Only break at word if it's not too far back
                    chunk = chunk[:last_space]
                    end = start + last_space
            
            chunks.append(chunk.strip())
            start = max(start + chunk_size - self.overlap, end)
        
        return [chunk for chunk in chunks if chunk]
    
    def _split_by_paragraphs(self, text: str) -> List[str]:
        """Split text by paragraph boundaries."""
        paragraphs = re.split(r'\n\s*\n', text)
        return [p.strip() for p in paragraphs if p.strip()]
    
    def _split_by_sentences(self, text: str) -> List[str]:
        """Split text by sentence boundaries."""
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]