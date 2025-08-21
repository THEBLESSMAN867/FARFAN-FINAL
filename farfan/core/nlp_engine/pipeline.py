"""Main NLP processing pipeline."""
import asyncio
from typing import List, Dict, Any, Optional
from nlp_engine.models.document import Document, DocumentChunk, QueryResult
from nlp_engine.models.evidence import EvidenceResponse
from nlp_engine.ingestion.pdf_processor import PDFProcessor
from nlp_engine.processing.semantic_processor import SemanticProcessor
from nlp_engine.processing.vector_search import VectorSearchIndex
from nlp_engine.scoring.relevance_scorer import RelevanceScorer
from nlp_engine.evidence.evidence_generator import EvidenceGenerator
from datetime import datetime


class NLPPipeline:
    """Main pipeline for NLP processing from ingestion to evidence generation."""
    
    def __init__(self, 
                 embedding_model: str = "all-MiniLM-L6-v2",
                 chunk_size: int = 1000,
                 overlap: int = 100):
        self.pdf_processor = PDFProcessor(chunk_size=chunk_size, overlap=overlap)
        self.semantic_processor = SemanticProcessor(model_name=embedding_model)
        self.vector_index = VectorSearchIndex(dimension=384)  # MiniLM dimension
        self.scorer = RelevanceScorer()
        self.evidence_generator = EvidenceGenerator()
        
        # Storage for processed documents
        self.documents: Dict[str, Document] = {}
        self.document_chunks: Dict[str, DocumentChunk] = {}
    
    async def ingest_pdf(self, file_path: str) -> str:
        """Ingest a PDF file into the pipeline."""
        # Process PDF
        document = await self.pdf_processor.ingest_pdf(file_path)
        
        # Generate embeddings
        document = await self.semantic_processor.process_document(document)
        
        # Add to vector index
        if document.chunks:
            self.vector_index.add_chunks(document.chunks)
            
            # Store chunks for later retrieval
            for chunk in document.chunks:
                self.document_chunks[chunk.id] = chunk
        
        # Store document
        self.documents[document.id] = document
        
        return document.id
    
    async def process_query(self, query: str, top_k: int = 10) -> EvidenceResponse:
        """Process a query and return evidence response."""
        start_time = datetime.now()
        
        # Generate query embedding
        query_embedding = await self.semantic_processor.process_query(query)
        
        # Search vector index
        scores, search_results = self.vector_index.search(query_embedding, top_k)
        
        # Re-rank results
        ranked_results = self.scorer.rank_search_results(
            list(zip(search_results, scores)), query
        )
        
        # Generate evidence
        evidence_response = await self.evidence_generator.generate_evidence(
            query, ranked_results, self.document_chunks
        )
        
        # Add pipeline metadata
        evidence_response.metadata.update({
            'pipeline_execution_time': (datetime.now() - start_time).total_seconds(),
            'documents_in_index': len(self.documents),
            'chunks_in_index': len(self.document_chunks)
        })
        
        return evidence_response
    
    async def batch_ingest_pdfs(self, file_paths: List[str], max_concurrent: int = 5) -> List[str]:
        """Ingest multiple PDF files concurrently."""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def ingest_with_semaphore(file_path: str) -> str:
            async with semaphore:
                return await self.ingest_pdf(file_path)
        
        tasks = [ingest_with_semaphore(file_path) for file_path in file_paths]
        document_ids = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions
        successful_ids = [doc_id for doc_id in document_ids if isinstance(doc_id, str)]
        return successful_ids
    
    def get_pipeline_stats(self) -> Dict[str, Any]:
        """Get statistics about the pipeline state."""
        total_chunks = sum(len(doc.chunks or []) for doc in self.documents.values())
        
        return {
            'documents_count': len(self.documents),
            'chunks_count': total_chunks,
            'index_stats': self.vector_index.get_index_stats(),
            'embedding_dimension': self.semantic_processor.embedding_dim
        }
    
    def clear_pipeline(self) -> None:
        """Clear all data from the pipeline."""
        self.documents.clear()
        self.document_chunks.clear()
        self.vector_index.clear()
    
    async def save_index(self, filepath: str) -> None:
        """Save the vector index to disk."""
        self.vector_index.save_index(filepath)
    
    async def load_index(self, filepath: str) -> None:
        """Load the vector index from disk."""
        self.vector_index.load_index(filepath)
        
        # Rebuild document_chunks mapping
        self.document_chunks.clear()
        for metadata in self.vector_index.chunk_metadata:
            # Note: This is a simplified reconstruction
            # In practice, you'd want to store and reload full chunk objects
            chunk_id = metadata['id']
            self.document_chunks[chunk_id] = DocumentChunk(
                id=chunk_id,
                document_id=metadata['document_id'],
                content=metadata['content'],
                chunk_index=metadata['chunk_index'],
                start_position=0,  # Would need to store these
                end_position=len(metadata['content']),
                metadata=metadata.get('metadata', {})
            )