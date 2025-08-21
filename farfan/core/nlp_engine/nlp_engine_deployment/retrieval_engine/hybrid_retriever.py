"""
Retriever híbrido que combina búsqueda semántica y léxica con re-ranking.
"""

import numpy as np
from typing import List, Dict, Any, Optional, Tuple, Union
from sentence_transformers import CrossEncoder
import logging
from .models import SearchResult, QueryContext
from .embedding_builder import EmbeddingBuilder
from .vector_index import VectorIndex
from .lexical_index import LexicalIndex

logger = logging.getLogger(__name__)


class HybridRetriever:
    """Retriever que combina búsqueda semántica y léxica con re-ranking."""
    
    def __init__(self, 
                 embedding_builder: EmbeddingBuilder,
                 vector_index: VectorIndex,
                 lexical_index: LexicalIndex,
                 cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        """
        Inicializa el retriever híbrido.
        
        Args:
            embedding_builder: Constructor de embeddings
            vector_index: Índice vectorial FAISS
            lexical_index: Índice léxico Whoosh
            cross_encoder_model: Modelo cross-encoder para re-ranking
        """
        self.embedding_builder = embedding_builder
        self.vector_index = vector_index
        self.lexical_index = lexical_index
        
        # Cargar cross-encoder para re-ranking
        try:
            self.cross_encoder = CrossEncoder(cross_encoder_model)
            logger.info(f"Cross-encoder cargado: {cross_encoder_model}")
        except Exception as e:
            logger.warning(f"Error cargando cross-encoder: {e}. Re-ranking deshabilitado")
            self.cross_encoder = None
    
    def hybrid_search(self, 
                     query: Union[str, QueryContext], 
                     top_k: int = 20,
                     semantic_weight: float = 0.6,
                     lexical_weight: float = 0.4,
                     enable_reranking: bool = True,
                     min_score_threshold: float = 0.0) -> List[SearchResult]:
        """
        Búsqueda híbrida con fusión y re-ranking.
        
        Args:
            query: Query string o contexto de búsqueda
            top_k: Número de resultados finales
            semantic_weight: Peso para resultados semánticos  
            lexical_weight: Peso para resultados léxicos
            enable_reranking: Activar re-ranking con cross-encoder
            min_score_threshold: Score mínimo para incluir resultado
            
        Returns:
            Lista de SearchResult fusionados y re-rankeados
        """
        # Procesar query
        if isinstance(query, str):
            query_context = QueryContext(query_text=query)
        else:
            query_context = query
            
        logger.info(f"Búsqueda híbrida: '{query_context.query_text[:100]}...'")
        
        # Búsqueda semántica
        semantic_results = self._semantic_search(query_context, top_k * 2)
        
        # Búsqueda léxica
        lexical_results = self._lexical_search(query_context, top_k * 2)
        
        # Fusión de resultados
        fused_results = self._fusion_search_results(
            semantic_results, lexical_results, 
            semantic_weight, lexical_weight
        )
        
        # Re-ranking si está habilitado
        if enable_reranking and self.cross_encoder:
            fused_results = self._rerank_results(query_context.query_text, fused_results)
        
        # Filtrar por score mínimo y truncar
        filtered_results = [r for r in fused_results if r.score >= min_score_threshold]
        
        return filtered_results[:top_k]
    
    def _semantic_search(self, query_context: QueryContext, top_k: int) -> List[SearchResult]:
        """
        Búsqueda semántica usando embeddings.
        
        Args:
            query_context: Contexto de la query
            top_k: Número de resultados semánticos
            
        Returns:
            Lista de SearchResult semánticos
        """
        try:
            # Generar embedding de la query
            query_embedding = self.embedding_builder.encode_query(query_context.query_text)
            
            # Buscar en índice vectorial
            results = self.vector_index.search_index(query_embedding, top_k)
            
            logger.debug(f"Búsqueda semántica: {len(results)} resultados")
            return results
            
        except Exception as e:
            logger.error(f"Error en búsqueda semántica: {e}")
            return []
    
    def _lexical_search(self, query_context: QueryContext, top_k: int) -> List[SearchResult]:
        """
        Búsqueda léxica usando BM25.
        
        Args:
            query_context: Contexto de la query
            top_k: Número de resultados léxicos
            
        Returns:
            Lista de SearchResult léxicos
        """
        try:
            # Preparar filtros si hay contexto adicional
            filters = {}
            if query_context.dimension_evaluacion:
                filters["dimension_evaluacion"] = query_context.dimension_evaluacion
            
            # Buscar en índice léxico
            results = self.lexical_index.search_documents(
                query_context.query_text, top_k, filters
            )
            
            logger.debug(f"Búsqueda léxica: {len(results)} resultados")
            return results
            
        except Exception as e:
            logger.error(f"Error en búsqueda léxica: {e}")
            return []
    
    def _fusion_search_results(self, 
                              semantic_results: List[SearchResult],
                              lexical_results: List[SearchResult],
                              semantic_weight: float,
                              lexical_weight: float) -> List[SearchResult]:
        """
        Fusiona resultados semánticos y léxicos usando Reciprocal Rank Fusion.
        
        Args:
            semantic_results: Resultados semánticos
            lexical_results: Resultados léxicos
            semantic_weight: Peso semántico
            lexical_weight: Peso léxico
            
        Returns:
            Lista fusionada de SearchResult
        """
        # Reciprocal Rank Fusion con pesos
        k = 60  # Parámetro RRF estándar
        fused_scores = {}
        
        # Procesar resultados semánticos
        for rank, result in enumerate(semantic_results, 1):
            rrf_score = semantic_weight * (1.0 / (k + rank))
            
            if result.chunk_id in fused_scores:
                fused_scores[result.chunk_id]["score"] += rrf_score
                fused_scores[result.chunk_id]["sources"].append("semantic")
            else:
                fused_scores[result.chunk_id] = {
                    "score": rrf_score,
                    "result": result,
                    "sources": ["semantic"]
                }
        
        # Procesar resultados léxicos
        for rank, result in enumerate(lexical_results, 1):
            rrf_score = lexical_weight * (1.0 / (k + rank))
            
            if result.chunk_id in fused_scores:
                fused_scores[result.chunk_id]["score"] += rrf_score
                fused_scores[result.chunk_id]["sources"].append("lexical")
            else:
                fused_scores[result.chunk_id] = {
                    "score": rrf_score,
                    "result": result,
                    "sources": ["lexical"]
                }
        
        # Crear resultados fusionados
        fused_results = []
        for chunk_id, data in fused_scores.items():
            result = data["result"]
            
            # Determinar source combinado
            sources = set(data["sources"])
            if len(sources) > 1:
                source = "hybrid"
            else:
                source = list(sources)[0]
            
            # Crear nuevo SearchResult con score fusionado
            fused_result = SearchResult(
                chunk_id=chunk_id,
                score=data["score"],
                source=source,
                citation=result.citation,
                text_snippet=result.text_snippet
            )
            fused_results.append(fused_result)
        
        # Ordenar por score fusionado
        fused_results.sort(key=lambda x: x.score, reverse=True)
        
        logger.debug(f"Fusión RRF: {len(fused_results)} resultados únicos")
        return fused_results
    
    def _rerank_results(self, query: str, results: List[SearchResult]) -> List[SearchResult]:
        """
        Re-rankea resultados usando cross-encoder.
        
        Args:
            query: Query original
            results: Lista de SearchResult a re-rankear
            
        Returns:
            Lista re-rankeada de SearchResult
        """
        if not self.cross_encoder or not results:
            return results
        
        try:
            # Preparar pares query-documento para cross-encoder
            query_doc_pairs = []
            for result in results:
                # Usar snippet si está disponible, sino usar información básica
                doc_text = result.text_snippet or f"{result.citation.get('seccion', '')} - {result.chunk_id}"
                query_doc_pairs.append([query, doc_text])
            
            # Obtener scores del cross-encoder
            cross_scores = self.cross_encoder.predict(query_doc_pairs)
            
            # Combinar scores: weighted average entre RRF y cross-encoder
            alpha = 0.7  # Peso para cross-encoder
            
            for i, result in enumerate(results):
                # Normalizar scores para combinación
                normalized_rrf = result.score / max([r.score for r in results])
                normalized_cross = float(cross_scores[i])
                
                # Score combinado
                combined_score = alpha * normalized_cross + (1 - alpha) * normalized_rrf
                result.score = combined_score
            
            # Re-ordenar por nuevo score
            results.sort(key=lambda x: x.score, reverse=True)
            
            logger.debug(f"Re-ranking completado: {len(results)} resultados")
            return results
            
        except Exception as e:
            logger.error(f"Error en re-ranking: {e}")
            return results
    
    def get_similar_chunks(self, chunk_id: str, top_k: int = 10) -> List[SearchResult]:
        """
        Encuentra chunks similares a uno dado.
        
        Args:
            chunk_id: ID del chunk de referencia
            top_k: Número de chunks similares
            
        Returns:
            Lista de chunks similares
        """
        try:
            # Obtener embedding del chunk de referencia
            if chunk_id in self.vector_index.id_to_idx:
                idx = self.vector_index.id_to_idx[chunk_id]
                
                # Obtener vector del índice
                vector = self.vector_index.index.reconstruct(int(idx))
                
                # Buscar similares
                results = self.vector_index.search_index(vector, top_k + 1)  # +1 para excluir el mismo
                
                # Filtrar el chunk original
                filtered_results = [r for r in results if r.chunk_id != chunk_id]
                
                return filtered_results[:top_k]
            else:
                logger.warning(f"Chunk {chunk_id} no encontrado en índice vectorial")
                return []
                
        except Exception as e:
            logger.error(f"Error buscando chunks similares: {e}")
            return []
    
    def get_retriever_stats(self) -> Dict[str, Any]:
        """
        Retorna estadísticas del retriever híbrido.
        
        Returns:
            Diccionario con estadísticas combinadas
        """
        try:
            vector_stats = self.vector_index.get_stats()
            lexical_stats = self.lexical_index.get_stats()
            
            return {
                "vector_index": vector_stats,
                "lexical_index": lexical_stats,
                "cross_encoder_loaded": self.cross_encoder is not None,
                "hybrid_retriever_version": "1.0.0"
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas: {e}")
            return {}