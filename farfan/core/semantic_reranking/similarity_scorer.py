"""
Sentence-level semantic similarity scoring module.
"""

import logging
from typing import List, Dict, Optional, Tuple, Any
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import torch
import nltk
from nltk.tokenize import sent_tokenize

from .evidence_types import ContextualEvidence


class SimilarityScorer:
    """
    Computes sentence-level semantic similarity between queries and evidence chunks
    with expanded context.
    """
    
    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        device: Optional[str] = None,
        batch_size: int = 32,
        enable_caching: bool = True
    ):
        """
        Initialize the similarity scorer.
        
        Args:
            model_name: Sentence transformer model name
            device: Device to use ('cuda', 'cpu', or None for auto)
            batch_size: Batch size for encoding
            enable_caching: Whether to cache embeddings
        """
        self.model_name = model_name
        self.batch_size = batch_size
        self.enable_caching = enable_caching
        self.logger = logging.getLogger(__name__)
        
        # Initialize model
        if device is None:
            device = 'cuda' if torch.cuda.is_available() else 'cpu'
        
        self.model = SentenceTransformer(model_name, device=device)
        self.device = device
        
        # Cache for embeddings
        self._embedding_cache = {} if enable_caching else None
        
        # Download NLTK data if needed
        try:
            nltk.data.find('tokenizers/punkt')
        except LookupError:
            nltk.download('punkt', quiet=True)
    
    def compute_similarity_scores(
        self,
        query: str,
        contextual_evidences: List[ContextualEvidence],
        use_context: bool = True,
        sentence_level: bool = True
    ) -> List[Dict[str, float]]:
        """
        Compute comprehensive similarity scores for contextual evidence.
        
        Args:
            query: The search query
            contextual_evidences: List of evidence with context
            use_context: Whether to include context in scoring
            sentence_level: Whether to perform sentence-level analysis
            
        Returns:
            List of similarity score dictionaries
        """
        query_embedding = self._encode_text(query)
        results = []
        
        for evidence in contextual_evidences:
            scores = self._compute_evidence_scores(
                query, 
                query_embedding, 
                evidence,
                use_context=use_context,
                sentence_level=sentence_level
            )
            results.append(scores)
        
        return results
    
    def _compute_evidence_scores(
        self,
        query: str,
        query_embedding: np.ndarray,
        evidence: ContextualEvidence,
        use_context: bool = True,
        sentence_level: bool = True
    ) -> Dict[str, float]:
        """Compute various similarity scores for a single evidence."""
        scores = {}
        
        # Primary chunk similarity
        chunk_text = evidence.original_chunk.content
        chunk_embedding = self._encode_text(chunk_text)
        scores['chunk_similarity'] = self._cosine_similarity(
            query_embedding, chunk_embedding
        )
        
        # Context-enhanced similarity
        if use_context and (evidence.preceding_context or evidence.following_context):
            full_context = evidence.full_context
            context_embedding = self._encode_text(full_context)
            scores['context_similarity'] = self._cosine_similarity(
                query_embedding, context_embedding
            )
            
            # Weighted combination
            scores['weighted_similarity'] = (
                0.7 * scores['chunk_similarity'] + 
                0.3 * scores['context_similarity']
            )
        else:
            scores['context_similarity'] = scores['chunk_similarity']
            scores['weighted_similarity'] = scores['chunk_similarity']
        
        # Sentence-level analysis
        if sentence_level:
            sentence_scores = self._compute_sentence_scores(
                query, query_embedding, evidence, use_context
            )
            scores.update(sentence_scores)
        
        return scores
    
    def _compute_sentence_scores(
        self,
        query: str,
        query_embedding: np.ndarray,
        evidence: ContextualEvidence,
        use_context: bool = True
    ) -> Dict[str, float]:
        """Compute sentence-level similarity scores."""
        text_to_analyze = (
            evidence.full_context if use_context 
            else evidence.original_chunk.content
        )
        
        # Tokenize into sentences
        sentences = sent_tokenize(text_to_analyze)
        if not sentences:
            return {
                'max_sentence_similarity': 0.0,
                'avg_sentence_similarity': 0.0,
                'sentence_count': 0
            }
        
        # Encode sentences in batches
        sentence_embeddings = self._encode_texts_batch(sentences)
        
        # Compute similarities
        similarities = []
        for embedding in sentence_embeddings:
            sim = self._cosine_similarity(query_embedding, embedding)
            similarities.append(sim)
        
        return {
            'max_sentence_similarity': float(np.max(similarities)),
            'avg_sentence_similarity': float(np.mean(similarities)),
            'sentence_count': len(sentences),
            'sentence_similarities': similarities
        }
    
    def compute_cross_attention_scores(
        self,
        query: str,
        contextual_evidences: List[ContextualEvidence]
    ) -> List[float]:
        """
        Compute cross-attention based similarity scores.
        
        Args:
            query: Search query
            contextual_evidences: List of evidence with context
            
        Returns:
            List of cross-attention scores
        """
        query_sentences = sent_tokenize(query)
        query_embeddings = self._encode_texts_batch(query_sentences)
        
        scores = []
        for evidence in contextual_evidences:
            evidence_sentences = sent_tokenize(evidence.full_context)
            evidence_embeddings = self._encode_texts_batch(evidence_sentences)
            
            # Compute attention matrix
            attention_matrix = cosine_similarity(
                query_embeddings, evidence_embeddings
            )
            
            # Max pooling over attention scores
            max_attention = float(np.max(attention_matrix))
            scores.append(max_attention)
        
        return scores
    
    def _encode_text(self, text: str) -> np.ndarray:
        """Encode single text with caching."""
        if self.enable_caching and text in self._embedding_cache:
            return self._embedding_cache[text]
        
        embedding = self.model.encode(text, convert_to_numpy=True)
        
        if self.enable_caching:
            self._embedding_cache[text] = embedding
        
        return embedding
    
    def _encode_texts_batch(self, texts: List[str]) -> np.ndarray:
        """Encode multiple texts in batches."""
        if not texts:
            return np.array([])
        
        # Check cache first if enabled
        if self.enable_caching:
            cached_embeddings = []
            uncached_texts = []
            uncached_indices = []
            
            for i, text in enumerate(texts):
                if text in self._embedding_cache:
                    cached_embeddings.append(self._embedding_cache[text])
                else:
                    uncached_texts.append(text)
                    uncached_indices.append(i)
            
            if not uncached_texts:
                return np.array(cached_embeddings)
        else:
            uncached_texts = texts
            uncached_indices = list(range(len(texts)))
        
        # Encode uncached texts
        embeddings = self.model.encode(
            uncached_texts, 
            batch_size=self.batch_size,
            convert_to_numpy=True
        )
        
        # Update cache
        if self.enable_caching:
            for text, embedding in zip(uncached_texts, embeddings):
                self._embedding_cache[text] = embedding
            
            # Combine cached and new embeddings
            all_embeddings = [None] * len(texts)
            
            # Place cached embeddings
            cached_idx = 0
            for i, text in enumerate(texts):
                if text in self._embedding_cache and i not in uncached_indices:
                    all_embeddings[i] = cached_embeddings[cached_idx]
                    cached_idx += 1
            
            # Place new embeddings
            for i, idx in enumerate(uncached_indices):
                all_embeddings[idx] = embeddings[i]
            
            return np.array(all_embeddings)
        
        return embeddings
    
    def _cosine_similarity(
        self, 
        embedding1: np.ndarray, 
        embedding2: np.ndarray
    ) -> float:
        """Compute cosine similarity between two embeddings."""
        similarity_matrix = cosine_similarity(
            embedding1.reshape(1, -1), 
            embedding2.reshape(1, -1)
        )
        return float(similarity_matrix[0, 0])
    
    def clear_cache(self):
        """Clear the embedding cache."""
        if self.enable_caching:
            self._embedding_cache.clear()
            self.logger.info("Embedding cache cleared")
    
    def get_cache_size(self) -> int:
        """Get the current cache size."""
        return len(self._embedding_cache) if self.enable_caching else 0