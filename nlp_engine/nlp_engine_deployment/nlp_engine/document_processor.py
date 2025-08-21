"""
Document processor with integrated traceability.
Handles document ingestion and chunking with complete audit trail.
"""

import hashlib
import time
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

from .traceability import TraceabilityManager, NodeType, ProcessingMetadata


@dataclass
class Document:
    """Document representation with metadata."""
    document_id: str
    content: str
    metadata: Dict[str, Any]
    source_path: Optional[str] = None
    ingestion_timestamp: Optional[datetime] = None


@dataclass
class DocumentChunk:
    """Document chunk with lineage information."""
    chunk_id: str
    document_id: str
    content: str
    chunk_index: int
    start_char: int
    end_char: int
    overlap_chars: int
    metadata: Dict[str, Any]


class DocumentProcessor:
    """Process documents with traceability integration."""
    
    def __init__(self, traceability_manager: TraceabilityManager, chunk_size: int = 1000, overlap: int = 100):
        self.traceability_manager = traceability_manager
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def ingest_document(
        self, 
        content: str, 
        metadata: Optional[Dict[str, Any]] = None,
        source_path: Optional[str] = None
    ) -> Tuple[Document, str]:
        """
        Ingest document and create traceability chain.
        
        Returns:
            Tuple of (Document, chain_id)
        """
        start_time = time.time()
        
        # Create document
        document_id = self._generate_document_id(content, source_path)
        document = Document(
            document_id=document_id,
            content=content,
            metadata=metadata or {},
            source_path=source_path,
            ingestion_timestamp=datetime.now()
        )
        
        # Start traceability chain
        chain_id = self.traceability_manager.start_provenance_chain(document_id)
        
        # Create ingestion node
        processing_metadata = ProcessingMetadata(
            step_name="document_ingestion",
            parameters={
                "source_path": source_path,
                "content_length": len(content),
                "metadata_keys": list(metadata.keys()) if metadata else []
            },
            execution_time_ms=(time.time() - start_time) * 1000
        )
        
        ingestion_node_id = self.traceability_manager.create_node(
            chain_id=chain_id,
            node_type=NodeType.DOCUMENT_INGESTION,
            content={
                "document_id": document_id,
                "content_preview": content[:200] + "..." if len(content) > 200 else content,
                "full_content_hash": hashlib.sha256(content.encode()).hexdigest(),
                "metadata": document.metadata,
                "source_path": source_path
            },
            parent_ids=[],
            metadata=processing_metadata,
            source_document_id=document_id
        )
        
        return document, chain_id
    
    def chunk_document(self, document: Document, chain_id: str) -> List[DocumentChunk]:
        """
        Chunk document and create traceability nodes for each chunk.
        
        Args:
            document: Document to chunk
            chain_id: Traceability chain ID
            
        Returns:
            List of DocumentChunk objects
        """
        start_time = time.time()
        
        # Get ingestion node to use as parent
        chain = self.traceability_manager.get_chain(chain_id)
        ingestion_nodes = [node for node in chain.nodes.values() 
                          if node.node_type == NodeType.DOCUMENT_INGESTION]
        
        if not ingestion_nodes:
            raise ValueError("No ingestion node found in chain")
        
        ingestion_node_id = ingestion_nodes[0].node_id
        
        chunks = []
        content = document.content
        
        for i, start_pos in enumerate(range(0, len(content), self.chunk_size - self.overlap)):
            end_pos = min(start_pos + self.chunk_size, len(content))
            chunk_content = content[start_pos:end_pos]
            
            # Skip empty chunks
            if not chunk_content.strip():
                continue
            
            chunk_id = f"{document.document_id}_chunk_{i}"
            
            chunk = DocumentChunk(
                chunk_id=chunk_id,
                document_id=document.document_id,
                content=chunk_content,
                chunk_index=i,
                start_char=start_pos,
                end_char=end_pos,
                overlap_chars=self.overlap if i > 0 else 0,
                metadata=document.metadata.copy()
            )
            
            chunks.append(chunk)
            
            # Create traceability node for chunk
            processing_metadata = ProcessingMetadata(
                step_name="document_chunking",
                parameters={
                    "chunk_size": self.chunk_size,
                    "overlap": self.overlap,
                    "chunk_index": i,
                    "start_char": start_pos,
                    "end_char": end_pos
                },
                execution_time_ms=0  # Will be updated after all chunks
            )
            
            self.traceability_manager.create_node(
                chain_id=chain_id,
                node_type=NodeType.DOCUMENT_CHUNK,
                content={
                    "chunk_id": chunk_id,
                    "content": chunk_content,
                    "content_length": len(chunk_content),
                    "position": {"start": start_pos, "end": end_pos}
                },
                parent_ids=[ingestion_node_id],
                metadata=processing_metadata,
                source_document_id=document.document_id,
                chunk_index=i
            )
        
        # Update timing for all chunk nodes
        total_time = (time.time() - start_time) * 1000
        chain = self.traceability_manager.get_chain(chain_id)
        for node in chain.nodes.values():
            if (node.node_type == NodeType.DOCUMENT_CHUNK and 
                node.metadata.step_name == "document_chunking"):
                node.metadata.execution_time_ms = total_time / len(chunks)
        
        return chunks
    
    def process_document(
        self, 
        content: str, 
        metadata: Optional[Dict[str, Any]] = None,
        source_path: Optional[str] = None
    ) -> Tuple[Document, List[DocumentChunk], str]:
        """
        Complete document processing pipeline with traceability.
        
        Returns:
            Tuple of (Document, chunks, chain_id)
        """
        document, chain_id = self.ingest_document(content, metadata, source_path)
        chunks = self.chunk_document(document, chain_id)
        
        return document, chunks, chain_id
    
    def _generate_document_id(self, content: str, source_path: Optional[str]) -> str:
        """Generate unique document ID based on content and source."""
        content_hash = hashlib.sha256(content.encode()).hexdigest()[:12]
        
        if source_path:
            path_hash = hashlib.sha256(source_path.encode()).hexdigest()[:8]
            return f"doc_{path_hash}_{content_hash}"
        else:
            return f"doc_{content_hash}"