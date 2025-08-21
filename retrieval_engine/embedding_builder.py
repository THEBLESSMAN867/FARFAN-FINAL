"""
Constructor de embeddings usando sentence-transformers.
"""

import numpy as np
from typing import List, Tuple, Optional, Dict, Any
from sentence_transformers import SentenceTransformer
from langdetect import detect
import logging
from tqdm import tqdm

logger = logging.getLogger(__name__)


class EmbeddingBuilder:
    """Generador de embeddings semánticos para chunks de texto."""
    
    def __init__(self, model_name: str = "multi-qa-mpnet-base-dot-v1", device: str = "cpu"):
        """
        Inicializa el constructor de embeddings.
        
        Args:
            model_name: Nombre del modelo de sentence-transformers
            device: Dispositivo para ejecutar el modelo ("cpu" | "cuda")
        """
        self.model_name = model_name
        self.device = device
        self.model = SentenceTransformer(model_name, device=device)
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        
        logger.info(f"EmbeddingBuilder inicializado con modelo {model_name}, dim={self.embedding_dim}")
    
    def generate_embeddings(self, chunk_text: str, normalize: bool = True) -> np.ndarray:
        """
        Genera embedding para un chunk de texto.
        
        Args:
            chunk_text: Texto del chunk
            normalize: Si normalizar el embedding
            
        Returns:
            Embedding como array numpy
        """
        try:
            # Preprocesar texto para multilingüe
            processed_text = self._preprocess_text(chunk_text)
            
            # Generar embedding
            embedding = self.model.encode(processed_text, normalize_embeddings=normalize)
            
            return embedding.astype(np.float32)
            
        except Exception as e:
            logger.error(f"Error generando embedding: {e}")
            raise
    
    def batch_embeddings(self, chunks_list: List[str], batch_size: int = 32, 
                        show_progress: bool = True) -> Tuple[np.ndarray, List[str]]:
        """
        Genera embeddings en lote para mejor eficiencia.
        
        Args:
            chunks_list: Lista de textos de chunks
            batch_size: Tamaño del lote
            show_progress: Mostrar barra de progreso
            
        Returns:
            Tupla con matriz de embeddings y lista de chunk_ids
        """
        try:
            # Preprocesar todos los textos
            processed_texts = [self._preprocess_text(text) for text in chunks_list]
            
            # Generar IDs para chunks
            chunk_ids = [f"chunk_{i:06d}" for i in range(len(chunks_list))]
            
            # Generar embeddings en lotes
            embeddings = self.model.encode(
                processed_texts,
                batch_size=batch_size,
                show_progress_bar=show_progress,
                normalize_embeddings=True
            )
            
            logger.info(f"Generados {len(embeddings)} embeddings en lotes")
            return embeddings.astype(np.float32), chunk_ids
            
        except Exception as e:
            logger.error(f"Error en batch_embeddings: {e}")
            raise
    
    def encode_query(self, query: str) -> np.ndarray:
        """
        Codifica una query de búsqueda.
        
        Args:
            query: Texto de la query
            
        Returns:
            Embedding de la query
        """
        # Para queries, usar prefijo específico si el modelo lo soporta
        if "multi-qa" in self.model_name.lower():
            processed_query = f"Query: {self._preprocess_text(query)}"
        else:
            processed_query = self._preprocess_text(query)
            
        return self.model.encode(processed_query, normalize_embeddings=True).astype(np.float32)
    
    def _preprocess_text(self, text: str) -> str:
        """
        Preprocesa texto para embeddings multilingües.
        
        Args:
            text: Texto original
            
        Returns:
            Texto preprocesado
        """
        # Detectar idioma
        try:
            lang = detect(text)
        except Exception as e:
            from ingestion_engine.exception_telemetry import log_structured_exception
            log_structured_exception(
                type(e), e, e.__traceback__,
                context={
                    "text_length": len(text),
                    "text_preview": text[:100] if text else None,
                    "has_text": bool(text and text.strip())
                },
                component="embedding_builder",
                operation="detect_language"
            )
            lang = "es"  # Default a español
        
        # Limpiar texto
        cleaned_text = text.strip()
        
        # Truncar si es muy largo (limite típico 512 tokens)
        if len(cleaned_text.split()) > 400:
            cleaned_text = " ".join(cleaned_text.split()[:400])
            
        return cleaned_text
    
    def get_embedding_dimension(self) -> int:
        """Retorna la dimensión del embedding."""
        return self.embedding_dim
    
    def save_model_info(self) -> Dict[str, Any]:
        """
        Retorna información del modelo para metadatos.
        
        Returns:
            Diccionario con información del modelo
        """
        return {
            "model_name": self.model_name,
            "embedding_dimension": self.embedding_dim,
            "device": self.device,
            "max_seq_length": getattr(self.model, 'max_seq_length', 512)
        }