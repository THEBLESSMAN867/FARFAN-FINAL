from typing import List, Dict, Any, Optional, Union
import hashlib
import numpy as np
from dataclasses import dataclass, field
from enum import Enum
import logging
from scipy import sparse
from scipy.linalg import eigh
from scipy.spatial.distance import pdist, squareform
from scipy.optimize import minimize
from sklearn.manifold import MDS
from sklearn.neighbors import NearestNeighbors
from sklearn.metrics import pairwise_distances
import warnings

try:
    from sentence_transformers import SentenceTransformer
    HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    HAS_SENTENCE_TRANSFORMERS = False

from farfan.microservices.tracing import TraceManager, TraceEventType
from tracing.decorators import trace_pipeline_stage


class EmbeddingModelType(Enum):
    """Supported embedding model types."""
    SIMULATED = "simulated"
    SENTENCE_TRANSFORMER = "sentence_transformer"


class EmbeddingError(Exception):
    """Base exception for embedding operations."""
    pass


class ChainIdNotFoundError(EmbeddingError):
    """Raised when chain_id is not found in chunk data."""
    pass


class ChunkNodeNotFoundError(EmbeddingError):
    """Raised when chunk node structure is missing required fields."""
    pass


class ModelNotSupportedError(EmbeddingError):
    """Raised when requested embedding model is not supported."""
    pass


class BatchProcessingError(EmbeddingError):
    """Raised when batch processing fails."""
    pass


class EmbeddingGeometry:
    """Handles Riemannian geometry computations on embedding manifolds."""
    
    def __init__(self, embedding_dim: int = 768):
        self.embedding_dim = embedding_dim
    
    def compute_riemannian_metric(self, embeddings: np.ndarray, k: int = 10) -> np.ndarray:
        """Compute the Riemannian metric tensor using local neighborhood structure."""
        n_points = embeddings.shape[0]
        if n_points < k:
            k = min(n_points - 1, 5)
        
        nbrs = NearestNeighbors(n_neighbors=k).fit(embeddings)
        distances, indices = nbrs.kneighbors(embeddings)
        
        # Compute local covariance matrices as approximation to metric tensor
        metric_tensors = []
        for i in range(n_points):
            neighbors = embeddings[indices[i]]
            centered_neighbors = neighbors - neighbors.mean(axis=0)
            cov_matrix = np.cov(centered_neighbors.T)
            # Regularize for numerical stability
            cov_matrix += np.eye(self.embedding_dim) * 1e-6
            metric_tensors.append(cov_matrix)
        
        return np.array(metric_tensors)
    
    def geodesic_distance(self, embeddings: np.ndarray, metric_tensors: np.ndarray) -> np.ndarray:
        """Compute geodesic distances using the Riemannian metric."""
        n_points = embeddings.shape[0]
        geodesic_dists = np.zeros((n_points, n_points))
        
        for i in range(n_points):
            for j in range(i + 1, n_points):
                # Simple approximation: weighted Euclidean distance
                diff = embeddings[i] - embeddings[j]
                avg_metric = (metric_tensors[i] + metric_tensors[j]) / 2
                
                try:
                    inv_metric = np.linalg.pinv(avg_metric)
                    dist = np.sqrt(diff.T @ inv_metric @ diff)
                except np.linalg.LinAlgError:
                    dist = np.linalg.norm(diff)  # Fallback to Euclidean
                
                geodesic_dists[i, j] = geodesic_dists[j, i] = dist
        
        return geodesic_dists


class ManifoldAnalyzer:
    """Analyzes topological properties of embedding manifolds."""
    
    def __init__(self, max_dimension: int = 3):
        self.max_dimension = max_dimension
    
    def compute_laplacian_eigenvalues(self, embeddings: np.ndarray, k: int = 10) -> np.ndarray:
        """Compute eigenvalues of the graph Laplacian for spectral analysis."""
        n_points = embeddings.shape[0]
        if n_points < k:
            k = min(n_points - 1, 5)
        
        # Build k-NN graph
        nbrs = NearestNeighbors(n_neighbors=k).fit(embeddings)
        distances, indices = nbrs.kneighbors(embeddings)
        
        # Create adjacency matrix with Gaussian weights
        adjacency = np.zeros((n_points, n_points))
        sigma = np.median(distances[:, 1:])  # Exclude self-distance
        
        for i in range(n_points):
            for j in range(1, k):  # Skip self-connection
                neighbor_idx = indices[i, j]
                weight = np.exp(-(distances[i, j] ** 2) / (2 * sigma ** 2))
                adjacency[i, neighbor_idx] = weight
                adjacency[neighbor_idx, i] = weight  # Symmetric
        
        # Compute normalized Laplacian
        degree = np.sum(adjacency, axis=1)
        degree[degree == 0] = 1  # Avoid division by zero
        degree_sqrt_inv = np.diag(1.0 / np.sqrt(degree))
        
        laplacian = np.eye(n_points) - degree_sqrt_inv @ adjacency @ degree_sqrt_inv
        
        # Compute eigenvalues
        try:
            eigenvalues = eigh(laplacian, eigvals_only=True)
            return np.sort(eigenvalues)
        except np.linalg.LinAlgError:
            warnings.warn("Eigenvalue computation failed, returning zeros")
            return np.zeros(n_points)
    
    def estimate_betti_numbers(self, embeddings: np.ndarray, max_scale: float = 2.0, n_scales: int = 20) -> Dict[int, float]:
        """Estimate Betti numbers using simplified persistent homology."""
        # This is a simplified approximation - full persistent homology would require specialized libraries
        distances = pairwise_distances(embeddings)
        scales = np.linspace(0.1, max_scale, n_scales)
        
        betti_0_persistence = []
        betti_1_persistence = []
        
        for scale in scales:
            # Build Rips complex at this scale
            adjacency = distances <= scale
            n_components = self._count_connected_components(adjacency)
            
            # Estimate Betti numbers
            n_points = embeddings.shape[0]
            n_edges = np.sum(adjacency) // 2  # Undirected edges
            
            betti_0 = n_components
            # Rough approximation for Betti_1 (cycles)
            betti_1 = max(0, n_edges - n_points + n_components)
            
            betti_0_persistence.append(betti_0)
            betti_1_persistence.append(betti_1)
        
        # Return average persistence-weighted Betti numbers
        return {
            0: np.mean(betti_0_persistence),
            1: np.mean(betti_1_persistence)
        }
    
    def _count_connected_components(self, adjacency: np.ndarray) -> int:
        """Count connected components in adjacency matrix."""
        n = adjacency.shape[0]
        visited = np.zeros(n, dtype=bool)
        components = 0
        
        for i in range(n):
            if not visited[i]:
                self._dfs(adjacency, i, visited)
                components += 1
        
        return components
    
    def _dfs(self, adjacency: np.ndarray, node: int, visited: np.ndarray):
        """Depth-first search for connected components."""
        visited[node] = True
        for neighbor in range(adjacency.shape[0]):
            if adjacency[node, neighbor] and not visited[neighbor]:
                self._dfs(adjacency, neighbor, visited)


class SpectralAnalyzer:
    """Performs spectral analysis and optimal transport computations."""
    
    def __init__(self):
        pass
    
    def gromov_wasserstein_distance(self, embeddings1: np.ndarray, embeddings2: np.ndarray, 
                                   metric: str = 'euclidean', max_iter: int = 100) -> float:
        """Compute approximate Gromov-Wasserstein distance between embedding spaces."""
        # Compute distance matrices
        dist1 = pairwise_distances(embeddings1, metric=metric)
        dist2 = pairwise_distances(embeddings2, metric=metric)
        
        n1, n2 = dist1.shape[0], dist2.shape[0]
        
        # Initialize uniform distributions
        p = np.ones(n1) / n1
        q = np.ones(n2) / n2
        
        # Initialize transport plan
        T = np.ones((n1, n2)) / (n1 * n2)
        
        # Simplified Gromov-Wasserstein computation using entropic regularization
        for _ in range(max_iter):
            # Compute cost tensor
            C = self._gw_cost_tensor(dist1, dist2, T)
            
            # Update transport plan (simplified Sinkhorn-like update)
            T_new = np.exp(-C)
            T_new = T_new * (p[:, np.newaxis] / T_new.sum(axis=1, keepdims=True))
            T_new = T_new * (q[np.newaxis, :] / T_new.sum(axis=0, keepdims=True))
            
            # Check convergence
            if np.allclose(T, T_new, atol=1e-6):
                break
            T = T_new
        
        # Compute final distance
        gw_distance = np.sum(T * C)
        return gw_distance
    
    def _gw_cost_tensor(self, dist1: np.ndarray, dist2: np.ndarray, T: np.ndarray) -> np.ndarray:
        """Compute the Gromov-Wasserstein cost tensor."""
        n1, n2 = T.shape
        C = np.zeros((n1, n2))
        
        for i in range(n1):
            for j in range(n2):
                cost = 0
                for k in range(n1):
                    for l in range(n2):
                        cost += T[k, l] * (dist1[i, k] - dist2[j, l]) ** 2
                C[i, j] = cost
        
        return C
    
    def spectral_embedding_alignment(self, embeddings1: np.ndarray, embeddings2: np.ndarray, 
                                   n_components: int = 10) -> Dict[str, Any]:
        """Align embedding spaces using spectral methods."""
        # Compute Laplacian eigenvalues for both spaces
        manifold_analyzer = ManifoldAnalyzer()
        
        eigenvals1 = manifold_analyzer.compute_laplacian_eigenvalues(embeddings1)
        eigenvals2 = manifold_analyzer.compute_laplacian_eigenvalues(embeddings2)
        
        # Compare spectral properties
        min_len = min(len(eigenvals1), len(eigenvals2), n_components)
        spectral_distance = np.linalg.norm(eigenvals1[:min_len] - eigenvals2[:min_len])
        
        # Procrustes analysis for alignment
        if embeddings1.shape[1] == embeddings2.shape[1] and embeddings1.shape[0] == embeddings2.shape[0]:
            # Center the embeddings
            centered1 = embeddings1 - embeddings1.mean(axis=0)
            centered2 = embeddings2 - embeddings2.mean(axis=0)
            
            # SVD for optimal rotation
            try:
                U, _, Vt = np.linalg.svd(centered1.T @ centered2)
                rotation_matrix = U @ Vt
                aligned_embeddings2 = centered2 @ rotation_matrix
                
                alignment_error = np.linalg.norm(centered1 - aligned_embeddings2, 'fro')
            except np.linalg.LinAlgError:
                alignment_error = float('inf')
                rotation_matrix = np.eye(embeddings1.shape[1])
        else:
            alignment_error = float('inf')
            rotation_matrix = None
        
        return {
            'spectral_distance': spectral_distance,
            'alignment_error': alignment_error,
            'rotation_matrix': rotation_matrix,
            'eigenvalues_1': eigenvals1[:n_components],
            'eigenvalues_2': eigenvals2[:n_components]
        }


@dataclass
class EmbeddingConfig:
    """Configuration for embedding generation."""
    model_type: EmbeddingModelType = EmbeddingModelType.SIMULATED
    model_name: str = "all-MiniLM-L6-v2"
    embedding_dim: int = 384
    batch_size: int = 32
    normalize_embeddings: bool = True
    device: Optional[str] = None
    max_seq_length: int = 512
    similarity_threshold: float = 0.7
    cache_embeddings: bool = True
    
    # Simulated model parameters
    simulated_seed: int = 42
    simulated_noise_factor: float = 0.1
    
    # Performance settings
    use_vectorized_similarity: bool = True
    similarity_batch_size: int = 1000


class EmbeddingGenerator:
    """Advanced embedding generator with batch processing and configurable architecture."""
    
    def __init__(self, config: Optional[EmbeddingConfig] = None, 
                 geometric_analysis: bool = False):
        self.config = config or EmbeddingConfig()
        self.geometric_analysis = geometric_analysis
        self.trace_manager = TraceManager()
        self.model = None
        self.logger = logging.getLogger(__name__)
        
        # Initialize geometric analysis components if enabled
        if self.geometric_analysis:
            self.embedding_geometry = EmbeddingGeometry(self.config.embedding_dim)
            self.manifold_analyzer = ManifoldAnalyzer()
            self.spectral_analyzer = SpectralAnalyzer()
        
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize the embedding model based on configuration."""
        if self.config.model_type == EmbeddingModelType.SENTENCE_TRANSFORMER:
            if not HAS_SENTENCE_TRANSFORMERS:
                raise ModelNotSupportedError(
                    "sentence-transformers is required but not installed. "
                    "Install with: pip install sentence-transformers"
                )
            
            try:
                self.model = SentenceTransformer(
                    self.config.model_name,
                    device=self.config.device
                )
                self.model.max_seq_length = self.config.max_seq_length
                
                # Update embedding dimension based on actual model
                self.config.embedding_dim = self.model.get_sentence_embedding_dimension()
                
            except Exception as e:
                raise ModelNotSupportedError(f"Failed to load model {self.config.model_name}: {e}")
        
        elif self.config.model_type == EmbeddingModelType.SIMULATED:
            # Simulated model doesn't need initialization
            self.model = None
        else:
            raise ModelNotSupportedError(f"Unsupported model type: {self.config.model_type}")
    
    def _validate_chunk_structure(self, chunk: Dict[str, Any]) -> None:
        """Validate that chunk has required structure."""
        if "chain_id" not in chunk:
            raise ChainIdNotFoundError(
                f"chunk missing required 'chain_id' field. Available keys: {list(chunk.keys())}"
            )
        
        required_fields = ["text", "chunk_id"]
        missing_fields = [field for field in required_fields if field not in chunk]
        if missing_fields:
            raise ChunkNodeNotFoundError(
                f"chunk missing required fields: {missing_fields}. Available keys: {list(chunk.keys())}"
            )
    
    def _extract_texts(self, chunks: List[Dict[str, Any]]) -> List[str]:
        """Extract text content from chunks with validation."""
        texts = []
        for i, chunk in enumerate(chunks):
            try:
                self._validate_chunk_structure(chunk)
                text = chunk.get("text", "").strip()
                if not text:
                    self.logger.warning(f"Chunk {i} has empty text content")
                texts.append(text)
            except (ChainIdNotFoundError, ChunkNodeNotFoundError) as e:
                raise BatchProcessingError(f"Error processing chunk {i}: {e}")
        return texts
    
    def _generate_simulated_embedding(self, text: str) -> np.ndarray:
        """Generate simulated embedding using deterministic hash-based approach."""
        text_hash = hash(text + str(self.config.simulated_seed))
        np.random.seed(abs(text_hash) % (2**31))
        
        # Generate base embedding
        embedding = np.random.normal(0, 1, self.config.embedding_dim)
        
        # Add content-dependent variation
        text_features = np.array([
            len(text),
            text.count(' '),
            text.count('.'),
            sum(ord(c) for c in text[:10]) % 100
        ])
        
        # Incorporate text features into embedding
        if len(text_features) <= self.config.embedding_dim:
            embedding[:len(text_features)] += text_features * self.config.simulated_noise_factor
        
        if self.config.normalize_embeddings:
            norm = np.linalg.norm(embedding)
            if norm > 0:
                embedding = embedding / norm
        
        return embedding.astype(np.float32)
    
    def _generate_batch_embeddings(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for batch of texts."""
        if self.config.model_type == EmbeddingModelType.SENTENCE_TRANSFORMER:
            try:
                embeddings = self.model.encode(
                    texts,
                    batch_size=self.config.batch_size,
                    normalize_embeddings=self.config.normalize_embeddings,
                    convert_to_numpy=True
                )
                return embeddings.astype(np.float32)
            except Exception as e:
                raise BatchProcessingError(f"Sentence transformer encoding failed: {e}")
        
        elif self.config.model_type == EmbeddingModelType.SIMULATED:
            embeddings = np.array([
                self._generate_simulated_embedding(text) for text in texts
            ])
            return embeddings
        
        else:
            raise ModelNotSupportedError(f"Unsupported model type: {self.config.model_type}")
    
    @trace_pipeline_stage("embedding_generation")
    def generate_embeddings(self, chunks: List[Dict[str, Any]], 
                          model_name: Optional[str] = None, 
                          perform_geometric_analysis: bool = False) -> List[Dict[str, Any]]:
        """Generate embeddings for text chunks with batch processing and comprehensive error handling."""
        if not chunks:
            return []
        
        model_name = model_name or self.config.model_name
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.EMBEDDING_GENERATION,
            parent_trace_id,
            {
                "model_name": model_name,
                "model_type": self.config.model_type.value,
                "batch_size": self.config.batch_size,
                "total_chunks": len(chunks),
                "embedding_dimension": self.config.embedding_dim
            }
        ) as batch_trace_id:
            
            try:
                # Extract and validate texts
                texts = self._extract_texts(chunks)
                
                # Generate embeddings in batch
                embeddings = self._generate_batch_embeddings(texts)
                
                # Build results with comprehensive metadata
                results = []
                for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                    chunk_id = chunk["chunk_id"]
                    chain_id = chunk["chain_id"]
                    source_trace_id = chunk.get("trace_id")
                    
                    embedding_id = hashlib.md5(
                        f"{chunk_id}_{chain_id}_{model_name}_{hash(tuple(embedding[:10]))}".encode()
                    ).hexdigest()
                    
                    # Update source chunk lineage
                    if source_trace_id:
                        try:
                            self.trace_manager.update_lineage(source_trace_id, embedding_ids=[embedding_id])
                        except ValueError as e:
                            self.logger.warning(f"Failed to update lineage for chunk {chunk_id}: {e}")
                    
                    results.append({
                        "embedding_id": embedding_id,
                        "chunk_id": chunk_id,
                        "chain_id": chain_id,
                        "embedding": embedding.tolist(),
                        "model_name": model_name,
                        "model_type": self.config.model_type.value,
                        "embedding_dimension": len(embedding),
                        "source_text_length": len(texts[i]),
                        "source_document_id": chunk.get("source_document_id"),
                        "source_path": chunk.get("source_path"),
                        "source_section": chunk.get("source_section"),
                        "trace_id": batch_trace_id,
                        "chunk_trace_id": source_trace_id,
                        "normalized": self.config.normalize_embeddings
                    })
                
                self.trace_manager.end_trace(
                    batch_trace_id,
                    "success",
                    additional_metadata={
                        "embeddings_generated": len(results),
                        "embedding_ids": [r["embedding_id"] for r in results]
                    }
                )
                
                # Perform geometric analysis if requested and enabled
                if perform_geometric_analysis and self.geometric_analysis and len(results) >= 3:
                    geometric_analysis = self.compute_geometric_analysis(results)
                    for result in results:
                        result["geometric_analysis"] = geometric_analysis
                
                return results
                
            except Exception as e:
                self.trace_manager.end_trace(batch_trace_id, "error", str(e))
                raise
    
    @trace_pipeline_stage("embedding_generation")
    def generate_query_embedding(self, query: str, model_name: Optional[str] = None) -> Dict[str, Any]:
        """Generate embedding for a query with trace tracking."""
        if not query.strip():
            raise EmbeddingError("Cannot generate embedding for empty query")
        
        model_name = model_name or self.config.model_name
        
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.EMBEDDING_GENERATION,
            parent_trace_id,
            {
                "query_type": "search_query",
                "model_name": model_name,
                "model_type": self.config.model_type.value,
                "query_length": len(query),
                "embedding_dimension": self.config.embedding_dim,
                "query_preview": query[:100]
            }
        ) as query_embedding_trace_id:
            
            try:
                # Generate embedding for single query
                embedding = self._generate_batch_embeddings([query])[0]
                
                query_embedding_id = hashlib.md5(
                    f"query_{model_name}_{hash(tuple(embedding[:10]))}".encode()
                ).hexdigest()
                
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
                    "embedding": embedding.tolist(),
                    "model_name": model_name,
                    "model_type": self.config.model_type.value,
                    "embedding_dimension": len(embedding),
                    "trace_id": query_embedding_trace_id,
                    "normalized": self.config.normalize_embeddings
                }
                
            except Exception as e:
                self.trace_manager.end_trace(query_embedding_trace_id, "error", str(e))
                raise EmbeddingError(f"Failed to generate query embedding: {e}")
    
    def vectorized_similarity_search(
        self,
        query_embedding: Union[List[float], np.ndarray],
        candidate_embeddings: List[Union[List[float], np.ndarray]],
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """Perform vectorized similarity search with optimized operations."""
        if not candidate_embeddings:
            return []
        
        # Convert to numpy arrays
        if isinstance(query_embedding, list):
            query_embedding = np.array(query_embedding, dtype=np.float32)
        
        candidate_matrix = np.array([
            emb if isinstance(emb, np.ndarray) else np.array(emb, dtype=np.float32)
            for emb in candidate_embeddings
        ])
        
        # Ensure query embedding is 2D for matrix operations
        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)
        
        # Vectorized cosine similarity computation
        # Normalize embeddings if not already normalized
        if not self.config.normalize_embeddings:
            query_norm = np.linalg.norm(query_embedding, axis=1, keepdims=True)
            candidate_norms = np.linalg.norm(candidate_matrix, axis=1, keepdims=True)
            
            query_embedding = query_embedding / np.maximum(query_norm, 1e-8)
            candidate_matrix = candidate_matrix / np.maximum(candidate_norms, 1e-8)
        
        # Compute similarities in batches for memory efficiency
        similarities = []
        batch_size = self.config.similarity_batch_size
        
        for i in range(0, len(candidate_matrix), batch_size):
            batch = candidate_matrix[i:i + batch_size]
            batch_similarities = np.dot(query_embedding, batch.T).flatten()
            similarities.extend(batch_similarities)
        
        similarities = np.array(similarities)
        
        # Get top-k indices
        top_indices = np.argpartition(similarities, -top_k)[-top_k:]
        top_indices = top_indices[np.argsort(similarities[top_indices])[::-1]]
        
        # Return results with scores
        results = []
        for idx in top_indices:
            if similarities[idx] >= self.config.similarity_threshold:
                results.append({
                    "index": int(idx),
                    "similarity_score": float(similarities[idx]),
                    "embedding": candidate_embeddings[idx]
                })
        
        return results
    
    def batch_similarity_search(
        self,
        queries: List[Dict[str, Any]],
        candidate_embeddings: List[Dict[str, Any]],
        top_k: int = 10
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Perform batch similarity search for multiple queries."""
        if not queries or not candidate_embeddings:
            return {}
        
        # Extract embeddings
        query_embeddings = [q["embedding"] for q in queries]
        candidate_embs = [c["embedding"] for c in candidate_embeddings]
        
        results = {}
        for i, (query, query_emb) in enumerate(zip(queries, query_embeddings)):
            query_id = query.get("embedding_id", f"query_{i}")
            
            similarity_results = self.vectorized_similarity_search(
                query_emb, candidate_embs, top_k
            )
            
            # Enrich results with candidate metadata
            enriched_results = []
            for sim_result in similarity_results:
                candidate_idx = sim_result["index"]
                candidate = candidate_embeddings[candidate_idx]
                
                enriched_results.append({
                    **sim_result,
                    "candidate_id": candidate.get("embedding_id", f"candidate_{candidate_idx}"),
                    "chunk_id": candidate.get("chunk_id"),
                    "chain_id": candidate.get("chain_id"),
                    "source_document_id": candidate.get("source_document_id"),
                    "source_section": candidate.get("source_section")
                })
            
            results[query_id] = enriched_results
        
        return results
    
    def compute_geometric_analysis(self, embeddings_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Perform comprehensive geometric analysis on a batch of embeddings."""
        if not self.geometric_analysis:
            return {"geometric_analysis": "disabled"}
        
        # Extract embeddings as numpy array
        embeddings = np.array([item["embedding"] for item in embeddings_data])
        
        if len(embeddings) < 3:
            return {"error": "insufficient_embeddings", "required_minimum": 3}
        
        analysis_results = {}
        
        try:
            # Riemannian metric analysis
            metric_tensors = self.embedding_geometry.compute_riemannian_metric(embeddings)
            geodesic_distances = self.embedding_geometry.geodesic_distance(embeddings, metric_tensors)
            
            analysis_results["riemannian_metrics"] = {
                "metric_determinants": [np.linalg.det(tensor) for tensor in metric_tensors],
                "mean_geodesic_distance": float(np.mean(geodesic_distances[geodesic_distances > 0])),
                "geodesic_distance_std": float(np.std(geodesic_distances[geodesic_distances > 0]))
            }
            
            # Spectral analysis
            eigenvalues = self.manifold_analyzer.compute_laplacian_eigenvalues(embeddings)
            analysis_results["spectral_properties"] = {
                "eigenvalues": eigenvalues[:20].tolist(),  # First 20 eigenvalues
                "spectral_gap": float(eigenvalues[1] - eigenvalues[0]) if len(eigenvalues) > 1 else 0.0,
                "effective_dimension": self._estimate_effective_dimension(eigenvalues)
            }
            
            # Topological analysis
            betti_numbers = self.manifold_analyzer.estimate_betti_numbers(embeddings)
            analysis_results["topological_properties"] = {
                "betti_numbers": betti_numbers,
                "euler_characteristic": betti_numbers.get(0, 0) - betti_numbers.get(1, 0)
            }
            
            # Manifold alignment metrics
            if len(embeddings) > 10:  # Split for alignment test
                mid = len(embeddings) // 2
                embeddings1, embeddings2 = embeddings[:mid], embeddings[mid:2*mid]
                
                if len(embeddings1) == len(embeddings2):
                    alignment_results = self.spectral_analyzer.spectral_embedding_alignment(
                        embeddings1, embeddings2
                    )
                    analysis_results["manifold_alignment"] = alignment_results
                    
                    # Gromov-Wasserstein distance
                    gw_distance = self.spectral_analyzer.gromov_wasserstein_distance(
                        embeddings1, embeddings2
                    )
                    analysis_results["gromov_wasserstein_distance"] = float(gw_distance)
            
        except Exception as e:
            analysis_results["error"] = str(e)
        
        return analysis_results
    
    def _estimate_effective_dimension(self, eigenvalues: np.ndarray, threshold: float = 0.9) -> int:
        """Estimate the effective dimension of the manifold using eigenvalue decay."""
        if len(eigenvalues) == 0:
            return 0
        
        # Normalize eigenvalues
        eigenvalues = np.sort(eigenvalues)[::-1]  # Descending order
        total_variance = np.sum(eigenvalues)
        
        if total_variance == 0:
            return 0
        
        cumulative_variance = np.cumsum(eigenvalues) / total_variance
        effective_dim = np.argmax(cumulative_variance >= threshold) + 1
        
        return int(effective_dim)
    
    def validate_embedding_isometry(self, embeddings1: List[Dict[str, Any]], 
                                  embeddings2: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate isometric properties between two embedding spaces."""
        if not self.geometric_analysis:
            return {"geometric_analysis": "disabled"}
        
        emb1 = np.array([item["embedding"] for item in embeddings1])
        emb2 = np.array([item["embedding"] for item in embeddings2])
        
        if len(emb1) != len(emb2):
            return {"error": "embedding_count_mismatch"}
        
        validation_results = {}
        
        try:
            # Distance preservation check
            dist1 = pairwise_distances(emb1)
            dist2 = pairwise_distances(emb2)
            
            distance_correlation = np.corrcoef(dist1.flatten(), dist2.flatten())[0, 1]
            distance_rmse = np.sqrt(np.mean((dist1 - dist2) ** 2))
            
            validation_results["distance_preservation"] = {
                "correlation": float(distance_correlation),
                "rmse": float(distance_rmse),
                "is_isometric": distance_correlation > 0.95 and distance_rmse < 0.1
            }
            
            # Spectral alignment
            alignment_results = self.spectral_analyzer.spectral_embedding_alignment(emb1, emb2)
            validation_results.update(alignment_results)
            
            # Gromov-Wasserstein distance for metric structure comparison
            gw_distance = self.spectral_analyzer.gromov_wasserstein_distance(emb1, emb2)
            validation_results["metric_structure_distance"] = float(gw_distance)
            
            # Overall isometry assessment
            is_isometric = (
                validation_results["distance_preservation"]["is_isometric"] and
                alignment_results["spectral_distance"] < 0.1 and
                gw_distance < 0.5
            )
            
            validation_results["overall_isometry"] = {
                "is_isometric": is_isometric,
                "confidence": self._compute_isometry_confidence(validation_results)
            }
            
        except Exception as e:
            validation_results["error"] = str(e)
        
        return validation_results
    
    def _compute_isometry_confidence(self, validation_results: Dict[str, Any]) -> float:
        """Compute confidence score for isometry validation."""
        confidence_factors = []
        
        # Distance preservation confidence
        if "distance_preservation" in validation_results:
            correlation = validation_results["distance_preservation"]["correlation"]
            confidence_factors.append(max(0, correlation))
        
        # Spectral distance confidence (inverse relationship)
        if "spectral_distance" in validation_results:
            spectral_dist = validation_results["spectral_distance"]
            confidence_factors.append(max(0, 1 - spectral_dist))
        
        # Gromov-Wasserstein confidence (inverse relationship)
        if "metric_structure_distance" in validation_results:
            gw_dist = validation_results["metric_structure_distance"]
            confidence_factors.append(max(0, 1 - gw_dist / 2))  # Normalize by expected range
        
        if not confidence_factors:
            return 0.0
        
        return float(np.mean(confidence_factors))
    
    # Deprecated method - kept for backward compatibility
    @trace_pipeline_stage("embedding_generation") 
    def batch_generate_embeddings(self, chunks: List[Dict[str, Any]], 
                                batch_size: int = 32, model_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Deprecated: Use generate_embeddings instead."""
        self.logger.warning("batch_generate_embeddings is deprecated. Use generate_embeddings instead.")
        return self.generate_embeddings(chunks, model_name)