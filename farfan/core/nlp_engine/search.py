"""Vector search and similarity components."""

import numpy as np
from typing import List, Dict, Any, Tuple
from .data_models import Chunk, EmbeddingResult, SearchResult


class VectorSearch:
    """Handles vector similarity search."""
    
    def __init__(self):
        self.embeddings: Dict[str, np.ndarray] = {}
        self.chunks: Dict[str, Chunk] = {}
    
    def add_embeddings(self, embedding_results: List[EmbeddingResult], chunks: List[Chunk]):
        """Add embeddings and chunks to the search index."""
        if len(embedding_results) != len(chunks):
            raise ValueError("Number of embeddings must match number of chunks")
        
        for embedding_result, chunk in zip(embedding_results, chunks):
            if embedding_result.chunk_id != chunk.id:
                raise ValueError(f"Embedding chunk ID {embedding_result.chunk_id} doesn't match chunk ID {chunk.id}")
            
            self.embeddings[chunk.id] = embedding_result.embedding
            self.chunks[chunk.id] = chunk
    
    def search(self, query_embedding: np.ndarray, top_k: int = 10, 
              min_similarity: float = 0.0) -> List[SearchResult]:
        """Search for similar chunks using cosine similarity."""
        if not self.embeddings:
            return []
        
        similarities = []
        
        for chunk_id, embedding in self.embeddings.items():
            similarity = self._cosine_similarity(query_embedding, embedding)
            
            if similarity >= min_similarity:
                similarities.append((chunk_id, similarity))
        
        # Sort by similarity (descending)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        # Get top k results
        results = []
        for chunk_id, similarity in similarities[:top_k]:
            chunk = self.chunks[chunk_id]
            results.append(SearchResult(
                chunk_id=chunk_id,
                document_id=chunk.document_id,
                content=chunk.content,
                similarity_score=similarity,
                metadata=chunk.metadata
            ))
        
        return results
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors."""
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    def clear_index(self):
        """Clear the search index."""
        self.embeddings.clear()
        self.chunks.clear()
    
    def get_index_size(self) -> int:
        """Get number of indexed chunks."""
        return len(self.embeddings)