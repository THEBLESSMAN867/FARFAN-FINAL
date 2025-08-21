"""
Embedding generator with integrated traceability.
Generates embeddings for document chunks with complete audit trail.
"""

import hashlib
import time
import numpy as np
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

from .traceability import TraceabilityManager, NodeType, ProcessingMetadata
from .document_processor import DocumentChunk


@dataclass
class ChunkEmbedding:
    """Embedding for a document chunk with metadata."""
    chunk_id: str
    embedding: np.ndarray
    embedding_model: str
    embedding_hash: str
    generation_timestamp: float
    metadata: Dict[str, Any]


class EmbeddingGenerator:
    """Generate embeddings with traceability integration."""
    
    def __init__(
        self, 
        traceability_manager: TraceabilityManager,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        embedding_dim: int = 384
    ):
        self.traceability_manager = traceability_manager
        self.model_name = model_name
        self.embedding_dim = embedding_dim
        
        # For demo purposes, we'll simulate embeddings
        # In a real implementation, you'd load an actual embedding model
        self._embedding_model = None
        
        # Optional: use advanced vectorized similarity from processing.embedding_generator
        # Controlled by env FARFAN_USE_ADVANCED_EMBEDDINGS=1 (optional) or FARFAN_FORCE_ADVANCED_EMBEDDINGS=1 (required)
        import os
        self._advanced_similarity = None
        try:
            use_adv = os.getenv("FARFAN_USE_ADVANCED_EMBEDDINGS", "0") == "1" or os.getenv("FARFAN_FORCE_ADVANCED_EMBEDDINGS", "0") == "1"
            force_adv = os.getenv("FARFAN_FORCE_ADVANCED_EMBEDDINGS", "0") == "1"
            if use_adv:
                from processing.embedding_generator import EmbeddingGenerator as AdvGen, EmbeddingConfig as AdvConfig, EmbeddingModelType as AdvModelType
                adv_cfg = AdvConfig(
                    model_type=AdvModelType.SIMULATED,
                    model_name=self.model_name,
                    embedding_dim=self.embedding_dim,
                    normalize_embeddings=True,
                    similarity_threshold=0.0  # do not filter here; RetrievalEngine applies threshold
                )
                self._advanced_similarity = AdvGen(config=adv_cfg)
        except Exception:
            if os.getenv("FARFAN_FORCE_ADVANCED_EMBEDDINGS", "0") == "1":
                raise
            self._advanced_similarity = None
    
    def generate_embedding(self, chunk: DocumentChunk, chain_id: str) -> ChunkEmbedding:
        """
        Generate embedding for a document chunk with traceability.
        
        Args:
            chunk: Document chunk to embed
            chain_id: Traceability chain ID
            
        Returns:
            ChunkEmbedding object
        """
        start_time = time.time()
        
        # Find the chunk node as parent
        chain = self.traceability_manager.get_chain(chain_id)
        chunk_nodes = [node for node in chain.nodes.values() 
                      if (node.node_type == NodeType.DOCUMENT_CHUNK and 
                          node.content.get("chunk_id") == chunk.chunk_id)]
        
        if not chunk_nodes:
            raise ValueError(f"Chunk node not found for chunk_id: {chunk.chunk_id}")
        
        chunk_node_id = chunk_nodes[0].node_id
        
        # Generate embedding (simulated for demo)
        embedding = self._simulate_embedding(chunk.content)
        embedding_hash = self._compute_embedding_hash(embedding)
        
        chunk_embedding = ChunkEmbedding(
            chunk_id=chunk.chunk_id,
            embedding=embedding,
            embedding_model=self.model_name,
            embedding_hash=embedding_hash,
            generation_timestamp=time.time(),
            metadata={
                "content_length": len(chunk.content),
                "embedding_dim": self.embedding_dim,
                "model_version": "1.0.0"
            }
        )
        
        execution_time = (time.time() - start_time) * 1000
        
        # Create traceability node
        processing_metadata = ProcessingMetadata(
            step_name="embedding_generation",
            parameters={
                "model_name": self.model_name,
                "embedding_dim": self.embedding_dim,
                "content_length": len(chunk.content)
            },
            execution_time_ms=execution_time,
            model_version="1.0.0"
        )
        
        self.traceability_manager.create_node(
            chain_id=chain_id,
            node_type=NodeType.EMBEDDING_GENERATION,
            content={
                "chunk_id": chunk.chunk_id,
                "embedding_hash": embedding_hash,
                "embedding_dim": self.embedding_dim,
                "model_name": self.model_name,
                "embedding_stats": {
                    "mean": float(np.mean(embedding)),
                    "std": float(np.std(embedding)),
                    "norm": float(np.linalg.norm(embedding))
                }
            },
            parent_ids=[chunk_node_id],
            metadata=processing_metadata,
            source_document_id=chunk.document_id,
            chunk_index=chunk.chunk_index
        )
        
        return chunk_embedding
    
    def generate_embeddings_batch(
        self, 
        chunks: List[DocumentChunk], 
        chain_id: str
    ) -> List[ChunkEmbedding]:
        """
        Generate embeddings for multiple chunks with batch traceability.
        
        Args:
            chunks: List of document chunks to embed
            chain_id: Traceability chain ID
            
        Returns:
            List of ChunkEmbedding objects
        """
        embeddings = []
        
        for chunk in chunks:
            embedding = self.generate_embedding(chunk, chain_id)
            embeddings.append(embedding)
        
        return embeddings
    
    def _simulate_embedding(self, text: str) -> np.ndarray:
        """
        Simulate embedding generation for demo purposes.
        In production, this would use a real embedding model.
        """
        # Use hash-based deterministic random generation for consistency
        text_hash = hashlib.md5(text.encode()).hexdigest()
        np.random.seed(int(text_hash[:8], 16))
        
        # Generate random embedding with some text-based characteristics
        base_embedding = np.random.normal(0, 1, self.embedding_dim)
        
        # Add some basic text features for realism
        word_count = len(text.split())
        char_count = len(text)
        
        # Modify embedding based on text characteristics
        base_embedding[0] = word_count / 100.0  # Word count feature
        base_embedding[1] = char_count / 1000.0  # Character count feature
        
        # Normalize
        norm = np.linalg.norm(base_embedding)
        if norm > 0:
            base_embedding = base_embedding / norm
        
        return base_embedding.astype(np.float32)
    
    def _compute_embedding_hash(self, embedding: np.ndarray) -> str:
        """Compute hash of embedding for verification."""
        return hashlib.sha256(embedding.tobytes()).hexdigest()[:16]
    
    def similarity_search(
        self, 
        query_embedding: np.ndarray, 
        chunk_embeddings: List[ChunkEmbedding],
        top_k: int = 5
    ) -> List[tuple[ChunkEmbedding, float]]:
        """
        Perform similarity search with embeddings. If advanced processing
        embedding generator is enabled, use its vectorized implementation
        for performance; otherwise, fall back to a simple loop.
        
        Args:
            query_embedding: Query embedding to search with
            chunk_embeddings: List of chunk embeddings to search
            top_k: Number of top results to return
            
        Returns:
            List of (ChunkEmbedding, similarity_score) tuples
        """
        # Fast path using processing.embedding_generator if available
        if self._advanced_similarity is not None and chunk_embeddings:
            candidates = [ce.embedding for ce in chunk_embeddings]
            results = self._advanced_similarity.vectorized_similarity_search(
                query_embedding, candidates, top_k=top_k
            )
            # Map back to ChunkEmbedding objects using returned indices
            pairs: List[tuple[ChunkEmbedding, float]] = []
            for r in results:
                idx = int(r["index"])  # safety conversion
                score = float(r["similarity_score"])
                if 0 <= idx < len(chunk_embeddings):
                    pairs.append((chunk_embeddings[idx], score))
            return pairs
        
        # Fallback loop
        similarities: List[tuple[ChunkEmbedding, float]] = []
        for chunk_embedding in chunk_embeddings:
            # Compute cosine similarity
            denom = (np.linalg.norm(query_embedding) * np.linalg.norm(chunk_embedding.embedding))
            if denom == 0:
                sim = 0.0
            else:
                sim = float(np.dot(query_embedding, chunk_embedding.embedding) / denom)
            similarities.append((chunk_embedding, sim))
        
        # Sort by similarity and return top k
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:top_k]