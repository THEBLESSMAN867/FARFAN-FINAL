"""
Sincronización de índices con sistema de ingesta.
"""

import os
import hashlib
import json
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import logging
from .models import ChunkEmbedding, IndexMetadata
from .embedding_builder import EmbeddingBuilder
from .vector_index import VectorIndex
from .lexical_index import LexicalIndex

logger = logging.getLogger(__name__)


class IndexSynchronizer:
    """Sincronizador de índices con detección de cambios incremental."""
    
    def __init__(self, 
                 embedding_builder: EmbeddingBuilder,
                 vector_index: VectorIndex,
                 lexical_index: LexicalIndex,
                 metadata_file: str = "index_metadata.json"):
        """
        Inicializa el sincronizador.
        
        Args:
            embedding_builder: Constructor de embeddings
            vector_index: Índice vectorial
            lexical_index: Índice léxico
            metadata_file: Archivo para metadatos de sincronización
        """
        self.embedding_builder = embedding_builder
        self.vector_index = vector_index
        self.lexical_index = lexical_index
        self.metadata_file = metadata_file
        
        # Cargar metadatos existentes
        self.sync_metadata = self._load_sync_metadata()
        
        logger.info("IndexSynchronizer inicializado")
    
    def sync_with_ingestion(self, package_data: Dict[str, Any], 
                           incremental: bool = True) -> Dict[str, Any]:
        """
        Sincroniza índices con datos de paquete normalizado.
        
        Args:
            package_data: Datos del paquete normalizado
            incremental: Si usar sincronización incremental
            
        Returns:
            Diccionario con resultados de sincronización
        """
        package_uri = package_data.get("package_uri", "")
        package_id = package_data.get("pdt_id", "")
        
        logger.info(f"Iniciando sincronización para paquete {package_id}")
        
        try:
            # Extraer chunks del paquete
            chunks = self._extract_chunks_from_package(package_data)
            
            if incremental:
                # Detectar cambios
                changes = self._detect_changes(package_uri, chunks)
                result = self._apply_incremental_changes(package_id, changes)
            else:
                # Reindexación completa del paquete
                result = self._full_reindex_package(package_id, chunks)
            
            # Actualizar metadatos
            self._update_sync_metadata(package_uri, package_data)
            
            logger.info(f"Sincronización completada para {package_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error en sincronización: {e}")
            return {"status": "error", "message": str(e)}
    
    def _extract_chunks_from_package(self, package_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extrae chunks de los datos del paquete normalizado.
        
        Args:
            package_data: Datos del paquete
            
        Returns:
            Lista de chunks extraídos
        """
        chunks = []
        pdt_id = package_data.get("pdt_id", "")
        
        # Procesar secciones del documento
        for section_name, section_data in package_data.get("sections", {}).items():
            
            # Procesar párrafos
            for para_idx, paragraph in enumerate(section_data.get("paragraphs", [])):
                chunk_id = f"{pdt_id}_{section_name}_para_{para_idx}"
                
                chunk = {
                    "chunk_id": chunk_id,
                    "content": paragraph["text"],
                    "title": paragraph.get("title", ""),
                    "pdt_id": pdt_id,
                    "seccion": section_name,
                    "pagina_inicio": paragraph.get("page_start", 0),
                    "pagina_fin": paragraph.get("page_end", 0),
                    "posicion_documento": para_idx,
                    "hash_texto": self._compute_text_hash(paragraph["text"]),
                    "type": "paragraph"
                }
                chunks.append(chunk)
            
            # Procesar tablas
            for table_idx, table in enumerate(section_data.get("tables", [])):
                chunk_id = f"{pdt_id}_{section_name}_table_{table_idx}"
                
                # Convertir tabla a texto estructurado
                table_text = self._table_to_text(table)
                
                chunk = {
                    "chunk_id": chunk_id,
                    "content": table_text,
                    "title": table.get("caption", ""),
                    "pdt_id": pdt_id,
                    "seccion": section_name,
                    "pagina_inicio": table.get("page_start", 0),
                    "pagina_fin": table.get("page_end", 0),
                    "posicion_documento": table_idx,
                    "hash_texto": self._compute_text_hash(table_text),
                    "type": "table"
                }
                chunks.append(chunk)
        
        # Chunking adicional para textos largos
        chunks = self._apply_chunking_strategy(chunks)
        
        logger.debug(f"Extraídos {len(chunks)} chunks del paquete")
        return chunks
    
    def _apply_chunking_strategy(self, chunks: List[Dict[str, Any]], 
                               chunk_size: int = 500, overlap: int = 100) -> List[Dict[str, Any]]:
        """
        Aplica estrategia de chunking para textos largos.
        
        Args:
            chunks: Lista de chunks originales
            chunk_size: Tamaño máximo en tokens
            overlap: Solapamiento entre chunks
            
        Returns:
            Lista de chunks procesados
        """
        processed_chunks = []
        
        for chunk in chunks:
            content = chunk["content"]
            words = content.split()
            
            if len(words) <= chunk_size:
                # Chunk pequeño, mantener como está
                processed_chunks.append(chunk)
            else:
                # Dividir chunk grande
                for i in range(0, len(words), chunk_size - overlap):
                    sub_words = words[i:i + chunk_size]
                    sub_content = " ".join(sub_words)
                    
                    # Crear sub-chunk
                    sub_chunk = chunk.copy()
                    sub_chunk["chunk_id"] = f"{chunk['chunk_id']}_sub_{i//chunk_size}"
                    sub_chunk["content"] = sub_content
                    sub_chunk["hash_texto"] = self._compute_text_hash(sub_content)
                    sub_chunk["posicion_documento"] = chunk["posicion_documento"] + i//chunk_size
                    
                    processed_chunks.append(sub_chunk)
        
        return processed_chunks
    
    def _detect_changes(self, package_uri: str, new_chunks: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """
        Detecta cambios comparando con versión anterior.
        
        Args:
            package_uri: URI del paquete
            new_chunks: Nuevos chunks extraídos
            
        Returns:
            Diccionario con chunks añadidos, modificados y eliminados
        """
        changes = {"added": [], "modified": [], "removed": []}
        
        # Obtener hashes anteriores
        previous_hashes = self.sync_metadata.get("packages", {}).get(package_uri, {}).get("chunk_hashes", {})
        
        # Nuevos hashes
        new_hashes = {chunk["chunk_id"]: chunk["hash_texto"] for chunk in new_chunks}
        
        # Detectar añadidos y modificados
        for chunk_id, new_hash in new_hashes.items():
            if chunk_id not in previous_hashes:
                changes["added"].append(chunk_id)
            elif previous_hashes[chunk_id] != new_hash:
                changes["modified"].append(chunk_id)
        
        # Detectar eliminados
        for chunk_id in previous_hashes:
            if chunk_id not in new_hashes:
                changes["removed"].append(chunk_id)
        
        logger.info(f"Cambios detectados - Añadidos: {len(changes['added'])}, "
                   f"Modificados: {len(changes['modified'])}, Eliminados: {len(changes['removed'])}")
        
        return changes
    
    def _apply_incremental_changes(self, package_id: str, 
                                  changes: Dict[str, List[str]]) -> Dict[str, Any]:
        """
        Aplica cambios incrementales a los índices.
        
        Args:
            package_id: ID del paquete
            changes: Diccionario con cambios detectados
            
        Returns:
            Resultados de la aplicación de cambios
        """
        results = {"added": 0, "modified": 0, "removed": 0}
        
        # Eliminar chunks removidos
        if changes["removed"]:
            removed_vector = self.vector_index.remove_from_index(changes["removed"])
            removed_lexical = self.lexical_index.remove_documents(changes["removed"])
            results["removed"] = min(removed_vector, removed_lexical)
        
        # Procesar añadidos y modificados
        chunks_to_process = changes["added"] + changes["modified"]
        
        if chunks_to_process:
            # Obtener datos de chunks
            chunk_data = self._get_chunk_data(package_id, chunks_to_process)
            
            # Generar embeddings
            embeddings, chunk_ids = self.embedding_builder.batch_embeddings(
                [chunk["content"] for chunk in chunk_data]
            )
            
            # Crear objetos ChunkEmbedding
            chunk_embeddings = []
            for i, chunk in enumerate(chunk_data):
                chunk_emb = ChunkEmbedding(
                    id_chunk=chunk["chunk_id"],
                    vector_embedding=embeddings[i],
                    metadata=chunk
                )
                chunk_embeddings.append(chunk_emb)
            
            # Actualizar índice vectorial
            self.vector_index.add_to_index(embeddings, chunk_embeddings)
            
            # Actualizar índice léxico
            self.lexical_index.index_documents(chunk_data)
            
            results["added"] = len(changes["added"])
            results["modified"] = len(changes["modified"])
        
        return results
    
    def _full_reindex_package(self, package_id: str, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Reindexación completa de un paquete.
        
        Args:
            package_id: ID del paquete
            chunks: Lista completa de chunks
            
        Returns:
            Resultados de la reindexación
        """
        logger.info(f"Reindexación completa del paquete {package_id}")
        
        # Eliminar chunks existentes del paquete
        existing_chunk_ids = [cid for cid in self.vector_index.id_to_idx.keys() 
                             if cid.startswith(package_id)]
        
        if existing_chunk_ids:
            self.vector_index.remove_from_index(existing_chunk_ids)
            self.lexical_index.remove_documents(existing_chunk_ids)
        
        # Indexar todos los chunks
        if chunks:
            # Generar embeddings
            embeddings, _ = self.embedding_builder.batch_embeddings(
                [chunk["content"] for chunk in chunks]
            )
            
            # Crear objetos ChunkEmbedding
            chunk_embeddings = []
            for i, chunk in enumerate(chunks):
                chunk_emb = ChunkEmbedding(
                    id_chunk=chunk["chunk_id"],
                    vector_embedding=embeddings[i],
                    metadata=chunk
                )
                chunk_embeddings.append(chunk_emb)
            
            # Añadir a índices
            self.vector_index.add_to_index(embeddings, chunk_embeddings)
            self.lexical_index.index_documents(chunks)
        
        return {
            "reindexed": len(chunks),
            "removed": len(existing_chunk_ids)
        }
    
    def _table_to_text(self, table: Dict[str, Any]) -> str:
        """
        Convierte tabla a representación textual estructurada.
        
        Args:
            table: Datos de la tabla
            
        Returns:
            Texto estructurado de la tabla
        """
        text_parts = []
        
        # Título/caption
        if table.get("caption"):
            text_parts.append(f"Tabla: {table['caption']}")
        
        # Headers
        if table.get("headers"):
            headers_text = " | ".join(table["headers"])
            text_parts.append(f"Columnas: {headers_text}")
        
        # Filas
        for row_idx, row in enumerate(table.get("rows", [])):
            if isinstance(row, list):
                row_text = " | ".join(str(cell) for cell in row)
                text_parts.append(f"Fila {row_idx + 1}: {row_text}")
        
        return "\n".join(text_parts)
    
    def _compute_text_hash(self, text: str) -> str:
        """Computa hash SHA-256 del texto para detectar cambios."""
        return hashlib.sha256(text.encode('utf-8')).hexdigest()
    
    def _get_chunk_data(self, package_id: str, chunk_ids: List[str]) -> List[Dict[str, Any]]:
        """
        Obtiene datos de chunks específicos (stub - implementar según fuente de datos).
        
        Args:
            package_id: ID del paquete
            chunk_ids: Lista de IDs de chunks
            
        Returns:
            Lista de datos de chunks
        """
        # TODO: Implementar según fuente de datos real
        # Por ahora retorna estructura vacía
        return [{"chunk_id": cid, "content": "", "pdt_id": package_id} for cid in chunk_ids]
    
    def _load_sync_metadata(self) -> Dict[str, Any]:
        """Carga metadatos de sincronización desde archivo."""
        if os.path.exists(self.metadata_file):
            try:
                with open(self.metadata_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Error cargando metadatos: {e}")
        
        return {"packages": {}, "last_sync": None}
    
    def _save_sync_metadata(self) -> None:
        """Guarda metadatos de sincronización a archivo."""
        try:
            with open(self.metadata_file, 'w') as f:
                json.dump(self.sync_metadata, f, indent=2)
        except Exception as e:
            logger.error(f"Error guardando metadatos: {e}")
    
    def _update_sync_metadata(self, package_uri: str, package_data: Dict[str, Any]) -> None:
        """Actualiza metadatos de sincronización para un paquete."""
        if "packages" not in self.sync_metadata:
            self.sync_metadata["packages"] = {}
        
        # Generar hashes actuales
        chunks = self._extract_chunks_from_package(package_data)
        chunk_hashes = {chunk["chunk_id"]: chunk["hash_texto"] for chunk in chunks}
        
        self.sync_metadata["packages"][package_uri] = {
            "pdt_id": package_data.get("pdt_id", ""),
            "last_updated": datetime.now().isoformat(),
            "chunk_count": len(chunks),
            "chunk_hashes": chunk_hashes
        }
        
        self.sync_metadata["last_sync"] = datetime.now().isoformat()
        self._save_sync_metadata()
    
    def get_sync_status(self) -> Dict[str, Any]:
        """
        Retorna estado de sincronización.
        
        Returns:
            Diccionario con estado actual
        """
        total_packages = len(self.sync_metadata.get("packages", {}))
        total_chunks = sum(pkg.get("chunk_count", 0) 
                          for pkg in self.sync_metadata.get("packages", {}).values())
        
        return {
            "total_packages": total_packages,
            "total_chunks": total_chunks,
            "last_sync": self.sync_metadata.get("last_sync"),
            "metadata_file": self.metadata_file
        }