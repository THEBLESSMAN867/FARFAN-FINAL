"""
Advanced usage examples for the distributed document processing system.
Shows custom processors, error handling, and integration patterns.
"""

import sys
import os

# Add parent directory to path to import the module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from farfan.core.semantic_reranking import (
    SemanticReranker, 
    ContextExpander, 
    SimilarityScorer,
    EvidenceChunk
)
import numpy as np


def custom_score_combination(original_score, similarity_scores, cross_attention_score=0.0):
    """Custom scoring function that emphasizes sentence-level similarity."""
    chunk_sim = similarity_scores.get('chunk_similarity', 0.0)
    max_sentence_sim = similarity_scores.get('max_sentence_similarity', 0.0)
    avg_sentence_sim = similarity_scores.get('avg_sentence_similarity', 0.0)
    
    # Custom weighting strategy
    semantic_score = (
        0.4 * chunk_sim +
        0.4 * max_sentence_sim + 
        0.2 * avg_sentence_sim
    )
    
    # Boost results with high sentence count (more comprehensive)
    sentence_count = similarity_scores.get('sentence_count', 1)
    sentence_bonus = min(0.1, sentence_count * 0.02)
    
    combined_score = 0.3 * original_score + 0.7 * semantic_score + sentence_bonus
    
    return combined_score


def main():
    """Demonstrate advanced usage with custom scoring and batch processing."""
    
    # Create larger set of diverse evidence chunks
    evidence_chunks = [
        EvidenceChunk(
            id="tech1", 
            content="Artificial intelligence systems use neural networks to simulate human decision-making processes.",
            score=0.89, document_id="tech_doc", position=0
        ),
        EvidenceChunk(
            id="tech2",
            content="Machine learning algorithms require extensive training data to achieve optimal performance.",
            score=0.87, document_id="tech_doc", position=1
        ),
        EvidenceChunk(
            id="tech3",
            content="Deep learning architectures like transformers have revolutionized natural language processing.",
            score=0.85, document_id="tech_doc", position=2
        ),
        EvidenceChunk(
            id="bio1",
            content="Genetic algorithms mimic evolutionary processes to solve optimization problems.",
            score=0.82, document_id="bio_doc", position=0
        ),
        EvidenceChunk(
            id="bio2", 
            content="Biological neural networks inspire artificial neural network architectures.",
            score=0.80, document_id="bio_doc", position=1
        ),
        EvidenceChunk(
            id="math1",
            content="Statistical models provide mathematical foundations for machine learning techniques.",
            score=0.78, document_id="math_doc", position=0
        ),
        EvidenceChunk(
            id="app1",
            content="Computer vision applications utilize convolutional neural networks for image recognition.",
            score=0.75, document_id="app_doc", position=0
        ),
        EvidenceChunk(
            id="app2",
            content="Recommendation systems employ collaborative filtering to predict user preferences.",
            score=0.73, document_id="app_doc", position=1
        )
    ]
    
    # Create comprehensive document store
    document_store = {
        "tech_doc": (
            "Introduction to modern AI technologies. "
            "Artificial intelligence systems use neural networks to simulate human decision-making processes. "
            "Machine learning algorithms require extensive training data to achieve optimal performance. "
            "Deep learning architectures like transformers have revolutionized natural language processing. "
            "These technologies continue to evolve rapidly."
        ),
        "bio_doc": (
            "Intersection of biology and artificial intelligence. "
            "Genetic algorithms mimic evolutionary processes to solve optimization problems. "
            "Biological neural networks inspire artificial neural network architectures. "
            "Bio-inspired computing shows promising results in complex domains."
        ),
        "math_doc": (
            "Mathematical foundations of machine learning. "
            "Statistical models provide mathematical foundations for machine learning techniques. "
            "Linear algebra and calculus are essential for understanding ML algorithms. "
            "Probability theory underlies many machine learning concepts."
        ),
        "app_doc": (
            "Real-world applications of artificial intelligence. "
            "Computer vision applications utilize convolutional neural networks for image recognition. "
            "Recommendation systems employ collaborative filtering to predict user preferences. "
            "These applications demonstrate the practical value of AI research."
        )
    }
    
    # Create chunk store
    chunk_store = {}
    for doc_id, text in document_store.items():
        sentences = text.split('. ')
        chunk_store[doc_id] = [s.strip() + '.' for s in sentences if s.strip()]
    
    # Initialize advanced components
    context_expander = ContextExpander(
        context_window_size=3,
        max_context_chars=400,
        document_store=document_store,
        chunk_store=chunk_store
    )
    
    similarity_scorer = SimilarityScorer(
        model_name="all-MiniLM-L6-v2",
        batch_size=8,
        enable_caching=True
    )
    
    # Create advanced re-ranker with custom scoring
    reranker = SemanticReranker(
        context_expander=context_expander,
        similarity_scorer=similarity_scorer,
        semantic_weight=0.8,
        context_weight=0.4,
        sentence_weight=0.3,
        cross_attention_weight=0.1,
        enable_cross_attention=True,
        score_combination_func=custom_score_combination
    )
    
    # Multiple test queries for batch processing
    test_queries = [
        "How do neural networks learn from data?",
        "What are the applications of machine learning in computer vision?", 
        "How does biology inspire artificial intelligence algorithms?",
        "What mathematical concepts are important for machine learning?"
    ]
    
    print("Advanced Semantic Re-ranking Demo")
    print("=" * 50)
    
    # Process each query individually first
    for i, query in enumerate(test_queries):
        print(f"\nQuery {i+1}: {query}")
        print("-" * 30)
        
        # Re-rank with different configurations
        standard_results = reranker.rerank(
            query=query,
            initial_results=evidence_chunks,
            top_k=3,
            use_context=True
        )
        
        print("Top 3 results:")
        for result in standard_results:
            chunk = result.evidence_chunk
            print(f"{result.rank}. {chunk.content[:70]}...")
            print(f"   Scores - Original: {result.original_score:.3f}, "
                  f"Semantic: {result.semantic_score:.3f}, "
                  f"Combined: {result.combined_score:.3f}")
            print(f"   Sentence analysis: {result.sentence_scores}")
        
        # Show explanation for top result
        if standard_results:
            print("\nTop result explanation:")
            explanation = reranker.explain_ranking(standard_results[0])
            print(f"  Context usage: {explanation['context_info']}")
            print(f"  Score breakdown: {explanation['score_breakdown']}")
    
    # Demonstrate batch processing
    print("\n" + "="*50)
    print("Batch Processing Demo")
    print("="*50)
    
    query_result_pairs = [
        (query, evidence_chunks) for query in test_queries[:2]
    ]
    
    batch_results = reranker.batch_rerank(
        query_result_pairs=query_result_pairs,
        top_k=3,
        use_context=True
    )
    
    for i, (query, results) in enumerate(zip(test_queries[:2], batch_results)):
        print(f"\nBatch Query {i+1}: {query}")
        print(f"Top result: {results[0].evidence_chunk.content[:60]}...")
        print(f"Combined score: {results[0].combined_score:.3f}")
    
    # Demonstrate configuration updates
    print("\n" + "="*50)
    print("Configuration Update Demo")
    print("="*50)
    
    # Update weights and re-run
    reranker.update_configuration(
        semantic_weight=0.9,
        context_weight=0.6,
        sentence_weight=0.5
    )
    
    updated_results = reranker.rerank(
        query=test_queries[0],
        initial_results=evidence_chunks[:4],
        top_k=2,
        use_context=True
    )
    
    print(f"Results with updated configuration:")
    for result in updated_results:
        chunk = result.evidence_chunk
        print(f"{result.rank}. {chunk.content[:60]}...")
        print(f"   Combined score: {result.combined_score:.3f}")
    
    # Show overall statistics
    print("\n" + "="*50)
    print("Overall Statistics")
    print("="*50)
    
    all_results = []
    for results in batch_results:
        all_results.extend(results)
    
    stats = reranker.get_statistics(all_results)
    print(f"Statistics for {stats['total_results']} results:")
    print(f"Score ranges - Combined: {stats['score_statistics']['combined']['min']:.3f} to {stats['score_statistics']['combined']['max']:.3f}")
    print(f"Context usage: {stats['context_usage']}")
    
    # Cache information
    print(f"\nSimilarity scorer cache size: {similarity_scorer.get_cache_size()}")
=======
#!/usr/bin/env python3
"""
Advanced usage examples for the distributed document processing system.
Shows custom processors, error handling, and integration patterns.
"""

import os
import sys
import time
import json
from pathlib import Path
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent.parent))

from distributed_processor import (
    DistributedDocumentProcessor,
    ProcessingConfig,
    DocumentTask,
    ProcessingResult
)


class PolicyDocumentProcessor:
    """
    Advanced document processor with specific logic for policy documents.
    Demonstrates how to create custom processors with state and configuration.
    """
    
    def __init__(self, analysis_config: Dict[str, Any]):
        self.analysis_config = analysis_config
        self.keywords = analysis_config.get("keywords", [])
        self.required_sections = analysis_config.get("required_sections", [])
        
    def process(self, file_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Process a policy document with advanced analysis."""
        
        # Simulate reading and analyzing the document
        document_size = metadata.get("file_size", 1000000)
        processing_time = min(document_size / 5000000, 10)  # Scale processing time
        
        time.sleep(processing_time)
        
        # Simulate document analysis
        analysis_results = {
            "document_info": {
                "file_path": file_path,
                "document_id": metadata.get("document_id", "unknown"),
                "file_size_bytes": document_size,
                "estimated_pages": document_size // 125000,  # ~125KB per page
            },
            "content_analysis": {
                "keyword_matches": self._find_keywords(file_path),
                "section_analysis": self._analyze_sections(file_path),
                "compliance_score": self._calculate_compliance_score(file_path),
                "risk_indicators": self._identify_risks(file_path)
            },
            "metadata": {
                "analysis_timestamp": time.time(),
                "processor_version": "2.0.0",
                "processing_time_seconds": processing_time,
                "analysis_config": self.analysis_config
            }
        }
        
        # Simulate potential errors for some documents
        if hash(file_path) % 20 == 0:  # 5% failure rate
            raise Exception(f"Simulated processing error for {file_path}")
        
        return analysis_results
    
    def _find_keywords(self, file_path: str) -> Dict[str, int]:
        """Simulate keyword extraction."""
        keyword_counts = {}
        for keyword in self.keywords:
            # Simulate finding keywords based on file path hash
            count = abs(hash(f"{file_path}_{keyword}")) % 10
            if count > 0:
                keyword_counts[keyword] = count
        return keyword_counts
    
    def _analyze_sections(self, file_path: str) -> Dict[str, Any]:
        """Simulate section analysis."""
        sections_found = []
        confidence_scores = {}
        
        for section in self.required_sections:
            # Simulate section detection
            if abs(hash(f"{file_path}_{section}")) % 4 != 0:  # 75% detection rate
                sections_found.append(section)
                confidence_scores[section] = 0.7 + (abs(hash(f"{file_path}_{section}")) % 30) / 100
        
        return {
            "sections_found": sections_found,
            "sections_missing": list(set(self.required_sections) - set(sections_found)),
            "confidence_scores": confidence_scores,
            "completeness_score": len(sections_found) / len(self.required_sections)
        }
    
    def _calculate_compliance_score(self, file_path: str) -> float:
        """Calculate compliance score."""
        base_score = 0.6 + (abs(hash(file_path)) % 40) / 100
        return min(base_score, 1.0)
    
    def _identify_risks(self, file_path: str) -> List[Dict[str, Any]]:
        """Identify potential risks."""
        risk_indicators = [
            {"type": "outdated_policy", "severity": "medium", "confidence": 0.7},
            {"type": "missing_approval", "severity": "high", "confidence": 0.8},
            {"type": "unclear_language", "severity": "low", "confidence": 0.6}
        ]
        
        # Randomly select some risks based on file path
        selected_risks = []
        for i, risk in enumerate(risk_indicators):
            if abs(hash(f"{file_path}_{i}")) % 3 == 0:  # 33% chance each
                selected_risks.append(risk)
        
        return selected_risks


def run_custom_processor_example():
    """Example using a custom processor with advanced configuration."""
    print("=== Custom Processor Example ===")
    
    # Configure the custom processor
    analysis_config = {
        "keywords": ["compliance", "policy", "regulation", "requirement", "mandatory"],
        "required_sections": [
            "purpose", "scope", "definitions", "responsibilities", 
            "procedures", "compliance", "review_process"
        ],
        "risk_threshold": 0.7,
        "detailed_analysis": True
    }
    
    # Create custom processor instance
    custom_processor = PolicyDocumentProcessor(analysis_config)
    
    # Configure the distributed processor
    config = ProcessingConfig(
        max_workers=3,
        max_memory_per_worker=2.0,
        timeout=180,
        retry_attempts=2,
        enable_progress_tracking=True,
        log_level="INFO"
    )
    
    processor = DistributedDocumentProcessor(config)
    
    # Create tasks for policy documents
    tasks = []
    departments = ["HR", "Finance", "IT", "Legal", "Operations"]
    
    for i in range(25):
        task = DocumentTask(
            document_id=f"policy_{i:03d}",
            file_path=f"/policies/{departments[i % len(departments)]}/policy_{i:03d}.pdf",
            priority=1 if i < 10 else 2,
            metadata={
                "document_id": f"policy_{i:03d}",
                "file_size": 15_000_000 + (i * 50_000),
                "department": departments[i % len(departments)],
                "document_type": "policy",
                "last_updated": "2023-01-01"
            }
        )
        tasks.append(task)
    
    print(f"Processing {len(tasks)} policy documents with custom processor...")
    
    # Process using the custom processor
    results = processor.process_documents(tasks, custom_processor.process)
    
    # Analyze results
    successful = [r for r in results if r.success]
    failed = [r for r in results if not r.success]
    
    print(f"\nCustom Processing Results:")
    print(f"  Successful: {len(successful)}")
    print(f"  Failed: {len(failed)}")
    
    # Analyze the successful results
    if successful:
        avg_compliance = sum(
            r.result["content_analysis"]["compliance_score"] 
            for r in successful if r.result
        ) / len(successful)
        
        total_risks = sum(
            len(r.result["content_analysis"]["risk_indicators"]) 
            for r in successful if r.result
        )
        
        print(f"  Average compliance score: {avg_compliance:.2f}")
        print(f"  Total risk indicators found: {total_risks}")
    
    # Save detailed results
    processor.save_results(results, "custom_processor_results.json")


def run_error_handling_example():
    """Example demonstrating robust error handling and retry logic."""
    print("\n=== Error Handling Example ===")
    
    def unreliable_processor(file_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Processor that fails randomly to test error handling."""
        
        # Simulate different types of failures
        failure_type = abs(hash(file_path)) % 10
        
        if failure_type < 3:  # 30% failure rate
            if failure_type == 0:
                raise MemoryError(f"Out of memory processing {file_path}")
            elif failure_type == 1:
                raise TimeoutError(f"Timeout processing {file_path}")
            else:
                raise ValueError(f"Invalid data in {file_path}")
        
        # Simulate successful processing
        time.sleep(0.5)
        return {
            "file_path": file_path,
            "status": "success",
            "processing_time": 0.5
        }
    
    # Configuration with aggressive retry settings
    config = ProcessingConfig(
        max_workers=2,
        max_memory_per_worker=1.0,
        timeout=30,
        retry_attempts=3,  # Try up to 3 times
        enable_progress_tracking=True,
        log_level="WARNING"
    )
    
    processor = DistributedDocumentProcessor(config)
    
    # Create tasks that will have mixed success/failure
    tasks = []
    for i in range(15):
        task = DocumentTask(
            document_id=f"unreliable_{i:02d}",
            file_path=f"/test/unreliable_doc_{i:02d}.pdf",
            priority=1,
            metadata={"file_size": 1_000_000}
        )
        tasks.append(task)
    
    print(f"Processing {len(tasks)} documents with unreliable processor (30% failure rate)...")
    
    results = processor.process_documents(tasks, unreliable_processor)
    
    # Analyze error patterns
    successful = [r for r in results if r.success]
    failed = [r for r in results if not r.success]
    
    print(f"\nError Handling Results:")
    print(f"  Successful after retries: {len(successful)}")
    print(f"  Final failures: {len(failed)}")
    
    # Categorize errors
    error_types = {}
    for result in failed:
        error_type = result.error.split(':')[0] if result.error else "Unknown"
        error_types[error_type] = error_types.get(error_type, 0) + 1
    
    print("  Error breakdown:")
    for error_type, count in error_types.items():
        print(f"    {error_type}: {count}")
    
    processor.save_results(results, "error_handling_results.json")


def run_batch_processing_example():
    """Example of processing documents in batches with different priorities."""
    print("\n=== Batch Processing Example ===")
    
    def priority_processor(file_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Processor that takes different time based on priority."""
        priority = metadata.get("priority", 3)
        
        # High priority documents get faster processing
        base_time = 2.0 - (priority * 0.3)  # Priority 1: 1.7s, Priority 2: 1.4s, etc.
        time.sleep(max(base_time, 0.2))
        
        return {
            "file_path": file_path,
            "priority": priority,
            "processing_time": base_time,
            "batch_info": metadata.get("batch_info", {})
        }
    
    config = ProcessingConfig(
        max_workers=4,
        max_memory_per_worker=1.5,
        timeout=60,
        retry_attempts=1,
        enable_progress_tracking=True,
        log_level="INFO"
    )
    
    processor = DistributedDocumentProcessor(config)
    
    # Create batches with different priorities
    batches = [
        {"name": "urgent", "priority": 1, "count": 5},
        {"name": "normal", "priority": 2, "count": 10},
        {"name": "background", "priority": 3, "count": 8}
    ]
    
    tasks = []
    for batch in batches:
        for i in range(batch["count"]):
            task = DocumentTask(
                document_id=f"{batch['name']}_{i:02d}",
                file_path=f"/batch/{batch['name']}/doc_{i:02d}.pdf",
                priority=batch["priority"],
                metadata={
                    "priority": batch["priority"],
                    "file_size": 5_000_000,
                    "batch_info": {
                        "batch_name": batch["name"],
                        "batch_size": batch["count"]
                    }
                }
            )
            tasks.append(task)
    
    print(f"Processing {len(tasks)} documents in priority batches...")
    
    start_time = time.time()
    results = processor.process_documents(tasks, priority_processor)
    total_time = time.time() - start_time
    
    # Analyze batch processing results
    successful = [r for r in results if r.success]
    
    # Group results by batch
    batch_results = {}
    for result in successful:
        if result.result:
            batch_name = result.result.get("batch_info", {}).get("batch_name", "unknown")
            if batch_name not in batch_results:
                batch_results[batch_name] = []
            batch_results[batch_name].append(result)
    
    print(f"\nBatch Processing Results (Total time: {total_time:.2f}s):")
    for batch_name, batch_results_list in batch_results.items():
        avg_time = sum(r.processing_time for r in batch_results_list) / len(batch_results_list)
        print(f"  {batch_name.capitalize()} batch: {len(batch_results_list)} docs, avg time: {avg_time:.2f}s")
    
    processor.save_results(results, "batch_processing_results.json")


def main():
    """Run advanced usage examples."""
    print("Advanced Distributed Document Processing Examples")
    print("=" * 60)
    
    try:
        # Run custom processor example
        run_custom_processor_example()
        
        # Run error handling example
        run_error_handling_example()
        
        # Run batch processing example
        run_batch_processing_example()
        
        print("\n" + "=" * 60)
        print("All advanced examples completed successfully!")
        
    except Exception as e:
        print(f"Error running advanced examples: {e}")
        raise
>>>>>>> c7b2074 (Implement parallel document processing system with task queue management and resource control for large-scale PDF analysis)


if __name__ == "__main__":
    main()
