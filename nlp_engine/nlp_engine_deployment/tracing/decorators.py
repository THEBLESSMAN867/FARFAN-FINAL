import functools
from typing import Optional, Dict, Any, Callable
from .trace_manager import TraceManager, TraceEventType


def trace_method(event_type: TraceEventType, metadata_func: Optional[Callable] = None):
    """Decorator to automatically trace method execution."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            trace_manager = TraceManager()
            
            # Extract metadata if function provided
            metadata = {}
            if metadata_func:
                try:
                    metadata = metadata_func(*args, **kwargs)
                except Exception:
                    pass  # Continue without metadata if extraction fails
            
            # Get parent trace if available
            parent_trace_id = trace_manager.get_current_trace_id()
            
            with trace_manager.trace_context(event_type, parent_trace_id, metadata) as trace_id:
                result = func(*args, **kwargs)
                return result
        return wrapper
    return decorator


def trace_pipeline_stage(stage_name: str, extract_metadata: bool = True):
    """Decorator specifically for pipeline stage methods."""
    event_type_map = {
        "document_ingestion": TraceEventType.DOCUMENT_INGESTION,
        "chunk_extraction": TraceEventType.CHUNK_EXTRACTION,
        "embedding_generation": TraceEventType.EMBEDDING_GENERATION,
        "evidence_retrieval": TraceEventType.EVIDENCE_RETRIEVAL,
        "scoring_calculation": TraceEventType.SCORING_CALCULATION,
        "report_compilation": TraceEventType.REPORT_COMPILATION
    }
    
    event_type = event_type_map.get(stage_name, TraceEventType.DOCUMENT_INGESTION)
    
    def metadata_extractor(*args, **kwargs):
        if not extract_metadata:
            return {}
        
        metadata = {"stage": stage_name}
        
        # Try to extract common parameter names
        if 'document_path' in kwargs:
            metadata['document_path'] = kwargs['document_path']
        if 'chunk_size' in kwargs:
            metadata['chunk_size'] = kwargs['chunk_size']
        if 'model_name' in kwargs:
            metadata['model_name'] = kwargs['model_name']
        if 'query' in kwargs:
            metadata['query'] = str(kwargs['query'])[:100]  # Truncate long queries
        
        return metadata
    
    return trace_method(event_type, metadata_extractor)