"""Integration layer for the query optimization module with search engines."""

from typing import List, Dict, Optional, Any, Callable
import time
import logging
from dataclasses import dataclass, asdict
from whoosh.index import create_index, open_dir
from whoosh.fields import Schema, TEXT, ID, NUMERIC, DATETIME
from whoosh.qparser import QueryParser, MultifieldParser
from whoosh.query import Query
import os
from .query_optimizer import QueryOptimizer, OptimizedQuery


@dataclass
class SearchResult:
    """Represents a search result with metadata."""
    document_id: str
    title: str
    content: str
    score: float
    query_used: str
    optimization_type: str
    metadata: Dict[str, Any]


@dataclass
class SearchSession:
    """Tracks a complete search session with optimization."""
    session_id: str
    original_query: str
    optimized_queries: List[str]
    results: List[SearchResult]
    optimization_trace_id: str
    timestamp: float
    total_results: int
    search_time: float


class SearchPipeline:
    """Integrated search pipeline with query optimization."""
    
    def __init__(self, 
                 query_optimizer: Optional[QueryOptimizer] = None,
                 search_engine=None,
                 index_path: str = "search_index",
                 enable_result_deduplication: bool = True,
                 max_results_per_query: int = 20):
        """
        Initialize the search pipeline.
        
        Args:
            query_optimizer: Query optimizer instance
            search_engine: Custom search engine (if None, uses Whoosh)
            index_path: Path to search index
            enable_result_deduplication: Whether to remove duplicate results
            max_results_per_query: Maximum results to retrieve per optimized query
        """
        self.query_optimizer = query_optimizer or QueryOptimizer()
        self.search_engine = search_engine
        self.index_path = index_path
        self.enable_deduplication = enable_result_deduplication
        self.max_results_per_query = max_results_per_query
        
        # Initialize logging
        self.logger = logging.getLogger(__name__)
        
        # Search index schema for policy/DNP documents
        self.schema = Schema(
            id=ID(stored=True, unique=True),
            title=TEXT(stored=True),
            content=TEXT(stored=True),
            abstract=TEXT(stored=True),
            authors=TEXT(stored=True),
            publication_year=NUMERIC(stored=True),
            document_type=TEXT(stored=True),
            policy_area=TEXT(stored=True),
            dnp_competency=TEXT(stored=True),
            evaluation_criteria=TEXT(stored=True),
            timestamp=DATETIME(stored=True)
        )
        
        # Initialize or load search index
        self._initialize_search_index()
        
        # Result cache and session tracking
        self._search_sessions: Dict[str, SearchSession] = {}
    
    def _initialize_search_index(self):
        """Initialize or load the search index."""
        try:
            if os.path.exists(self.index_path):
                self.index = open_dir(self.index_path)
                self.logger.info(f"Loaded existing search index from {self.index_path}")
            else:
                os.makedirs(self.index_path, exist_ok=True)
                self.index = create_index(self.schema, self.index_path)
                self.logger.info(f"Created new search index at {self.index_path}")
        except Exception as e:
            self.logger.error(f"Failed to initialize search index: {e}")
            self.index = None
    
    def search(self, 
               query: str,
               max_total_results: int = 50,
               optimize_query: bool = True,
               search_fields: Optional[List[str]] = None,
               filters: Optional[Dict[str, Any]] = None) -> SearchSession:
        """
        Perform optimized search with query enhancement.
        
        Args:
            query: Original search query
            max_total_results: Maximum total results to return
            optimize_query: Whether to apply query optimization
            search_fields: Fields to search in (default: all text fields)
            filters: Additional search filters
            
        Returns:
            SearchSession with results and optimization metadata
        """
        session_id = f"search_{int(time.time() * 1000)}"
        start_time = time.time()
        
        try:
            all_results = []
            optimized_queries = []
            optimization_trace_id = None
            
            if optimize_query:
                # Optimize the query
                optimized_query_objects = self.query_optimizer.optimize_query(
                    query, 
                    max_variations=8,
                    min_confidence=0.6
                )
                
                if optimized_query_objects:
                    optimization_trace_id = optimized_query_objects[0].trace_id
                    optimized_queries = [oq.query for oq in optimized_query_objects]
                    
                    # Search with each optimized query
                    for opt_query_obj in optimized_query_objects:
                        query_results = self._execute_single_search(
                            opt_query_obj.query,
                            opt_query_obj.optimization_type,
                            search_fields,
                            filters,
                            min(self.max_results_per_query, max_total_results - len(all_results))
                        )
                        all_results.extend(query_results)
                        
                        if len(all_results) >= max_total_results:
                            break
                else:
                    # Fallback to original query
                    optimized_queries = [query]
                    all_results = self._execute_single_search(query, "original", search_fields, filters, max_total_results)
            else:
                # Search with original query only
                optimized_queries = [query]
                all_results = self._execute_single_search(query, "original", search_fields, filters, max_total_results)
            
            # Remove duplicates if enabled
            if self.enable_deduplication:
                all_results = self._deduplicate_results(all_results)
            
            # Limit final results
            final_results = all_results[:max_total_results]
            
            # Create search session
            search_time = time.time() - start_time
            session = SearchSession(
                session_id=session_id,
                original_query=query,
                optimized_queries=optimized_queries,
                results=final_results,
                optimization_trace_id=optimization_trace_id or "",
                timestamp=start_time,
                total_results=len(final_results),
                search_time=search_time
            )
            
            self._search_sessions[session_id] = session
            
            self.logger.info(f"Search completed: {len(final_results)} results in {search_time:.2f}s")
            return session
        
        except Exception as e:
            self.logger.error(f"Search failed: {e}")
            # Return empty session on error
            return SearchSession(
                session_id=session_id,
                original_query=query,
                optimized_queries=[query],
                results=[],
                optimization_trace_id="",
                timestamp=start_time,
                total_results=0,
                search_time=time.time() - start_time
            )
    
    def _execute_single_search(self, 
                              query: str,
                              optimization_type: str,
                              search_fields: Optional[List[str]] = None,
                              filters: Optional[Dict[str, Any]] = None,
                              max_results: int = 20) -> List[SearchResult]:
        """Execute a single search query."""
        if not self.index:
            return []
        
        try:
            with self.index.searcher() as searcher:
                # Set up search fields
                if search_fields is None:
                    search_fields = ["title", "content", "abstract"]
                
                # Create query parser
                if len(search_fields) == 1:
                    parser = QueryParser(search_fields[0], self.index.schema)
                else:
                    parser = MultifieldParser(search_fields, self.index.schema)
                
                # Parse query
                parsed_query = parser.parse(query)
                
                # Apply filters if provided
                if filters:
                    for field, value in filters.items():
                        if field in self.index.schema:
                            filter_query = QueryParser(field, self.index.schema).parse(str(value))
                            parsed_query = parsed_query & filter_query
                
                # Execute search
                results = searcher.search(parsed_query, limit=max_results)
                
                # Convert to SearchResult objects
                search_results = []
                for hit in results:
                    search_results.append(SearchResult(
                        document_id=hit.get("id", ""),
                        title=hit.get("title", ""),
                        content=hit.get("content", "")[:500],  # Truncate content
                        score=hit.score,
                        query_used=query,
                        optimization_type=optimization_type,
                        metadata={
                            "authors": hit.get("authors", ""),
                            "publication_year": hit.get("publication_year", ""),
                            "document_type": hit.get("document_type", ""),
                            "policy_area": hit.get("policy_area", ""),
                            "dnp_competency": hit.get("dnp_competency", ""),
                            "evaluation_criteria": hit.get("evaluation_criteria", "")
                        }
                    ))
                
                return search_results
        
        except Exception as e:
            self.logger.error(f"Single search execution failed: {e}")
            return []
    
    def _deduplicate_results(self, results: List[SearchResult]) -> List[SearchResult]:
        """Remove duplicate results based on document ID and title similarity."""
        seen_ids = set()
        seen_titles = set()
        deduplicated = []
        
        for result in sorted(results, key=lambda x: x.score, reverse=True):
            # Skip if exact document ID match
            if result.document_id and result.document_id in seen_ids:
                continue
            
            # Skip if very similar title (simple similarity check)
            title_key = result.title.lower().strip()[:100]  # First 100 chars
            if title_key and title_key in seen_titles:
                continue
            
            # Add to deduplicated results
            deduplicated.append(result)
            
            if result.document_id:
                seen_ids.add(result.document_id)
            if title_key:
                seen_titles.add(title_key)
        
        return deduplicated
    
    def add_documents(self, documents: List[Dict[str, Any]]):
        """Add documents to the search index."""
        if not self.index:
            return
        
        try:
            with self.index.writer() as writer:
                for doc in documents:
                    writer.add_document(**doc)
                
            self.logger.info(f"Added {len(documents)} documents to search index")
        
        except Exception as e:
            self.logger.error(f"Failed to add documents: {e}")
    
    def get_search_session(self, session_id: str) -> Optional[SearchSession]:
        """Get search session by ID."""
        return self._search_sessions.get(session_id)
    
    def get_optimization_trace(self, session_id: str) -> Optional[Dict]:
        """Get optimization trace for a search session."""
        session = self.get_search_session(session_id)
        if session and session.optimization_trace_id:
            trace = self.query_optimizer.get_optimization_trace(session.optimization_trace_id)
            return asdict(trace) if trace else None
        return None
    
    def analyze_search_effectiveness(self, session_id: str) -> Dict[str, Any]:
        """Analyze the effectiveness of query optimization for a search session."""
        session = self.get_search_session(session_id)
        if not session:
            return {}
        
        # Group results by optimization type
        result_groups = {}
        for result in session.results:
            opt_type = result.optimization_type
            if opt_type not in result_groups:
                result_groups[opt_type] = []
            result_groups[opt_type].append(result)
        
        # Calculate metrics
        analysis = {
            "total_queries_executed": len(session.optimized_queries),
            "total_results_found": session.total_results,
            "search_time": session.search_time,
            "results_by_optimization_type": {},
            "avg_score_by_type": {},
            "optimization_effectiveness": {}
        }
        
        for opt_type, results in result_groups.items():
            analysis["results_by_optimization_type"][opt_type] = len(results)
            analysis["avg_score_by_type"][opt_type] = (
                sum(r.score for r in results) / len(results) if results else 0
            )
        
        # Calculate optimization effectiveness
        original_results = result_groups.get("original", [])
        optimized_results = [r for r in session.results if r.optimization_type != "original"]
        
        analysis["optimization_effectiveness"] = {
            "baseline_results": len(original_results),
            "additional_results": len(optimized_results),
            "improvement_ratio": len(optimized_results) / max(1, len(original_results)),
            "unique_results_found": session.total_results - len(original_results)
        }
        
        return analysis
    
    def clear_sessions(self, older_than_hours: int = 24):
        """Clear search sessions older than specified hours."""
        cutoff_time = time.time() - (older_than_hours * 3600)
        
        to_remove = [
            session_id for session_id, session in self._search_sessions.items()
            if session.timestamp < cutoff_time
        ]
        
        for session_id in to_remove:
            del self._search_sessions[session_id]
        
        return len(to_remove)