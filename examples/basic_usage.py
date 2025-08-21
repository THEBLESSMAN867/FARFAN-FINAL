#!/usr/bin/env python3
"""
Basic usage example for the distributed document processing system.
Demonstrates processing multiple policy documents with different configurations.
"""

import os
import sys
# NOTE: Broken import list removed to restore syntax.
# from some_module import (
#     EmbeddingBuilder, VectorIndex, LexicalIndex, HybridRetriever,
#     ChunkEmbedding, QueryContext,
# )


def create_sample_documents() -> List[Dict[str, Any]]:
    """Crea documentos de muestra para demostrar el sistema."""
    return [
        {
            "chunk_id": "pdt_001_intro_01",
            "content": "El marco regulatorio de supervisión prudencial establece los principios fundamentales para la evaluación de riesgos en entidades financieras. Este documento presenta las metodologías de análisis cuantitativo y cualitativo aplicables a la supervisión bancaria.",
            "title": "Marco Regulatorio - Introducción",
            "pdt_id": "PDT_001",
            "seccion": "Introducción",
            "pagina_inicio": 1,
            "pagina_fin": 2,
            "posicion_documento": 1,
            "hash_texto": "abc123def456"
        },
        {
            "chunk_id": "pdt_001_riesgos_01", 
            "content": "Los riesgos operativos comprenden las pérdidas potenciales resultantes de procesos internos inadecuados, fallas en sistemas, errores humanos o eventos externos. La gestión eficaz requiere identificación, medición, control y monitoreo continuo.",
            "title": "Análisis de Riesgos Operativos",
            "pdt_id": "PDT_001",
            "seccion": "Riesgos_Operativos", 
            "pagina_inicio": 15,
            "pagina_fin": 16,
            "posicion_documento": 15,
            "hash_texto": "xyz789uvw012"
        },
        {
            "chunk_id": "pdt_002_solvencia_01",
            "content": "La evaluación de solvencia analiza la capacidad de la entidad para cumplir sus obligaciones. Los indicadores clave incluyen el ratio de capital, la calidad de activos, rentabilidad y eficiencia operacional según estándares internacionales de Basilea III.",
            "title": "Evaluación de Solvencia",
            "pdt_id": "PDT_002",
            "seccion": "Solvencia_Bancaria",
            "pagina_inicio": 8,
            "pagina_fin": 10,
            "posicion_documento": 8,
            "hash_texto": "mno345pqr678"
        },
        {
            "chunk_id": "pdt_002_liquidez_01",
            "content": "El riesgo de liquidez se refiere a la incapacidad de la entidad para financiar incrementos en activos o cumplir obligaciones sin incurrir en pérdidas inaceptables. Se evalúa mediante ratios LCR y NSFR establecidos en Basilea III.",
            "title": "Gestión de Liquidez",
            "pdt_id": "PDT_002", 
            "seccion": "Riesgo_Liquidez",
            "pagina_inicio": 22,
            "pagina_fin": 24,
            "posicion_documento": 22,
            "hash_texto": "stu901vwx234"
        },
        {
            "chunk_id": "pdt_003_decalogo_01",
            "content": "El Decálogo establece diez principios fundamentales para la supervisión efectiva: 1) Independencia supervisora, 2) Marco legal claro, 3) Poderes correctivos, 4) Proceso supervisorio continuo, 5) Validación de información, 6) Evaluación integral de riesgos, 7) Comunicación efectiva, 8) Supervisión consolidada, 9) Cooperación internacional, 10) Transparencia y rendición de cuentas.",
            "title": "Principios del Decálogo",
            "pdt_id": "PDT_003",
            "seccion": "Decalogo_Principios",
            "pagina_inicio": 3,
            "pagina_fin": 5,
            "posicion_documento": 3,
            "hash_texto": "jkl567mno890"
        }
    ]


def main():
    """Demonstrate basic usage of the semantic re-ranking system."""
    
    # Sample initial search results
    initial_results = [
        EvidenceChunk(
            id="doc1_chunk1",
            content="Machine learning algorithms can be used to analyze large datasets and extract meaningful patterns.",
            score=0.85,
            document_id="doc1",
            position=0,
            metadata={"source": "research_paper_1.pdf"}
        ),
        EvidenceChunk(
            id="doc2_chunk1", 
            content="Deep learning models require substantial computational resources for training.",
            score=0.78,
            document_id="doc2",
            position=0,
            metadata={"source": "article_2.txt"}
        ),
        EvidenceChunk(
            id="doc1_chunk2",
            content="Data preprocessing is a crucial step in the machine learning pipeline.",
            score=0.72,
            document_id="doc1", 
            position=1,
            metadata={"source": "research_paper_1.pdf"}
        ),
        EvidenceChunk(
            id="doc3_chunk1",
            content="Natural language processing enables computers to understand human language.",
            score=0.69,
            document_id="doc3",
            position=0,
            metadata={"source": "book_chapter_3.txt"}
        )
    ]
    
    # Sample document store for context expansion
    document_store = {
        "doc1": (
            "Introduction to machine learning concepts. "
            "Machine learning algorithms can be used to analyze large datasets and extract meaningful patterns. "
            "Data preprocessing is a crucial step in the machine learning pipeline. "
            "Feature engineering helps improve model performance significantly."
        ),
        "doc2": (
            "Overview of deep learning architectures. "
            "Deep learning models require substantial computational resources for training. "
            "GPU acceleration can significantly speed up the training process."
        ),
        "doc3": (
            "Fundamentals of computational linguistics. "
            "Natural language processing enables computers to understand human language. "
            "Tokenization is the first step in text processing."
        )
    }
    
    # Chunk the documents for context expansion
    chunk_store = {}
    for doc_id, text in document_store.items():
        sentences = text.split('. ')
        chunk_store[doc_id] = [s.strip() + '.' for s in sentences if s.strip()]
    
    # Initialize components
    context_expander = ContextExpander(
        context_window_size=2,
        document_store=document_store,
        chunk_store=chunk_store
    )
    
    similarity_scorer = SimilarityScorer(
        model_name="all-MiniLM-L6-v2",
        batch_size=16
    )
    
    # Create re-ranker
    reranker = SemanticReranker(
        context_expander=context_expander,
        similarity_scorer=similarity_scorer,
        semantic_weight=0.7,
        context_weight=0.3,
        enable_cross_attention=False
    )
    
    # Test query
    query = "How do machine learning algorithms process data?"
    
    print(f"Query: {query}")
    print(f"Initial results: {len(initial_results)}")
    print("\nOriginal ranking:")
    for i, chunk in enumerate(initial_results):
        print(f"{i+1}. {chunk.content[:60]}... (score: {chunk.score:.3f})")
    
    # Perform re-ranking
    reranked_results = reranker.rerank(
        query=query,
        initial_results=initial_results,
        top_k=4,
        use_context=True
    )
    
    print("\nRe-ranked results:")
    for result in reranked_results:
        chunk = result.evidence_chunk
        print(f"{result.rank}. {chunk.content[:60]}... ")
        print(f"   Original: {result.original_score:.3f}, "
              f"Semantic: {result.semantic_score:.3f}, "
              f"Combined: {result.combined_score:.3f}")
        print(f"   Context: {len(result.contextual_evidence.preceding_context)} preceding, "
              f"{len(result.contextual_evidence.following_context)} following")
        print()
    
    # Show detailed explanation for top result
    if reranked_results:
        print("Detailed explanation for top result:")
        explanation = reranker.explain_ranking(reranked_results[0])
        for key, value in explanation.items():
            print(f"  {key}: {value}")
    
    # Show statistics
    print("\nRe-ranking statistics:")
    stats = reranker.get_statistics(reranked_results)
    for key, value in stats.items():
        print(f"  {key}: {value}")
=======
#!/usr/bin/env python3
"""
Ejemplo básico de uso del sistema de retrieval híbrido.
"""

import os
import sys
import tempfile
import shutil
from typing import List, Dict, Any

# Añadir path del proyecto
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from farfan.core.retrieval_engine import (
    EmbeddingBuilder, VectorIndex, LexicalIndex, HybridRetriever,
    ChunkEmbedding, QueryContext
)


def create_sample_documents() -> List[Dict[str, Any]]:
    """Crea documentos de muestra para demostrar el sistema."""
    return [
        {
            "chunk_id": "pdt_001_intro_01",
            "content": "El marco regulatorio de supervisión prudencial establece los principios fundamentales para la evaluación de riesgos en entidades financieras. Este documento presenta las metodologías de análisis cuantitativo y cualitativo aplicables a la supervisión bancaria.",
            "title": "Marco Regulatorio - Introducción",
            "pdt_id": "PDT_001",
            "seccion": "Introducción",
            "pagina_inicio": 1,
            "pagina_fin": 2,
            "posicion_documento": 1,
            "hash_texto": "abc123def456"
        },
        {
            "chunk_id": "pdt_001_riesgos_01", 
            "content": "Los riesgos operativos comprenden las pérdidas potenciales resultantes de procesos internos inadecuados, fallas en sistemas, errores humanos o eventos externos. La gestión eficaz requiere identificación, medición, control y monitoreo continuo.",
            "title": "Análisis de Riesgos Operativos",
            "pdt_id": "PDT_001",
            "seccion": "Riesgos_Operativos", 
            "pagina_inicio": 15,
            "pagina_fin": 16,
            "posicion_documento": 15,
            "hash_texto": "xyz789uvw012"
        },
        {
            "chunk_id": "pdt_002_solvencia_01",
            "content": "La evaluación de solvencia analiza la capacidad de la entidad para cumplir sus obligaciones. Los indicadores clave incluyen el ratio de capital, la calidad de activos, rentabilidad y eficiencia operacional según estándares internacionales de Basilea III.",
            "title": "Evaluación de Solvencia",
            "pdt_id": "PDT_002",
            "seccion": "Solvencia_Bancaria",
            "pagina_inicio": 8,
            "pagina_fin": 10,
            "posicion_documento": 8,
            "hash_texto": "mno345pqr678"
        },
        {
            "chunk_id": "pdt_002_liquidez_01",
            "content": "El riesgo de liquidez se refiere a la incapacidad de la entidad para financiar incrementos en activos o cumplir obligaciones sin incurrir en pérdidas inaceptables. Se evalúa mediante ratios LCR y NSFR establecidos en Basilea III.",
            "title": "Gestión de Liquidez",
            "pdt_id": "PDT_002", 
            "seccion": "Riesgo_Liquidez",
            "pagina_inicio": 22,
            "pagina_fin": 24,
            "posicion_documento": 22,
            "hash_texto": "stu901vwx234"
        },
        {
            "chunk_id": "pdt_003_decalogo_01",
            "content": "El Decálogo establece diez principios fundamentales para la supervisión efectiva: 1) Independencia supervisora, 2) Marco legal claro, 3) Poderes correctivos, 4) Proceso supervisorio continuo, 5) Validación de información, 6) Evaluación integral de riesgos, 7) Comunicación efectiva, 8) Supervisión consolidada, 9) Cooperación internacional, 10) Transparencia y rendición de cuentas.",
            "title": "Principios del Decálogo",
            "pdt_id": "PDT_003",
            "seccion": "Decalogo_Principios",
            "pagina_inicio": 3,
            "pagina_fin": 5,
            "posicion_documento": 3,
            "hash_texto": "jkl567mno890"
        }
    ]


def main():
    """Función principal de demostración."""
    print("🔍 Sistema de Retrieval Híbrido - Ejemplo Básico")
    print("=" * 50)
    
    # Crear directorio temporal para índices
    temp_dir = tempfile.mkdtemp()
    print(f"📁 Directorio temporal: {temp_dir}")
    
    try:
        # 1. Inicializar componentes
        print("\n🧠 Inicializando componentes...")
        
        embedding_builder = EmbeddingBuilder(
            model_name="all-MiniLM-L6-v2",  # Modelo más pequeño para demo
            device="cpu"
        )
        
        vector_index = VectorIndex(
            embedding_dim=embedding_builder.get_embedding_dimension(),
            metric="IP",
            index_type="Flat"
        )
        
        lexical_index = LexicalIndex(
            index_dir=os.path.join(temp_dir, "whoosh_index"),
            language="es"
        )
        
        retriever = HybridRetriever(
            embedding_builder=embedding_builder,
            vector_index=vector_index,
            lexical_index=lexical_index
        )
        
        print("✅ Componentes inicializados correctamente")
        
        # 2. Indexar documentos de muestra
        print("\n📊 Indexando documentos de muestra...")
        
        sample_docs = create_sample_documents()
        
        # Indexar en índice léxico
        lexical_count = lexical_index.index_documents(sample_docs)
        print(f"📝 Indexados {lexical_count} documentos en índice léxico")
        
        # Generar embeddings y indexar en índice vectorial
        texts = [doc["content"] for doc in sample_docs]
        embeddings, _ = embedding_builder.batch_embeddings(texts, show_progress=True)
        
        chunk_embeddings = []
        for i, doc in enumerate(sample_docs):
            chunk_emb = ChunkEmbedding(
                id_chunk=doc["chunk_id"],
                vector_embedding=embeddings[i],
                metadata=doc
            )
            chunk_embeddings.append(chunk_emb)
        
        vector_indices = vector_index.add_to_index(embeddings, chunk_embeddings)
        print(f"🔢 Indexados {len(vector_indices)} embeddings en índice vectorial")
        
        # 3. Ejemplos de búsqueda
        print("\n🔎 Ejemplos de búsqueda híbrida:")
        print("-" * 40)
        
        queries = [
            "¿Cuáles son los principios del Decálogo de supervisión?",
            "Análisis de riesgos operativos en bancos",
            "Evaluación de solvencia y liquidez bancaria",
            "Marco regulatorio Basilea III"
        ]
        
        for i, query in enumerate(queries, 1):
            print(f"\n🔍 Query {i}: {query}")
            
            # Búsqueda híbrida
            results = retriever.hybrid_search(
                query=query,
                top_k=3,
                semantic_weight=0.6,
                lexical_weight=0.4,
                enable_reranking=True,
                min_score_threshold=0.01
            )
            
            if results:
                for j, result in enumerate(results, 1):
                    print(f"   📄 Resultado {j}:")
                    print(f"      ID: {result.chunk_id}")
                    print(f"      Score: {result.score:.4f}")
                    print(f"      Fuente: {result.source}")
                    print(f"      PDT: {result.citation['pdt_id']}")
                    print(f"      Sección: {result.citation['seccion']}")
                    print(f"      Página: {result.citation['pagina']}")
                    
                    if result.text_snippet:
                        snippet = result.text_snippet[:150] + "..." if len(result.text_snippet) > 150 else result.text_snippet
                        print(f"      Snippet: {snippet}")
                    print()
            else:
                print("   ❌ No se encontraron resultados")
        
        # 4. Búsqueda con contexto específico
        print("\n🎯 Búsqueda con contexto específico:")
        print("-" * 40)
        
        query_context = QueryContext(
            query_text="principios de supervisión prudencial",
            language="es",
            dimension_evaluacion="DE1",
            decalogo_item="principio_1"
        )
        
        context_results = retriever.hybrid_search(query_context, top_k=2)
        
        for result in context_results:
            print(f"📋 {result.chunk_id} - Score: {result.score:.4f}")
            print(f"    {result.citation['pdt_id']} | {result.citation['seccion']}")
        
        # 5. Estadísticas del sistema
        print("\n📈 Estadísticas del sistema:")
        print("-" * 40)
        
        stats = retriever.get_retriever_stats()
        print(f"🔢 Vectores indexados: {stats['vector_index']['total_vectors']}")
        print(f"📝 Documentos léxicos: {stats['lexical_index']['total_documents']}")
        print(f"🧠 Cross-encoder disponible: {stats['cross_encoder_loaded']}")
        print(f"💾 Memoria vectorial (MB): {stats['vector_index']['memory_usage_mb']:.2f}")
        print(f"💾 Índice léxico (MB): {stats['lexical_index']['index_size_mb']:.2f}")
        
        # 6. Ejemplo de chunks similares
        print("\n🔗 Búsqueda de chunks similares:")
        print("-" * 40)
        
        similar_chunks = retriever.get_similar_chunks("pdt_001_riesgos_01", top_k=2)
        
        print(f"Similares a 'pdt_001_riesgos_01':")
        for chunk in similar_chunks:
            print(f"  📎 {chunk.chunk_id} - Score: {chunk.score:.4f}")
        
        print("\n✅ Demostración completada exitosamente!")
        
    except Exception as e:
        print(f"\n❌ Error durante la demostración: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Limpiar recursos
        try:
            lexical_index.close()
            shutil.rmtree(temp_dir)
            print(f"\n🧹 Directorio temporal limpiado: {temp_dir}")
        except Exception as e:
            print(f"⚠️ Error limpiando directorio temporal: {e}")
>>>>>>> ccbc522 (Build hybrid search indexing system combining semantic embeddings and lexical search for PDT document retrieval)
=======
import time
import threading
from pathlib import Path

# Add parent directory to path to import our modules
sys.path.append(str(Path(__file__).parent.parent))

from distributed_processor import (
    DistributedDocumentProcessor,
    ProcessingConfig,
    DocumentTask
)


def mock_pdf_processor(file_path: str, metadata: dict) -> dict:
    """
    Mock processor that simulates PDF document analysis.
    Replace this with your actual document processing logic.
    """
    # Simulate processing time (0.5-3 seconds per document)
    processing_time = 0.5 + (hash(file_path) % 25) / 10
    time.sleep(processing_time)
    
    # Simulate analysis results
    return {
        "document_path": file_path,
        "total_pages": 200,
        "processed_pages": 200,
        "key_findings": [
            "Policy compliance section identified",
            "Risk assessment framework present",
            "Implementation timeline specified"
        ],
        "confidence_score": 0.85 + (hash(file_path) % 15) / 100,
        "processing_metadata": {
            "processor_version": "1.0.0",
            "analysis_timestamp": time.time()
        }
    }


def create_sample_tasks(num_documents: int = 170) -> list:
    """Create sample document tasks for testing."""
    tasks = []
    
    for i in range(num_documents):
        task = DocumentTask(
            document_id=f"policy_doc_{i:03d}",
            file_path=f"/data/policies/document_{i:03d}.pdf",
            priority=1 if i < 50 else 2,  # Higher priority for first 50 docs
            metadata={
                "file_size": 25_000_000 + (i * 100_000),  # ~25MB + variation
                "document_type": "policy",
                "department": f"dept_{i % 10}",
                "classification": "internal"
            }
        )
        tasks.append(task)
    
    return tasks


def run_basic_example():
    """Run a basic processing example with default settings."""
    print("=== Basic Processing Example ===")
    
    # Create configuration for moderate load
    config = ProcessingConfig(
        max_workers=4,
        max_memory_per_worker=1.5,  # 1.5GB per worker
        timeout=120,  # 2 minutes per document
        retry_attempts=2,
        enable_progress_tracking=True,
        log_level="INFO"
    )
    
    # Initialize processor
    processor = DistributedDocumentProcessor(config)
    
    # Create 20 sample tasks for quick demo
    tasks = create_sample_tasks(20)
    
    print(f"Processing {len(tasks)} documents with {config.max_workers} workers...")
    
    # Process documents
    results = processor.process_documents(tasks, mock_pdf_processor)
    
    # Print results
    successful = [r for r in results if r.success]
    failed = [r for r in results if not r.success]
    
    print(f"\nResults:")
    print(f"  Successful: {len(successful)}")
    print(f"  Failed: {len(failed)}")
    print(f"  Average processing time: {sum(r.processing_time for r in successful) / len(successful):.2f}s")
    
    # Save results
    processor.save_results(results, "basic_example_results.json")
    print("Results saved to basic_example_results.json")


def run_high_throughput_example():
    """Run a high-throughput processing example for large document sets."""
    print("\n=== High Throughput Processing Example ===")
    
    # Configuration optimized for processing 170 large documents
    config = ProcessingConfig(
        max_workers=None,  # Auto-detect based on system
        max_memory_per_worker=2.5,  # 2.5GB per worker for large PDFs
        timeout=300,  # 5 minutes per document
        retry_attempts=3,
        enable_progress_tracking=True,
        log_level="INFO"
    )
    
    # Initialize processor
    processor = DistributedDocumentProcessor(config)
    
    # Create full set of tasks (170 documents)
    tasks = create_sample_tasks(170)
    
    print(f"Processing {len(tasks)} documents with {processor.config.max_workers} workers...")
    print("This may take several minutes...")
    
    # Start progress monitoring
    def print_progress():
        while True:
            if processor.progress_tracker:
                progress = processor.get_progress_report()
                if progress.get('progress_percentage', 0) >= 100:
                    break
                
                print(f"Progress: {progress['progress_percentage']:.1f}% "
                      f"({progress['completed']}/{progress['total_tasks']} completed, "
                      f"{progress['failed']} failed, "
                      f"ETA: {progress['estimated_total_time'] - progress['elapsed_time']:.0f}s)")
            
            time.sleep(15)  # Update every 15 seconds
    
    # Start progress monitoring in background
    progress_thread = threading.Thread(target=print_progress, daemon=True)
    progress_thread.start()
    
    # Process documents
    start_time = time.time()
    results = processor.process_documents(tasks, mock_pdf_processor)
    total_time = time.time() - start_time
    
    # Analyze results
    successful = [r for r in results if r.success]
    failed = [r for r in results if not r.success]
    
    print(f"\nHigh Throughput Processing Complete!")
    print(f"  Total time: {total_time:.2f} seconds")
    print(f"  Successful: {len(successful)}")
    print(f"  Failed: {len(failed)}")
    print(f"  Average processing time: {sum(r.processing_time for r in successful) / len(successful):.2f}s")
    print(f"  Throughput: {len(successful) / total_time:.2f} documents/second")
    
    # Save results
    processor.save_results(results, "high_throughput_results.json")
    print("Results saved to high_throughput_results.json")


def run_memory_constrained_example():
    """Run an example with memory constraints for limited resource environments."""
    print("\n=== Memory Constrained Processing Example ===")
    
    # Configuration for limited memory environments
    config = ProcessingConfig(
        max_workers=2,  # Fewer workers
        max_memory_per_worker=0.8,  # Reduced memory per worker
        timeout=180,
        retry_attempts=2,
        enable_progress_tracking=True,
        log_level="WARNING"  # Reduce logging overhead
    )
    
    processor = DistributedDocumentProcessor(config)
    tasks = create_sample_tasks(50)  # Process 50 documents
    
    print(f"Processing {len(tasks)} documents with memory constraints...")
    
    results = processor.process_documents(tasks, mock_pdf_processor)
    
    successful = [r for r in results if r.success]
    failed = [r for r in results if not r.success]
    
    print(f"\nMemory Constrained Processing Complete!")
    print(f"  Successful: {len(successful)}")
    print(f"  Failed: {len(failed)}")
    print(f"  Average memory used: {sum(r.memory_used for r in successful) / len(successful):.2f} MB")
    
    processor.save_results(results, "memory_constrained_results.json")


def main():
    """Run all examples."""
    print("Distributed Document Processing Examples")
    print("=" * 50)
    
    try:
        # Run basic example
        run_basic_example()
        
        # Uncomment to run more intensive examples
        # run_high_throughput_example()
        # run_memory_constrained_example()
        
        print("\n" + "=" * 50)
        print("All examples completed successfully!")
        
    except Exception as e:
        print(f"Error running examples: {e}")
        raise
>>>>>>> c7b2074 (Implement parallel document processing system with task queue management and resource control for large-scale PDF analysis)


if __name__ == "__main__":
    main()
