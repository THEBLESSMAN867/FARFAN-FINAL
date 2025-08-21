"""Advanced IndexManager class for hybrid search capabilities."""

import logging
import pickle
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any, Union
import numpy as np

try:
    import faiss
except ImportError:
    faiss = None

try:
    from elasticsearch import Elasticsearch, exceptions as es_exceptions
except ImportError:
    Elasticsearch = None
    es_exceptions = None

logger = logging.getLogger(__name__)


class IndexManager:
    """
    Advanced IndexManager class implementing hybrid search capabilities
    by integrating FAISS for vector similarity search and Elasticsearch 
    for lexical search.
    """
    
    def __init__(
        self,
        elasticsearch_host: str = "localhost:9200",
        elasticsearch_config: Optional[Dict[str, Any]] = None,
        faiss_index_path: str = "faiss_indexes",
        vector_dimension: int = 768,
        index_name: str = "documents",
        vector_weight: float = 0.6,
        lexical_weight: float = 0.4
    ):
        """
        Initialize the IndexManager with both FAISS and Elasticsearch.
        
        Args:
            elasticsearch_host: Elasticsearch host URL
            elasticsearch_config: Additional Elasticsearch configuration
            faiss_index_path: Directory path to store FAISS indexes
            vector_dimension: Dimension of embedding vectors
            index_name: Elasticsearch index name
            vector_weight: Weight for vector search results (0.0-1.0)
            lexical_weight: Weight for lexical search results (0.0-1.0)
        """
        # Validate dependencies
        if faiss is None:
            raise ImportError("FAISS library not found. Install with: pip install faiss-cpu")
        if Elasticsearch is None:
            raise ImportError("Elasticsearch library not found. Install with: pip install elasticsearch")
        
        # Validate weights
        if abs(vector_weight + lexical_weight - 1.0) > 0.001:
            raise ValueError("Vector weight and lexical weight must sum to 1.0")
        
        self.elasticsearch_host = elasticsearch_host
        self.elasticsearch_config = elasticsearch_config or {}
        self.faiss_index_path = Path(faiss_index_path)
        self.vector_dimension = vector_dimension
        self.index_name = index_name
        self.vector_weight = vector_weight
        self.lexical_weight = lexical_weight
        
        # Initialize components
        self.faiss_index = None
        self.es_client = None
        self.document_metadata = {}  # Store document metadata
        self.id_to_index = {}  # Map document IDs to FAISS index positions
        
        # Create storage directory
        self.faiss_index_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize connections
        self._initialize_elasticsearch()
        self._initialize_faiss_index()
    
    def _initialize_elasticsearch(self) -> None:
        """Initialize Elasticsearch client with error handling."""
        try:
            es_config = {
                'hosts': [self.elasticsearch_host],
                'timeout': 30,
                'max_retries': 3,
                'retry_on_timeout': True,
                **self.elasticsearch_config
            }
            self.es_client = Elasticsearch(**es_config)
            
            # Test connection
            if not self.es_client.ping():
                raise ConnectionError("Failed to connect to Elasticsearch")
                
            logger.info(f"Successfully connected to Elasticsearch at {self.elasticsearch_host}")
            
            # Create index if it doesn't exist
            self._create_elasticsearch_index()
            
        except Exception as e:
            logger.error(f"Failed to initialize Elasticsearch: {e}")
            raise
    
    def _initialize_faiss_index(self) -> None:
        """Initialize FAISS index."""
        try:
            # Try to load existing index
            if self._load_faiss_index():
                logger.info("Loaded existing FAISS index from disk")
            else:
                # Create new index
                self.faiss_index = faiss.IndexFlatIP(self.vector_dimension)  # Inner product for cosine similarity
                logger.info(f"Created new FAISS index with dimension {self.vector_dimension}")
        except Exception as e:
            logger.error(f"Failed to initialize FAISS index: {e}")
            raise
    
    def _create_elasticsearch_index(self) -> None:
        """Create Elasticsearch index with appropriate mapping."""
        mapping = {
            "mappings": {
                "properties": {
                    "content": {
                        "type": "text",
                        "analyzer": "standard",
                        "fields": {
                            "keyword": {
                                "type": "keyword",
                                "ignore_above": 256
                            }
                        }
                    },
                    "title": {
                        "type": "text",
                        "analyzer": "standard",
                        "boost": 2.0
                    },
                    "document_id": {
                        "type": "keyword"
                    },
                    "chunk_id": {
                        "type": "keyword"
                    },
                    "metadata": {
                        "type": "object",
                        "enabled": False
                    },
                    "timestamp": {
                        "type": "date"
                    }
                }
            },
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "analysis": {
                    "analyzer": {
                        "standard": {
                            "type": "standard",
                            "stopwords": "_english_"
                        }
                    }
                }
            }
        }
        
        try:
            if not self.es_client.indices.exists(index=self.index_name):
                self.es_client.indices.create(index=self.index_name, body=mapping)
                logger.info(f"Created Elasticsearch index: {self.index_name}")
        except es_exceptions.RequestError as e:
            if "already_exists_exception" not in str(e):
                raise
    
    def build_indexes(
        self,
        document_chunks: List[Dict[str, Any]],
        embeddings: np.ndarray
    ) -> None:
        """
        Build both FAISS and Elasticsearch indexes from document chunks and embeddings.
        
        Args:
            document_chunks: List of document chunk dictionaries with keys:
                - 'content': chunk text content
                - 'document_id': unique document identifier
                - 'chunk_id': unique chunk identifier
                - 'title': document title (optional)
                - 'metadata': additional metadata (optional)
            embeddings: Numpy array of embeddings, shape (n_chunks, vector_dimension)
        """
        if len(document_chunks) != embeddings.shape[0]:
            raise ValueError("Number of document chunks must match number of embeddings")
        
        if embeddings.shape[1] != self.vector_dimension:
            raise ValueError(f"Embedding dimension {embeddings.shape[1]} doesn't match expected {self.vector_dimension}")
        
        try:
            # Clear existing indexes
            self._clear_indexes()
            
            # Normalize embeddings for cosine similarity
            normalized_embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
            
            # Build FAISS index
            self.faiss_index.add(normalized_embeddings.astype(np.float32))
            
            # Build Elasticsearch index and metadata mapping
            documents_to_index = []
            for i, chunk in enumerate(document_chunks):
                doc_id = f"{chunk['document_id']}_{chunk['chunk_id']}"
                
                # Store metadata mapping
                self.document_metadata[doc_id] = chunk
                self.id_to_index[doc_id] = i
                
                # Prepare document for Elasticsearch
                es_doc = {
                    "content": chunk['content'],
                    "document_id": chunk['document_id'],
                    "chunk_id": chunk['chunk_id'],
                    "title": chunk.get('title', ''),
                    "metadata": chunk.get('metadata', {}),
                    "timestamp": chunk.get('timestamp', None)
                }
                
                documents_to_index.append({
                    "_index": self.index_name,
                    "_id": doc_id,
                    "_source": es_doc
                })
            
            # Bulk index to Elasticsearch
            from elasticsearch.helpers import bulk
            bulk(self.es_client, documents_to_index, refresh=True)
            
            # Persist FAISS index
            self._save_faiss_index()
            
            logger.info(f"Successfully built indexes for {len(document_chunks)} chunks")
            
        except Exception as e:
            logger.error(f"Failed to build indexes: {e}")
            raise
    
    def search(
        self,
        query: str,
        query_embedding: Optional[np.ndarray] = None,
        top_k: int = 10,
        vector_top_k: Optional[int] = None,
        lexical_top_k: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform hybrid search combining FAISS vector search and Elasticsearch lexical search.
        
        Args:
            query: Text query string
            query_embedding: Query embedding vector (required for vector search)
            top_k: Number of final results to return
            vector_top_k: Number of results to retrieve from FAISS (default: top_k * 2)
            lexical_top_k: Number of results to retrieve from Elasticsearch (default: top_k * 2)
        
        Returns:
            List of search results with combined relevance scores
        """
        vector_top_k = vector_top_k or (top_k * 2)
        lexical_top_k = lexical_top_k or (top_k * 2)
        
        try:
            # Perform vector search
            vector_results = []
            if query_embedding is not None:
                vector_results = self._vector_search(query_embedding, vector_top_k)
            
            # Perform lexical search
            lexical_results = self._lexical_search(query, lexical_top_k)
            
            # Combine results
            combined_results = self._combine_search_results(vector_results, lexical_results)
            
            # Return top-k results
            return combined_results[:top_k]
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            raise
    
    def _vector_search(
        self,
        query_embedding: np.ndarray,
        top_k: int
    ) -> List[Dict[str, Any]]:
        """Perform FAISS vector similarity search."""
        if self.faiss_index is None or self.faiss_index.ntotal == 0:
            return []
        
        # Normalize query embedding
        query_embedding = query_embedding / np.linalg.norm(query_embedding)
        query_embedding = query_embedding.astype(np.float32).reshape(1, -1)
        
        # Search FAISS index
        similarities, indices = self.faiss_index.search(query_embedding, top_k)
        
        results = []
        for i, (similarity, idx) in enumerate(zip(similarities[0], indices[0])):
            if idx == -1:  # FAISS returns -1 for invalid indices
                continue
            
            # Find document ID for this index
            doc_id = None
            for did, index_pos in self.id_to_index.items():
                if index_pos == idx:
                    doc_id = did
                    break
            
            if doc_id and doc_id in self.document_metadata:
                result = {
                    'document_id': doc_id,
                    'content': self.document_metadata[doc_id]['content'],
                    'title': self.document_metadata[doc_id].get('title', ''),
                    'metadata': self.document_metadata[doc_id].get('metadata', {}),
                    'vector_score': float(similarity),
                    'search_type': 'vector'
                }
                results.append(result)
        
        return results
    
    def _lexical_search(
        self,
        query: str,
        top_k: int
    ) -> List[Dict[str, Any]]:
        """Perform Elasticsearch lexical search."""
        try:
            search_body = {
                "query": {
                    "multi_match": {
                        "query": query,
                        "fields": ["content^1.0", "title^2.0"],
                        "type": "best_fields",
                        "fuzziness": "AUTO"
                    }
                },
                "size": top_k,
                "highlight": {
                    "fields": {
                        "content": {},
                        "title": {}
                    }
                }
            }
            
            response = self.es_client.search(
                index=self.index_name,
                body=search_body
            )
            
            results = []
            for hit in response['hits']['hits']:
                result = {
                    'document_id': hit['_id'],
                    'content': hit['_source']['content'],
                    'title': hit['_source'].get('title', ''),
                    'metadata': hit['_source'].get('metadata', {}),
                    'lexical_score': hit['_score'],
                    'search_type': 'lexical',
                    'highlight': hit.get('highlight', {})
                }
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Lexical search failed: {e}")
            return []
    
    def _combine_search_results(
        self,
        vector_results: List[Dict[str, Any]],
        lexical_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Combine and rank results from vector and lexical searches."""
        # Normalize scores
        if vector_results:
            max_vector_score = max(r['vector_score'] for r in vector_results)
            min_vector_score = min(r['vector_score'] for r in vector_results)
            vector_score_range = max_vector_score - min_vector_score
            
            if vector_score_range > 0:
                for result in vector_results:
                    result['normalized_vector_score'] = (
                        (result['vector_score'] - min_vector_score) / vector_score_range
                    )
            else:
                for result in vector_results:
                    result['normalized_vector_score'] = 1.0
        
        if lexical_results:
            max_lexical_score = max(r['lexical_score'] for r in lexical_results)
            min_lexical_score = min(r['lexical_score'] for r in lexical_results)
            lexical_score_range = max_lexical_score - min_lexical_score
            
            if lexical_score_range > 0:
                for result in lexical_results:
                    result['normalized_lexical_score'] = (
                        (result['lexical_score'] - min_lexical_score) / lexical_score_range
                    )
            else:
                for result in lexical_results:
                    result['normalized_lexical_score'] = 1.0
        
        # Merge results by document ID
        combined = {}
        
        # Add vector results
        for result in vector_results:
            doc_id = result['document_id']
            combined[doc_id] = result.copy()
            combined[doc_id]['combined_score'] = (
                self.vector_weight * result['normalized_vector_score']
            )
        
        # Add/merge lexical results
        for result in lexical_results:
            doc_id = result['document_id']
            if doc_id in combined:
                # Merge scores
                combined[doc_id]['lexical_score'] = result['lexical_score']
                combined[doc_id]['normalized_lexical_score'] = result['normalized_lexical_score']
                combined[doc_id]['highlight'] = result.get('highlight', {})
                combined[doc_id]['combined_score'] += (
                    self.lexical_weight * result['normalized_lexical_score']
                )
                combined[doc_id]['search_type'] = 'hybrid'
            else:
                # New result from lexical search only
                combined[doc_id] = result.copy()
                combined[doc_id]['normalized_vector_score'] = 0.0
                combined[doc_id]['vector_score'] = 0.0
                combined[doc_id]['combined_score'] = (
                    self.lexical_weight * result['normalized_lexical_score']
                )
        
        # Sort by combined score
        sorted_results = sorted(
            combined.values(),
            key=lambda x: x['combined_score'],
            reverse=True
        )
        
        return sorted_results
    
    def _save_faiss_index(self) -> None:
        """Save FAISS index and metadata to disk."""
        try:
            # Save FAISS index
            faiss_file = self.faiss_index_path / f"{self.index_name}.faiss"
            faiss.write_index(self.faiss_index, str(faiss_file))
            
            # Save metadata
            metadata_file = self.faiss_index_path / f"{self.index_name}_metadata.pkl"
            with open(metadata_file, 'wb') as f:
                pickle.dump({
                    'document_metadata': self.document_metadata,
                    'id_to_index': self.id_to_index,
                    'vector_dimension': self.vector_dimension
                }, f)
            
            logger.info(f"FAISS index saved to {faiss_file}")
            
        except Exception as e:
            logger.error(f"Failed to save FAISS index: {e}")
            raise
    
    def _load_faiss_index(self) -> bool:
        """Load FAISS index and metadata from disk."""
        try:
            faiss_file = self.faiss_index_path / f"{self.index_name}.faiss"
            metadata_file = self.faiss_index_path / f"{self.index_name}_metadata.pkl"
            
            if not faiss_file.exists() or not metadata_file.exists():
                return False
            
            # Load FAISS index
            self.faiss_index = faiss.read_index(str(faiss_file))
            
            # Load metadata
            with open(metadata_file, 'rb') as f:
                data = pickle.load(f)
                self.document_metadata = data['document_metadata']
                self.id_to_index = data['id_to_index']
                
                # Validate vector dimension
                if data['vector_dimension'] != self.vector_dimension:
                    logger.warning(
                        f"Loaded index dimension {data['vector_dimension']} "
                        f"doesn't match current dimension {self.vector_dimension}"
                    )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to load FAISS index: {e}")
            return False
    
    def _clear_indexes(self) -> None:
        """Clear existing indexes."""
        # Clear FAISS index
        self.faiss_index = faiss.IndexFlatIP(self.vector_dimension)
        
        # Clear metadata
        self.document_metadata = {}
        self.id_to_index = {}
        
        # Clear Elasticsearch index
        try:
            if self.es_client.indices.exists(index=self.index_name):
                self.es_client.indices.delete(index=self.index_name)
                self._create_elasticsearch_index()
        except Exception as e:
            logger.error(f"Failed to clear Elasticsearch index: {e}")
    
    def get_index_stats(self) -> Dict[str, Any]:
        """Get statistics about the current indexes."""
        stats = {
            'faiss_total_vectors': self.faiss_index.ntotal if self.faiss_index else 0,
            'faiss_dimension': self.vector_dimension,
            'metadata_count': len(self.document_metadata),
            'elasticsearch_connected': False,
            'elasticsearch_doc_count': 0
        }
        
        try:
            if self.es_client and self.es_client.ping():
                stats['elasticsearch_connected'] = True
                if self.es_client.indices.exists(index=self.index_name):
                    count_response = self.es_client.count(index=self.index_name)
                    stats['elasticsearch_doc_count'] = count_response['count']
        except Exception as e:
            logger.error(f"Failed to get Elasticsearch stats: {e}")
        
        return stats
    
    def update_search_weights(self, vector_weight: float, lexical_weight: float) -> None:
        """Update the weighting scheme for hybrid search."""
        if abs(vector_weight + lexical_weight - 1.0) > 0.001:
            raise ValueError("Vector weight and lexical weight must sum to 1.0")
        
        self.vector_weight = vector_weight
        self.lexical_weight = lexical_weight
        logger.info(f"Updated search weights: vector={vector_weight}, lexical={lexical_weight}")
    
    def close(self) -> None:
        """Clean up resources."""
        try:
            if self.es_client:
                self.es_client.close()
                logger.info("Elasticsearch client closed")
        except Exception as e:
            logger.error(f"Error closing Elasticsearch client: {e}")