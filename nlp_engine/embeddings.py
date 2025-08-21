"""Embedding generation components."""

import numpy as np
from typing import List
from .data_models import Chunk, EmbeddingResult


class EmbeddingGenerator:
    """Generates embeddings for text chunks."""
    
    def __init__(self, model_name: str = "mock-embedding-model", dimensions: int = 384):
        self.model_name = model_name
        self.dimensions = dimensions
    
    def generate_embedding(self, chunk: Chunk) -> EmbeddingResult:
        """Generate embedding for a single chunk."""
        if not chunk.content:
            raise ValueError("Cannot generate embedding for empty content")
        
        # Mock embedding generation - in real implementation would use sentence-transformers
        # or similar library
        np.random.seed(hash(chunk.content) % 2**32)
        embedding = np.random.random(self.dimensions).astype(np.float32)
        embedding = embedding / np.linalg.norm(embedding)  # Normalize
        
        return EmbeddingResult(
            chunk_id=chunk.id,
            embedding=embedding,
            model_name=self.model_name,
            dimensions=self.dimensions
        )
    
    def generate_batch_embeddings(self, chunks: List[Chunk]) -> List[EmbeddingResult]:
        """Generate embeddings for multiple chunks."""
        if not chunks:
            return []
        
        results = []
        for chunk in chunks:
            results.append(self.generate_embedding(chunk))
        
        return results
    
    def generate_query_embedding(self, query: str) -> np.ndarray:
        """Generate embedding for search query."""
        if not query:
            raise ValueError("Cannot generate embedding for empty query")
        
        # Mock query embedding
        np.random.seed(hash(query) % 2**32)
        embedding = np.random.random(self.dimensions).astype(np.float32)
        embedding = embedding / np.linalg.norm(embedding)  # Normalize
        
        return embedding