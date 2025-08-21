"""Main query optimizer that coordinates all optimization techniques."""

from typing import List, Dict, Optional, Set
from dataclasses import dataclass, asdict
import time
import uuid
from .domain_vocabulary import DomainVocabulary
from .synonym_expander import SynonymExpander, SynonymMatch
from .query_refiner import QueryRefiner, QueryVariation


@dataclass
class OptimizationTrace:
    """Tracks how a query was transformed during optimization."""
    optimization_id: str
    original_query: str
    timestamp: float
    synonym_expansions: Dict[str, List[Dict]]
    query_refinements: List[Dict]
    final_queries: List[str]
    optimization_stats: Dict
    execution_time: float


@dataclass
class OptimizedQuery:
    """Represents an optimized query with metadata."""
    query: str
    confidence: float
    optimization_type: str
    description: str
    transformations: List[Dict]
    trace_id: str


class QueryOptimizer:
    """Main query optimization engine that coordinates all optimization techniques."""
    
    def __init__(self, 
                 domain_vocabulary: Optional[DomainVocabulary] = None,
                 synonym_similarity_threshold: float = 0.8,
                 enable_tracing: bool = True):
        """
        Initialize the query optimizer.
        
        Args:
            domain_vocabulary: Domain-specific vocabulary for policy/DNP terms
            synonym_similarity_threshold: Threshold for similarity-based synonyms
            enable_tracing: Whether to track optimization transformations
        """
        self.domain_vocabulary = domain_vocabulary or DomainVocabulary()
        self.enable_tracing = enable_tracing
        
        # Initialize optimization components
        self.synonym_expander = SynonymExpander(
            domain_vocabulary=self.domain_vocabulary,
            similarity_threshold=synonym_similarity_threshold
        )
        self.query_refiner = QueryRefiner(domain_vocabulary=self.domain_vocabulary)
        
        # Trace storage
        self._optimization_traces: Dict[str, OptimizationTrace] = {}
    
    def optimize_query(self, 
                      query: str, 
                      max_variations: int = 10,
                      include_synonyms: bool = True,
                      include_refinements: bool = True,
                      min_confidence: float = 0.5) -> List[OptimizedQuery]:
        """
        Optimize a query using all available techniques.
        
        Args:
            query: Original query to optimize
            max_variations: Maximum number of query variations to return
            include_synonyms: Whether to include synonym expansions
            include_refinements: Whether to include query refinements
            min_confidence: Minimum confidence threshold for results
            
        Returns:
            List of optimized queries with metadata
        """
        start_time = time.time()
        optimization_id = str(uuid.uuid4())
        
        optimized_queries = []
        synonym_expansions = {}
        query_refinements = []
        
        try:
            # 1. Synonym expansion
            if include_synonyms:
                synonym_variations = self.synonym_expander.generate_synonym_queries(query, max_variations)
                synonym_expansions = self.synonym_expander.expand_query(query)
                
                for variation in synonym_variations:
                    if variation["query"] != query:  # Skip original
                        optimized_queries.append(OptimizedQuery(
                            query=variation["query"],
                            confidence=self._calculate_synonym_confidence(variation),
                            optimization_type="synonym_expansion",
                            description=f"Synonym expansion: {len(variation['transformations'])} substitutions",
                            transformations=variation["transformations"],
                            trace_id=optimization_id
                        ))
            
            # 2. Query refinement
            if include_refinements:
                refinement_variations = self.query_refiner.refine_query(query, max_variations)
                query_refinements = [asdict(var) for var in refinement_variations]
                
                for variation in refinement_variations:
                    if variation.query != query:  # Skip original
                        optimized_queries.append(OptimizedQuery(
                            query=variation.query,
                            confidence=variation.confidence,
                            optimization_type=variation.refinement_type,
                            description=variation.description,
                            transformations=variation.transformations,
                            trace_id=optimization_id
                        ))
            
            # 3. Combined optimizations (synonym + refinement)
            combined_queries = self._generate_combined_optimizations(query, max_variations // 2)
            for combined_query in combined_queries:
                optimized_queries.append(OptimizedQuery(
                    query=combined_query["query"],
                    confidence=combined_query["confidence"],
                    optimization_type="combined",
                    description=combined_query["description"],
                    transformations=combined_query["transformations"],
                    trace_id=optimization_id
                ))
            
            # Filter by confidence and limit results
            filtered_queries = [q for q in optimized_queries if q.confidence >= min_confidence]
            filtered_queries.sort(key=lambda x: x.confidence, reverse=True)
            final_queries = filtered_queries[:max_variations]
            
            # Add original query if not present
            if not any(q.query == query for q in final_queries):
                final_queries.insert(0, OptimizedQuery(
                    query=query,
                    confidence=1.0,
                    optimization_type="original",
                    description="Original query",
                    transformations=[],
                    trace_id=optimization_id
                ))
            
            # Create optimization trace
            if self.enable_tracing:
                execution_time = time.time() - start_time
                trace = self._create_optimization_trace(
                    optimization_id, query, synonym_expansions, query_refinements,
                    final_queries, execution_time
                )
                self._optimization_traces[optimization_id] = trace
            
            return final_queries
        
        except Exception as e:
            # Return original query on error
            return [OptimizedQuery(
                query=query,
                confidence=1.0,
                optimization_type="original",
                description=f"Optimization failed: {str(e)}",
                transformations=[],
                trace_id=optimization_id
            )]
    
    def _calculate_synonym_confidence(self, variation: Dict) -> float:
        """Calculate confidence score for synonym-based variations."""
        if not variation["transformations"]:
            return 1.0
        
        total_confidence = 0
        for transform in variation["transformations"]:
            if transform["type"] == "synonym_substitution":
                total_confidence += transform["confidence"]
        
        return min(0.95, total_confidence / len(variation["transformations"]))
    
    def _generate_combined_optimizations(self, query: str, max_variations: int) -> List[Dict]:
        """Generate optimizations that combine synonym expansion with refinements."""
        combined = []
        
        # Get top synonym variations
        synonym_variations = self.synonym_expander.generate_synonym_queries(query, 3)
        
        # Apply refinements to synonym variations
        for syn_var in synonym_variations[1:]:  # Skip original
            if len(combined) >= max_variations:
                break
                
            # Apply policy contextualization to synonym variation
            policy_context = f"{syn_var['query']} AND (policy OR framework OR standard)"
            combined.append({
                "query": policy_context,
                "confidence": self._calculate_synonym_confidence(syn_var) * 0.8,
                "description": f"Synonym + policy context: {len(syn_var['transformations'])} substitutions",
                "transformations": syn_var["transformations"] + [{
                    "type": "policy_context_addition",
                    "added_terms": ["policy", "framework", "standard"],
                    "operator": "AND_OR"
                }]
            })
            
            # Apply DNP contextualization to synonym variation
            dnp_context = f"{syn_var['query']} AND (DNP OR doctoral OR advanced practice)"
            combined.append({
                "query": dnp_context,
                "confidence": self._calculate_synonym_confidence(syn_var) * 0.85,
                "description": f"Synonym + DNP context: {len(syn_var['transformations'])} substitutions",
                "transformations": syn_var["transformations"] + [{
                    "type": "dnp_context_addition",
                    "added_terms": ["DNP", "doctoral", "advanced practice"],
                    "operator": "AND_OR"
                }]
            })
        
        return combined[:max_variations]
    
    def _create_optimization_trace(self, 
                                 optimization_id: str,
                                 original_query: str,
                                 synonym_expansions: Dict,
                                 query_refinements: List[Dict],
                                 final_queries: List[OptimizedQuery],
                                 execution_time: float) -> OptimizationTrace:
        """Create detailed optimization trace for transparency."""
        
        # Convert synonym matches to serializable format
        serializable_synonyms = {}
        for term, matches in synonym_expansions.items():
            serializable_synonyms[term] = [
                {
                    "synonym": match.synonym,
                    "confidence": match.confidence,
                    "source": match.source
                } for match in matches
            ]
        
        # Calculate statistics
        stats = {
            "total_variations_generated": len(final_queries),
            "synonym_terms_expanded": len(synonym_expansions),
            "refinement_types": len(set(q.optimization_type for q in final_queries)),
            "avg_confidence": sum(q.confidence for q in final_queries) / len(final_queries) if final_queries else 0,
            "transformation_count": sum(len(q.transformations) for q in final_queries)
        }
        
        return OptimizationTrace(
            optimization_id=optimization_id,
            original_query=original_query,
            timestamp=time.time(),
            synonym_expansions=serializable_synonyms,
            query_refinements=query_refinements,
            final_queries=[q.query for q in final_queries],
            optimization_stats=stats,
            execution_time=execution_time
        )
    
    def get_optimization_trace(self, trace_id: str) -> Optional[OptimizationTrace]:
        """Get optimization trace by ID."""
        return self._optimization_traces.get(trace_id)
    
    def get_optimization_statistics(self, query: str) -> Dict:
        """Get detailed statistics about potential optimizations for a query."""
        synonym_stats = self.synonym_expander.get_expansion_statistics(query)
        query_structure = self.query_refiner.analyze_query_structure(query)
        domain_context = self.domain_vocabulary.get_domain_context(query)
        
        return {
            "synonym_expansion": synonym_stats,
            "query_structure": query_structure,
            "domain_context": domain_context,
            "optimization_potential": {
                "synonym_expandable": synonym_stats["expandable_terms"] > 0,
                "refinement_suitable": query_structure["key_concepts"] > 1,
                "domain_relevant": any(len(v) > 0 for v in domain_context.values()),
                "complexity_level": query_structure["complexity"]
            }
        }
    
    def clear_traces(self, older_than_hours: int = 24):
        """Clear optimization traces older than specified hours."""
        cutoff_time = time.time() - (older_than_hours * 3600)
        
        to_remove = [
            trace_id for trace_id, trace in self._optimization_traces.items()
            if trace.timestamp < cutoff_time
        ]
        
        for trace_id in to_remove:
            del self._optimization_traces[trace_id]
        
        return len(to_remove)