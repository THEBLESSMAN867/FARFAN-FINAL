"""
Context expansion module for retrieving neighboring text segments.
"""

from typing import Dict, List, Optional, Any, Union
import logging
from dataclasses import dataclass

from .evidence_types import EvidenceChunk, ContextualEvidence


class ContextExpander:
    """
    Retrieves neighboring text segments around evidence chunks to provide 
    richer semantic context during re-ranking.
    """
    
    def __init__(
        self,
        context_window_size: int = 3,
        max_context_chars: int = 500,
        document_store: Optional[Dict[str, Any]] = None,
        chunk_store: Optional[Dict[str, List[str]]] = None
    ):
        """
        Initialize the context expander.
        
        Args:
            context_window_size: Number of adjacent chunks to retrieve on each side
            max_context_chars: Maximum characters per context segment
            document_store: Optional document storage for retrieving context
            chunk_store: Optional pre-chunked document store
        """
        self.context_window_size = context_window_size
        self.max_context_chars = max_context_chars
        self.document_store = document_store or {}
        self.chunk_store = chunk_store or {}
        self.logger = logging.getLogger(__name__)
    
    def expand_context(
        self, 
        evidence_chunk: EvidenceChunk,
        custom_window_size: Optional[int] = None
    ) -> ContextualEvidence:
        """
        Expand context for a single evidence chunk.
        
        Args:
            evidence_chunk: The original evidence chunk
            custom_window_size: Override default window size
            
        Returns:
            ContextualEvidence with expanded context
        """
        window_size = custom_window_size or self.context_window_size
        
        preceding_context = self._get_preceding_context(
            evidence_chunk, window_size
        )
        following_context = self._get_following_context(
            evidence_chunk, window_size
        )
        
        return ContextualEvidence(
            original_chunk=evidence_chunk,
            preceding_context=preceding_context,
            following_context=following_context,
            context_window_size=window_size
        )
    
    def expand_batch_context(
        self, 
        evidence_chunks: List[EvidenceChunk],
        custom_window_size: Optional[int] = None
    ) -> List[ContextualEvidence]:
        """
        Expand context for multiple evidence chunks efficiently.
        
        Args:
            evidence_chunks: List of evidence chunks
            custom_window_size: Override default window size
            
        Returns:
            List of ContextualEvidence objects
        """
        return [
            self.expand_context(chunk, custom_window_size)
            for chunk in evidence_chunks
        ]
    
    def _get_preceding_context(
        self, 
        evidence_chunk: EvidenceChunk, 
        window_size: int
    ) -> List[str]:
        """Get preceding context segments."""
        if not evidence_chunk.document_id or evidence_chunk.position is None:
            return []
        
        document_chunks = self._get_document_chunks(evidence_chunk.document_id)
        if not document_chunks:
            return []
        
        start_pos = max(0, evidence_chunk.position - window_size)
        end_pos = evidence_chunk.position
        
        context = []
        for i in range(start_pos, end_pos):
            if i < len(document_chunks):
                chunk_text = self._truncate_text(document_chunks[i])
                context.append(chunk_text)
        
        return context
    
    def _get_following_context(
        self, 
        evidence_chunk: EvidenceChunk, 
        window_size: int
    ) -> List[str]:
        """Get following context segments."""
        if not evidence_chunk.document_id or evidence_chunk.position is None:
            return []
        
        document_chunks = self._get_document_chunks(evidence_chunk.document_id)
        if not document_chunks:
            return []
        
        start_pos = evidence_chunk.position + 1
        end_pos = min(len(document_chunks), start_pos + window_size)
        
        context = []
        for i in range(start_pos, end_pos):
            if i < len(document_chunks):
                chunk_text = self._truncate_text(document_chunks[i])
                context.append(chunk_text)
        
        return context
    
    def _get_document_chunks(self, document_id: str) -> List[str]:
        """Retrieve chunks for a specific document."""
        if document_id in self.chunk_store:
            return self.chunk_store[document_id]
        
        if document_id in self.document_store:
            document_text = self.document_store[document_id]
            return self._chunk_document(document_text)
        
        self.logger.warning(f"No chunks found for document: {document_id}")
        return []
    
    def _chunk_document(self, text: str, chunk_size: int = 300) -> List[str]:
        """Simple document chunking fallback."""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)
        
        return chunks
    
    def _truncate_text(self, text: str) -> str:
        """Truncate text to maximum context characters."""
        if len(text) <= self.max_context_chars:
            return text
        
        truncated = text[:self.max_context_chars]
        last_space = truncated.rfind(' ')
        
        if last_space > self.max_context_chars * 0.8:
            return truncated[:last_space] + "..."
        
        return truncated + "..."
    
    def update_stores(
        self,
        document_store: Optional[Dict[str, Any]] = None,
        chunk_store: Optional[Dict[str, List[str]]] = None
    ):
        """Update the document and chunk stores."""
        if document_store:
            self.document_store.update(document_store)
        if chunk_store:
            self.chunk_store.update(chunk_store)