from typing import List, Dict, Any, Optional
import hashlib
import numpy as np
from farfan.microservices.tracing import TraceManager, TraceEventType
from tracing.decorators import trace_pipeline_stage


class EmbeddingGenerator:
    def __init__(self, model_name: str = "default", embedding_dim: int = 768):
        self.model_name = model_name
        self.embedding_dim = embedding_dim
        self.trace_manager = TraceManager()
    
    @trace_pipeline_stage("embedding_generation")
    def generate_embeddings(self, chunks: List[Dict[str, Any]], model_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Generate embeddings for text chunks with full trace lineage."""
        model_name = model_name or self.model_name
        
        embedding_results = []
        
        for chunk in chunks:
            chunk_text = chunk.get("text", "")
            chunk_id = chunk.get("chunk_id")
            source_trace_id = chunk.get("trace_id")
            
            parent_trace_id = self.trace_manager.get_current_trace_id()
            
            with self.trace_manager.trace_context(
                TraceEventType.EMBEDDING_GENERATION,
                parent_trace_id,
                {
                    "model_name": model_name,
                    "chunk_id": chunk_id,
                    "text_length": len(chunk_text),
                    "embedding_dimension": self.embedding_dim,
                    "source_document": chunk.get("source_path"),
                    "source_section": chunk.get("source_section")
                }
            ) as embedding_trace_id:
                
                # Generate embedding (simplified - replace with actual model)
                embedding = self._generate_embedding(chunk_text)
                embedding_id = hashlib.md5(f"{chunk_id}_{model_name}_{hash(tuple(embedding[:10]))}".encode()).hexdigest()
                
                # Update source chunk lineage
                if source_trace_id:
                    try:
                        self.trace_manager.update_lineage(source_trace_id, embedding_ids=[embedding_id])
                    except ValueError:
                        pass
                
                # Create lineage for embedding
                if source_trace_id:
                    source_lineage = self.trace_manager.get_lineage(source_trace_id)
                    if source_lineage:
                        self.trace_manager.create_lineage(
                            trace_id=embedding_trace_id,
                            source_document=source_lineage.source_document,
                            document_section=source_lineage.document_section
                        )
                        self.trace_manager.update_lineage(
                            embedding_trace_id, 
                            chunk_ids=source_lineage.chunk_ids + [chunk_id],
                            embedding_ids=[embedding_id]
                        )
                
                embedding_results.append({
                    "embedding_id": embedding_id,
                    "chunk_id": chunk_id,
                    "embedding": embedding,
                    "model_name": model_name,
                    "embedding_dimension": len(embedding),
                    "source_text_length": len(chunk_text),
                    "source_document_id": chunk.get("source_document_id"),
                    "source_path": chunk.get("source_path"),
                    "source_section": chunk.get("source_section"),
                    "trace_id": embedding_trace_id,
                    "chunk_trace_id": source_trace_id
                })
        
        return embedding_results
    
    @trace_pipeline_stage("embedding_generation")
    def generate_query_embedding(self, query: str, model_name: Optional[str] = None) -> Dict[str, Any]:
        """Generate embedding for a query with trace tracking."""
        model_name = model_name or self.model_name
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.EMBEDDING_GENERATION,
            parent_trace_id,
            {
                "query_type": "search_query",
                "model_name": model_name,
                "query_length": len(query),
                "embedding_dimension": self.embedding_dim,
                "query_preview": query[:100]
            }
        ) as query_embedding_trace_id:
            
            embedding = self._generate_embedding(query)
            query_embedding_id = hashlib.md5(f"query_{model_name}_{hash(tuple(embedding[:10]))}".encode()).hexdigest()
            
            # Create lineage for query embedding
            self.trace_manager.create_lineage(
                trace_id=query_embedding_trace_id,
                source_document="query",
                document_section="user_query"
            )
            self.trace_manager.update_lineage(
                query_embedding_trace_id,
                embedding_ids=[query_embedding_id]
            )
            
            return {
                "embedding_id": query_embedding_id,
                "query": query,
                "embedding": embedding,
                "model_name": model_name,
                "embedding_dimension": len(embedding),
                "trace_id": query_embedding_trace_id
            }
    
    @trace_pipeline_stage("embedding_generation") 
    def batch_generate_embeddings(self, chunks: List[Dict[str, Any]], batch_size: int = 32, model_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Generate embeddings in batches for efficiency."""
        model_name = model_name or self.model_name
        
        all_results = []
        
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            
            parent_trace_id = self.trace_manager.get_current_trace_id()
            
            with self.trace_manager.trace_context(
                TraceEventType.EMBEDDING_GENERATION,
                parent_trace_id,
                {
                    "batch_processing": True,
                    "batch_size": len(batch),
                    "batch_index": i // batch_size,
                    "model_name": model_name,
                    "total_chunks": len(chunks)
                }
            ) as batch_trace_id:
                
                # Process batch (in real implementation, this would be more efficient)
                batch_results = []
                for chunk in batch:
                    chunk_text = chunk.get("text", "")
                    chunk_id = chunk.get("chunk_id")
                    
                    embedding = self._generate_embedding(chunk_text)
                    embedding_id = hashlib.md5(f"{chunk_id}_{model_name}_{hash(tuple(embedding[:10]))}".encode()).hexdigest()
                    
                    # Update source lineage
                    source_trace_id = chunk.get("trace_id")
                    if source_trace_id:
                        try:
                            self.trace_manager.update_lineage(source_trace_id, embedding_ids=[embedding_id])
                        except ValueError:
                            pass
                    
                    batch_results.append({
                        "embedding_id": embedding_id,
                        "chunk_id": chunk_id,
                        "embedding": embedding,
                        "model_name": model_name,
                        "embedding_dimension": len(embedding),
                        "source_text_length": len(chunk_text),
                        "source_document_id": chunk.get("source_document_id"),
                        "source_path": chunk.get("source_path"),
                        "source_section": chunk.get("source_section"),
                        "batch_trace_id": batch_trace_id,
                        "chunk_trace_id": source_trace_id
                    })
                
                # Update batch trace with results
                self.trace_manager.end_trace(
                    batch_trace_id, 
                    "success", 
                    additional_metadata={
                        "embeddings_generated": len(batch_results),
                        "embedding_ids": [r["embedding_id"] for r in batch_results]
                    }
                )
                
                all_results.extend(batch_results)
        
        return all_results
    
    def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text (simplified implementation)."""
        # This is a mock implementation - replace with actual embedding model
        # In practice, this would call a model like sentence-transformers, OpenAI, etc.
        
        # Simple hash-based mock embedding
        text_hash = hash(text)
        np.random.seed(text_hash % (2**31))  # Deterministic based on text
        embedding = np.random.normal(0, 1, self.embedding_dim).tolist()
        
        # Normalize to unit vector
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = (np.array(embedding) / norm).tolist()
        
        return embedding