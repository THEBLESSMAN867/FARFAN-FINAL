"""
Índice vectorial usando FAISS para búsqueda semántica aproximada.
"""

import faiss
import numpy as np
import pickle
import os
from typing import List, Tuple, Dict, Any, Optional
import logging
from .models import ChunkEmbedding, SearchResult

logger = logging.getLogger(__name__)


class VectorIndex:
    """Índice vectorial FAISS para búsqueda semántica."""
    
    def __init__(self, embedding_dim: int, metric: str = "IP", index_type: str = "Flat"):
        """
        Inicializa el índice vectorial.
        
        Args:
            embedding_dim: Dimensión de los embeddings
            metric: Métrica de distancia ("IP" para producto interno, "L2" para euclidiana)
            index_type: Tipo de índice FAISS ("Flat", "HNSW", "IVF")
        """
        self.embedding_dim = embedding_dim
        self.metric = metric
        self.index_type = index_type
        
        # Crear índice FAISS
        self.index = self._create_index()
        
        # Metadatos de chunks indexados
        self.chunk_metadata: Dict[int, Dict[str, Any]] = {}
        self.id_to_idx: Dict[str, int] = {}
        self.idx_to_id: Dict[int, str] = {}
        self.next_idx = 0
        
        logger.info(f"VectorIndex inicializado: {index_type}-{metric}, dim={embedding_dim}")
    
    def _create_index(self) -> faiss.Index:
        """Crea el índice FAISS según configuración."""
        if self.index_type == "Flat":
            if self.metric == "IP":
                index = faiss.IndexFlatIP(self.embedding_dim)
            else:  # L2
                index = faiss.IndexFlatL2(self.embedding_dim)
                
        elif self.index_type == "HNSW":
            # HNSW para velocidad con alta precisión
            index = faiss.IndexHNSWFlat(self.embedding_dim, 32)  # M=32 conexiones
            index.hnsw.efConstruction = 200
            index.hnsw.efSearch = 64
            
        elif self.index_type == "IVF":
            # IVF para datasets muy grandes
            nlist = min(4096, max(64, int(np.sqrt(10000))))  # número de clusters
            quantizer = faiss.IndexFlatIP(self.embedding_dim) if self.metric == "IP" else faiss.IndexFlatL2(self.embedding_dim)
            index = faiss.IndexIVFFlat(quantizer, self.embedding_dim, nlist)
            
        else:
            raise ValueError(f"Tipo de índice no soportado: {self.index_type}")
        
        return index
    
    def add_to_index(self, embeddings: np.ndarray, chunk_embeddings: List[ChunkEmbedding]) -> List[int]:
        """
        Añade embeddings al índice.
        
        Args:
            embeddings: Matriz de embeddings (n_vectors, embedding_dim)
            chunk_embeddings: Lista de objetos ChunkEmbedding
            
        Returns:
            Lista de índices asignados
        """
        if len(embeddings) != len(chunk_embeddings):
            raise ValueError("Número de embeddings y chunk_embeddings debe coincidir")
        
        # Verificar dimensiones
        if embeddings.shape[1] != self.embedding_dim:
            raise ValueError(f"Dimensión de embeddings {embeddings.shape[1]} != {self.embedding_dim}")
        
        # Entrenar índice IVF si es necesario
        if self.index_type == "IVF" and not self.index.is_trained:
            logger.info("Entrenando índice IVF...")
            self.index.train(embeddings.astype(np.float32))
        
        # Añadir al índice
        start_idx = self.next_idx
        self.index.add(embeddings.astype(np.float32))
        
        # Actualizar metadatos
        indices = []
        for i, chunk_emb in enumerate(chunk_embeddings):
            idx = start_idx + i
            indices.append(idx)
            
            self.chunk_metadata[idx] = chunk_emb.metadata
            self.id_to_idx[chunk_emb.id_chunk] = idx
            self.idx_to_id[idx] = chunk_emb.id_chunk
            
        self.next_idx += len(embeddings)
        
        logger.info(f"Añadidos {len(embeddings)} embeddings al índice. Total: {self.index.ntotal}")
        return indices
    
    def search_index(self, query_vector: np.ndarray, top_k: int = 20) -> List[SearchResult]:
        """
        Busca vectores similares en el índice.
        
        Args:
            query_vector: Vector de búsqueda
            top_k: Número de resultados a retornar
            
        Returns:
            Lista de SearchResult ordenados por score
        """
        if query_vector.ndim == 1:
            query_vector = query_vector.reshape(1, -1)
        
        # Buscar en FAISS
        scores, indices = self.index.search(query_vector.astype(np.float32), top_k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:  # No encontrado
                continue
                
            chunk_id = self.idx_to_id.get(idx)
            if chunk_id is None:
                logger.warning(f"Chunk ID no encontrado para índice {idx}")
                continue
                
            metadata = self.chunk_metadata.get(idx, {})
            
            # Crear citation desde metadata
            citation = {
                "pdt_id": metadata.get("pdt_id", "unknown"),
                "seccion": metadata.get("seccion", "unknown"),
                "pagina": f"{metadata.get('pagina_inicio', '?')}-{metadata.get('pagina_fin', '?')}"
            }
            
            result = SearchResult(
                chunk_id=chunk_id,
                score=float(score),
                source="semantic",
                citation=citation
            )
            results.append(result)
        
        return results
    
    def remove_from_index(self, chunk_ids: List[str]) -> int:
        """
        Marca chunks como removidos (FAISS no soporta eliminación directa).
        
        Args:
            chunk_ids: IDs de chunks a remover
            
        Returns:
            Número de chunks removidos
        """
        removed_count = 0
        
        for chunk_id in chunk_ids:
            if chunk_id in self.id_to_idx:
                idx = self.id_to_idx[chunk_id]
                
                # Remover de metadatos (el vector queda pero sin metadata)
                self.chunk_metadata.pop(idx, None)
                self.id_to_idx.pop(chunk_id, None)
                self.idx_to_id.pop(idx, None)
                
                removed_count += 1
                
        logger.info(f"Removidos {removed_count} chunks del índice")
        return removed_count
    
    def save_index(self, path: str) -> None:
        """
        Guarda el índice FAISS y metadatos.
        
        Args:
            path: Ruta base para guardar archivos
        """
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        # Guardar índice FAISS
        faiss.write_index(self.index, f"{path}.faiss")
        
        # Guardar metadatos
        metadata = {
            "chunk_metadata": self.chunk_metadata,
            "id_to_idx": self.id_to_idx,
            "idx_to_id": self.idx_to_id,
            "next_idx": self.next_idx,
            "embedding_dim": self.embedding_dim,
            "metric": self.metric,
            "index_type": self.index_type
        }
        
        with open(f"{path}.metadata.pkl", "wb") as f:
            pickle.dump(metadata, f)
            
        logger.info(f"Índice guardado en {path}")
    
    def load_index(self, path: str) -> None:
        """
        Carga el índice FAISS y metadatos.
        
        Args:
            path: Ruta base de los archivos
        """
        # Cargar índice FAISS
        self.index = faiss.read_index(f"{path}.faiss")
        
        # Cargar metadatos
        with open(f"{path}.metadata.pkl", "rb") as f:
            metadata = pickle.load(f)
            
        self.chunk_metadata = metadata["chunk_metadata"]
        self.id_to_idx = metadata["id_to_idx"] 
        self.idx_to_id = metadata["idx_to_id"]
        self.next_idx = metadata["next_idx"]
        
        # Verificar compatibilidad
        if metadata["embedding_dim"] != self.embedding_dim:
            raise ValueError("Dimensión de embedding no coincide")
            
        logger.info(f"Índice cargado desde {path}. Total vectors: {self.index.ntotal}")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Retorna estadísticas del índice.
        
        Returns:
            Diccionario con estadísticas
        """
        return {
            "total_vectors": self.index.ntotal,
            "embedding_dimension": self.embedding_dim,
            "metric": self.metric,
            "index_type": self.index_type,
            "active_chunks": len(self.chunk_metadata),
            "memory_usage_mb": self.index.ntotal * self.embedding_dim * 4 / (1024*1024)  # aprox
        }