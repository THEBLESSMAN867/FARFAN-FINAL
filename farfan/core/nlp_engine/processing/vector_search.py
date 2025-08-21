"""Vector search and similarity matching."""
import faiss
import numpy as np
from typing import List, Tuple, Dict, Any, Optional
from nlp_engine.models.document import DocumentChunk, QueryResult
import pickle
import os


class VectorSearchIndex:
    """FAISS-based vector search index for document chunks."""
    
    def __init__(self, dimension: int = 384):
        self.dimension = dimension
        self.index = faiss.IndexFlatIP(dimension)  # Inner product index
        self.chunk_metadata: List[Dict[str, Any]] = []
        self.chunk_ids: List[str] = []
    
    def add_chunks(self, chunks: List[DocumentChunk]) -> None:
        """Add document chunks to the search index."""
        embeddings = []
        for chunk in chunks:
            if chunk.embedding is None:
                raise ValueError(f"Chunk {chunk.id} has no embedding")
            
            # Normalize embedding for cosine similarity
            embedding = np.array(chunk.embedding, dtype=np.float32)
            embedding = embedding / np.linalg.norm(embedding)
            embeddings.append(embedding)
            
            self.chunk_metadata.append({
                'id': chunk.id,
                'document_id': chunk.document_id,
                'content': chunk.content,
                'chunk_index': chunk.chunk_index,
                'metadata': chunk.metadata
            })
            self.chunk_ids.append(chunk.id)
        
        if embeddings:
            embeddings_array = np.vstack(embeddings)
            self.index.add(embeddings_array)
    
    def search(self, query_embedding: List[float], top_k: int = 10) -> Tuple[List[float], List[Dict[str, Any]]]:
        """Search for similar chunks using query embedding."""
        query_vec = np.array(query_embedding, dtype=np.float32).reshape(1, -1)
        query_vec = query_vec / np.linalg.norm(query_vec)
        
        scores, indices = self.index.search(query_vec, top_k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0 and idx < len(self.chunk_metadata):
                result = self.chunk_metadata[idx].copy()
                result['score'] = float(score)
                results.append(result)
        
        return scores[0].tolist(), results
    
    def save_index(self, filepath: str) -> None:
        """Save the search index to disk."""
        # Save FAISS index
        faiss.write_index(self.index, f"{filepath}.index")
        
        # Save metadata
        with open(f"{filepath}.metadata", 'wb') as f:
            pickle.dump({
                'chunk_metadata': self.chunk_metadata,
                'chunk_ids': self.chunk_ids,
                'dimension': self.dimension
            }, f)
    
    def load_index(self, filepath: str) -> None:
        """Load the search index from disk."""
        # Load FAISS index
        self.index = faiss.read_index(f"{filepath}.index")
        
        # Load metadata
        with open(f"{filepath}.metadata", 'rb') as f:
            data = pickle.load(f)
            self.chunk_metadata = data['chunk_metadata']
            self.chunk_ids = data['chunk_ids']
            self.dimension = data['dimension']
    
    def get_index_stats(self) -> Dict[str, Any]:
        """Get statistics about the search index."""
        return {
            'total_vectors': self.index.ntotal,
            'dimension': self.dimension,
            'index_type': type(self.index).__name__,
            'memory_usage_mb': self.index.ntotal * self.dimension * 4 / (1024 * 1024)  # Approximate
        }
    
    def clear(self) -> None:
        """Clear the index and metadata."""
        self.index = faiss.IndexFlatIP(self.dimension)
        self.chunk_metadata.clear()
        self.chunk_ids.clear()