"""
Database storage system implementing both document and vector database functionality.

This module provides a unified interface for persisting and retrieving text chunks,
metadata, embeddings, and scoring results using MongoDB for structured data and
ChromaDB for semantic search capabilities.
"""

import hashlib
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Union, Tuple

import chromadb
import numpy as np
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings, Metadatas
from pydantic import BaseModel, Field
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.collection import Collection
from pymongo.database import Database
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class DocumentChunk(BaseModel):
    """Data model for document chunks with metadata."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    document_id: str
    chunk_index: int
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    embedding: Optional[List[float]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ScoringResult(BaseModel):
    """Data model for scoring results."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    document_id: str
    chunk_id: str
    score_type: str
    score_value: float
    dimensions: Dict[str, float] = Field(default_factory=dict)
    evidence_classification: str
    normative_references: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DefaultEmbeddingFunction(EmbeddingFunction):
    """Default embedding function using SentenceTransformers."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model = SentenceTransformer(model_name)
    
    def __call__(self, input: Documents) -> Embeddings:
        embeddings = self.model.encode(input, convert_to_numpy=True)
        return embeddings.tolist()


class DocumentStore:
    """
    Unified storage system for document and vector data.
    
    Combines MongoDB for structured data storage with ChromaDB for semantic search,
    ensuring data consistency and high-performance access patterns.
    """
    
    def __init__(
        self,
        mongo_uri: str = "mongodb://localhost:27017",
        mongo_db_name: str = "document_store",
        chroma_persist_directory: str = "./chroma_db",
        embedding_function: Optional[EmbeddingFunction] = None
    ):
        """
        Initialize the DocumentStore.
        
        Args:
            mongo_uri: MongoDB connection URI
            mongo_db_name: MongoDB database name
            chroma_persist_directory: ChromaDB persistence directory
            embedding_function: Custom embedding function for ChromaDB
        """
        # Initialize MongoDB
        self.mongo_client = MongoClient(mongo_uri)
        self.mongo_db: Database = self.mongo_client[mongo_db_name]
        
        # Collections
        self.chunks_collection: Collection = self.mongo_db.chunks
        self.scores_collection: Collection = self.mongo_db.scores
        self.metadata_collection: Collection = self.mongo_db.metadata
        
        # Initialize ChromaDB
        self.chroma_client = chromadb.PersistentClient(path=chroma_persist_directory)
        self.embedding_function = embedding_function or DefaultEmbeddingFunction()
        
        # Create or get ChromaDB collection
        self.chroma_collection = self.chroma_client.get_or_create_collection(
            name="document_chunks",
            embedding_function=self.embedding_function
        )
        
        # Setup indexes
        self._setup_indexes()
        
        logger.info("DocumentStore initialized successfully")
    
    def _setup_indexes(self):
        """Create database indexes for optimal query performance."""
        # MongoDB indexes
        self.chunks_collection.create_index([("document_id", ASCENDING)])
        self.chunks_collection.create_index([("chunk_index", ASCENDING)])
        self.chunks_collection.create_index([("created_at", DESCENDING)])
        
        self.scores_collection.create_index([("document_id", ASCENDING)])
        self.scores_collection.create_index([("chunk_id", ASCENDING)])
        self.scores_collection.create_index([("score_type", ASCENDING)])
        self.scores_collection.create_index([("evidence_classification", ASCENDING)])
        self.scores_collection.create_index([("score_value", DESCENDING)])
        
        logger.info("Database indexes created")
    
    def store_document_chunk(
        self,
        document_id: str,
        chunk_index: int,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        embedding: Optional[List[float]] = None
    ) -> str:
        """
        Store a document chunk in both MongoDB and ChromaDB.
        
        Args:
            document_id: Unique identifier for the source document
            chunk_index: Index of the chunk within the document
            content: Text content of the chunk
            metadata: Additional metadata for the chunk
            embedding: Pre-computed embedding vector (optional)
        
        Returns:
            Unique chunk ID
        """
        chunk_id = str(uuid.uuid4())
        chunk_metadata = metadata or {}
        
        # Create document chunk model
        chunk = DocumentChunk(
            id=chunk_id,
            document_id=document_id,
            chunk_index=chunk_index,
            content=content,
            metadata=chunk_metadata,
            embedding=embedding
        )
        
        # Store in MongoDB
        try:
            self.chunks_collection.insert_one(chunk.model_dump())
            logger.debug(f"Stored chunk {chunk_id} in MongoDB")
        except Exception as e:
            logger.error(f"Failed to store chunk in MongoDB: {e}")
            raise
        
        # Store in ChromaDB
        try:
            chroma_metadata = {
                "document_id": document_id,
                "chunk_index": chunk_index,
                "created_at": chunk.created_at.isoformat(),
                **chunk_metadata
            }
            
            # Convert metadata values to strings for ChromaDB compatibility
            chroma_metadata = {
                k: str(v) if not isinstance(v, (str, int, float, bool)) else v
                for k, v in chroma_metadata.items()
            }
            
            self.chroma_collection.add(
                documents=[content],
                metadatas=[chroma_metadata],
                ids=[chunk_id],
                embeddings=[embedding] if embedding else None
            )
            logger.debug(f"Stored chunk {chunk_id} in ChromaDB")
        except Exception as e:
            # Rollback MongoDB insertion
            self.chunks_collection.delete_one({"id": chunk_id})
            logger.error(f"Failed to store chunk in ChromaDB, rolled back: {e}")
            raise
        
        return chunk_id
    
    def store_scoring_result(
        self,
        document_id: str,
        chunk_id: str,
        score_type: str,
        score_value: float,
        dimensions: Optional[Dict[str, float]] = None,
        evidence_classification: str = "",
        normative_references: Optional[List[str]] = None
    ) -> str:
        """
        Store scoring results for a document chunk.
        
        Args:
            document_id: Document identifier
            chunk_id: Chunk identifier
            score_type: Type of score (e.g., 'relevance', 'quality')
            score_value: Numeric score value
            dimensions: Additional scoring dimensions
            evidence_classification: Classification of evidence type
            normative_references: List of normative reference identifiers
        
        Returns:
            Unique scoring result ID
        """
        scoring_result = ScoringResult(
            document_id=document_id,
            chunk_id=chunk_id,
            score_type=score_type,
            score_value=score_value,
            dimensions=dimensions or {},
            evidence_classification=evidence_classification,
            normative_references=normative_references or []
        )
        
        try:
            self.scores_collection.insert_one(scoring_result.model_dump())
            logger.debug(f"Stored scoring result {scoring_result.id}")
        except Exception as e:
            logger.error(f"Failed to store scoring result: {e}")
            raise
        
        return scoring_result.id
    
    def get_document_chunks(
        self,
        document_id: str,
        include_embeddings: bool = False
    ) -> List[DocumentChunk]:
        """
        Retrieve all chunks for a specific document.
        
        Args:
            document_id: Document identifier
            include_embeddings: Whether to include embedding vectors
        
        Returns:
            List of document chunks
        """
        query = {"document_id": document_id}
        projection = {"_id": 0}
        
        if not include_embeddings:
            projection["embedding"] = 0
        
        cursor = self.chunks_collection.find(query, projection).sort("chunk_index", ASCENDING)
        return [DocumentChunk(**doc) for doc in cursor]
    
    def get_chunk_by_id(
        self,
        chunk_id: str,
        include_embeddings: bool = False
    ) -> Optional[DocumentChunk]:
        """
        Retrieve a specific chunk by its ID.
        
        Args:
            chunk_id: Chunk identifier
            include_embeddings: Whether to include embedding vectors
        
        Returns:
            Document chunk or None if not found
        """
        query = {"id": chunk_id}
        projection = {"_id": 0}
        
        if not include_embeddings:
            projection["embedding"] = 0
        
        doc = self.chunks_collection.find_one(query, projection)
        return DocumentChunk(**doc) if doc else None
    
    def semantic_search(
        self,
        query: str,
        n_results: int = 10,
        where: Optional[Dict[str, Any]] = None,
        include_distances: bool = True
    ) -> Tuple[List[str], List[str], List[Dict[str, Any]], Optional[List[float]]]:
        """
        Perform semantic search using ChromaDB.
        
        Args:
            query: Search query text
            n_results: Maximum number of results to return
            where: Metadata filter conditions
            include_distances: Whether to include similarity distances
        
        Returns:
            Tuple of (chunk_ids, documents, metadatas, distances)
        """
        try:
            results = self.chroma_collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where,
                include=["documents", "metadatas", "distances"] if include_distances 
                        else ["documents", "metadatas"]
            )
            
            chunk_ids = results["ids"][0] if results["ids"] else []
            documents = results["documents"][0] if results["documents"] else []
            metadatas = results["metadatas"][0] if results["metadatas"] else []
            distances = results["distances"][0] if include_distances and results["distances"] else None
            
            return chunk_ids, documents, metadatas, distances
            
        except Exception as e:
            logger.error(f"Semantic search failed: {e}")
            raise
    
    def vector_search_by_embedding(
        self,
        embedding: List[float],
        n_results: int = 10,
        where: Optional[Dict[str, Any]] = None,
        include_distances: bool = True
    ) -> Tuple[List[str], List[str], List[Dict[str, Any]], Optional[List[float]]]:
        """
        Perform vector search using a pre-computed embedding.
        
        Args:
            embedding: Query embedding vector
            n_results: Maximum number of results to return
            where: Metadata filter conditions
            include_distances: Whether to include similarity distances
        
        Returns:
            Tuple of (chunk_ids, documents, metadatas, distances)
        """
        try:
            results = self.chroma_collection.query(
                query_embeddings=[embedding],
                n_results=n_results,
                where=where,
                include=["documents", "metadatas", "distances"] if include_distances 
                        else ["documents", "metadatas"]
            )
            
            chunk_ids = results["ids"][0] if results["ids"] else []
            documents = results["documents"][0] if results["documents"] else []
            metadatas = results["metadatas"][0] if results["metadatas"] else []
            distances = results["distances"][0] if include_distances and results["distances"] else None
            
            return chunk_ids, documents, metadatas, distances
            
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            raise
    
    def get_scoring_results(
        self,
        document_id: Optional[str] = None,
        chunk_id: Optional[str] = None,
        score_type: Optional[str] = None,
        evidence_classification: Optional[str] = None,
        min_score: Optional[float] = None,
        max_score: Optional[float] = None
    ) -> List[ScoringResult]:
        """
        Query scoring results with various filters.
        
        Args:
            document_id: Filter by document ID
            chunk_id: Filter by chunk ID
            score_type: Filter by score type
            evidence_classification: Filter by evidence classification
            min_score: Minimum score threshold
            max_score: Maximum score threshold
        
        Returns:
            List of scoring results
        """
        query = {}
        
        if document_id:
            query["document_id"] = document_id
        if chunk_id:
            query["chunk_id"] = chunk_id
        if score_type:
            query["score_type"] = score_type
        if evidence_classification:
            query["evidence_classification"] = evidence_classification
        
        if min_score is not None or max_score is not None:
            score_query = {}
            if min_score is not None:
                score_query["$gte"] = min_score
            if max_score is not None:
                score_query["$lte"] = max_score
            query["score_value"] = score_query
        
        cursor = self.scores_collection.find(query, {"_id": 0}).sort("score_value", DESCENDING)
        return [ScoringResult(**doc) for doc in cursor]
    
    def complex_query(
        self,
        semantic_query: Optional[str] = None,
        document_ids: Optional[List[str]] = None,
        evidence_classifications: Optional[List[str]] = None,
        normative_references: Optional[List[str]] = None,
        min_score: Optional[float] = None,
        score_types: Optional[List[str]] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Perform complex queries across both document and scoring data.
        
        Args:
            semantic_query: Text for semantic similarity search
            document_ids: Filter by document IDs
            evidence_classifications: Filter by evidence classifications
            normative_references: Filter by normative references
            min_score: Minimum score threshold
            score_types: Filter by score types
            limit: Maximum number of results
        
        Returns:
            List of combined results with chunk and scoring data
        """
        # Start with semantic search if query provided
        candidate_chunk_ids = set()
        
        if semantic_query:
            chunk_ids, _, _, _ = self.semantic_search(
                query=semantic_query,
                n_results=limit * 2  # Get more candidates for filtering
            )
            candidate_chunk_ids.update(chunk_ids)
        
        # Build scoring query
        score_query = {}
        if document_ids:
            score_query["document_id"] = {"$in": document_ids}
        if evidence_classifications:
            score_query["evidence_classification"] = {"$in": evidence_classifications}
        if normative_references:
            score_query["normative_references"] = {"$in": normative_references}
        if min_score is not None:
            score_query["score_value"] = {"$gte": min_score}
        if score_types:
            score_query["score_type"] = {"$in": score_types}
        
        # If we have semantic candidates, filter by them
        if candidate_chunk_ids:
            score_query["chunk_id"] = {"$in": list(candidate_chunk_ids)}
        
        # Get scoring results
        score_cursor = self.scores_collection.find(score_query, {"_id": 0}).limit(limit)
        scoring_results = [ScoringResult(**doc) for doc in score_cursor]
        
        # Get corresponding chunks
        chunk_ids = [score.chunk_id for score in scoring_results]
        chunk_query = {"id": {"$in": chunk_ids}}
        chunk_cursor = self.chunks_collection.find(chunk_query, {"_id": 0, "embedding": 0})
        chunks_dict = {doc["id"]: DocumentChunk(**doc) for doc in chunk_cursor}
        
        # Combine results
        combined_results = []
        for score in scoring_results:
            chunk = chunks_dict.get(score.chunk_id)
            if chunk:
                combined_results.append({
                    "chunk": chunk.model_dump(),
                    "scoring": score.model_dump()
                })
        
        return combined_results
    
    def update_chunk_metadata(self, chunk_id: str, metadata: Dict[str, Any]) -> bool:
        """
        Update metadata for a specific chunk in both databases.
        
        Args:
            chunk_id: Chunk identifier
            metadata: New metadata to merge
        
        Returns:
            Success status
        """
        try:
            # Update MongoDB
            mongo_result = self.chunks_collection.update_one(
                {"id": chunk_id},
                {
                    "$set": {
                        "metadata": metadata,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            if mongo_result.matched_count == 0:
                logger.warning(f"Chunk {chunk_id} not found in MongoDB")
                return False
            
            # Update ChromaDB metadata
            chroma_metadata = {
                k: str(v) if not isinstance(v, (str, int, float, bool)) else v
                for k, v in metadata.items()
            }
            
            self.chroma_collection.update(
                ids=[chunk_id],
                metadatas=[chroma_metadata]
            )
            
            logger.debug(f"Updated metadata for chunk {chunk_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update chunk metadata: {e}")
            return False
    
    def delete_document(self, document_id: str) -> Dict[str, int]:
        """
        Delete all data associated with a document from both databases.
        
        Args:
            document_id: Document identifier
        
        Returns:
            Dictionary with deletion counts
        """
        # Get chunk IDs for this document
        chunks = self.get_document_chunks(document_id, include_embeddings=False)
        chunk_ids = [chunk.id for chunk in chunks]
        
        # Delete from MongoDB
        chunks_deleted = self.chunks_collection.delete_many({"document_id": document_id}).deleted_count
        scores_deleted = self.scores_collection.delete_many({"document_id": document_id}).deleted_count
        
        # Delete from ChromaDB
        if chunk_ids:
            self.chroma_collection.delete(ids=chunk_ids)
        
        logger.info(f"Deleted document {document_id}: {chunks_deleted} chunks, {scores_deleted} scores")
        
        return {
            "chunks_deleted": chunks_deleted,
            "scores_deleted": scores_deleted
        }
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the stored data."""
        return {
            "total_chunks": self.chunks_collection.count_documents({}),
            "total_scores": self.scores_collection.count_documents({}),
            "unique_documents": len(self.chunks_collection.distinct("document_id")),
            "chroma_collection_count": self.chroma_collection.count(),
        }
    
    def close(self):
        """Close database connections."""
        if hasattr(self, 'mongo_client'):
            self.mongo_client.close()
        logger.info("DocumentStore connections closed")