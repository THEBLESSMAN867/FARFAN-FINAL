"""Semantic processing and embedding generation."""
import numpy as np
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
from nlp_engine.models.document import Document, DocumentChunk
import asyncio
import aiofiles


class SemanticProcessor:
    """Handles semantic processing and embedding generation."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model = SentenceTransformer(model_name)
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
    
    async def process_document(self, document: Document) -> Document:
        """Process document and generate embeddings for chunks."""
        if not document.chunks:
            return document
        
        # Extract text from chunks
        texts = [chunk.content for chunk in document.chunks]
        
        # Generate embeddings in batch
        embeddings = await self._generate_embeddings_batch(texts)
        
        # Assign embeddings to chunks
        for chunk, embedding in zip(document.chunks, embeddings):
            chunk.embedding = embedding.tolist()
        
        return document
    
    async def _generate_embeddings_batch(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for a batch of texts."""
        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        embeddings = await loop.run_in_executor(
            None, 
            self.model.encode, 
            texts
        )
        return embeddings
    
    def compute_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Compute cosine similarity between two embeddings."""
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        # Cosine similarity
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    async def process_query(self, query: str) -> List[float]:
        """Process a query and return its embedding."""
        loop = asyncio.get_event_loop()
        embedding = await loop.run_in_executor(
            None,
            self.model.encode,
            [query]
        )
        return embedding[0].tolist()
    
    def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """Extract keywords from text using simple frequency analysis."""
        # Simple keyword extraction (in practice, use more sophisticated methods)
        words = text.lower().split()
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        words = [w for w in words if w not in stop_words and len(w) > 2]
        
        # Count frequencies
        word_freq = {}
        for word in words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        # Sort by frequency and return top keywords
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, freq in sorted_words[:max_keywords]]