"""
Modelos de datos para el sistema de retrieval.
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional, List
import numpy as np


@dataclass
class ChunkEmbedding:
    """Representa un chunk con su embedding y metadatos."""
    id_chunk: str
    vector_embedding: np.ndarray
    metadata: Dict[str, Any]
    
    def __post_init__(self):
        """Validaciones tras inicialización."""
        if not isinstance(self.vector_embedding, np.ndarray):
            self.vector_embedding = np.array(self.vector_embedding)
        
        required_fields = ["pdt_id", "seccion", "pagina_inicio", "pagina_fin", "posicion_documento", "hash_texto"]
        for field in required_fields:
            if field not in self.metadata:
                raise ValueError(f"Campo requerido '{field}' no encontrado en metadata")


@dataclass 
class SearchResult:
    """Resultado de búsqueda con información de trazabilidad."""
    chunk_id: str
    score: float
    source: str  # "semantic" | "lexical" | "hybrid"
    citation: Dict[str, Any]
    text_snippet: Optional[str] = None
    
    def __post_init__(self):
        """Validaciones tras inicialización."""
        valid_sources = ["semantic", "lexical", "hybrid"]
        if self.source not in valid_sources:
            raise ValueError(f"Source debe ser uno de: {valid_sources}")
        
        required_citation_fields = ["pdt_id", "seccion", "pagina"]
        for field in required_citation_fields:
            if field not in self.citation:
                raise ValueError(f"Campo requerido '{field}' no encontrado en citation")


@dataclass
class QueryContext:
    """Contexto adicional para queries complejas."""
    query_text: str
    language: str = "es"
    dimension_evaluacion: Optional[str] = None  # DE1-DE4
    decalogo_item: Optional[str] = None
    filters: Optional[Dict[str, Any]] = None
    
    
@dataclass
class IndexMetadata:
    """Metadatos del índice para sincronización."""
    index_name: str
    last_updated: str
    total_chunks: int
    model_version: str
    embedding_dimensions: int
    quality_metrics: Optional[Dict[str, float]] = None