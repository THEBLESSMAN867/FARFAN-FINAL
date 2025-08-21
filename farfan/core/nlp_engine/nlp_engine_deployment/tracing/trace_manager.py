import uuid
import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import json
import threading
from contextlib import contextmanager


class TraceEventType(Enum):
    DOCUMENT_INGESTION = "document_ingestion"
    CHUNK_EXTRACTION = "chunk_extraction"  
    EMBEDDING_GENERATION = "embedding_generation"
    EVIDENCE_RETRIEVAL = "evidence_retrieval"
    SCORING_CALCULATION = "scoring_calculation"
    REPORT_COMPILATION = "report_compilation"


@dataclass
class TraceEvent:
    trace_id: str
    parent_trace_id: Optional[str]
    event_type: TraceEventType
    timestamp: datetime.datetime
    duration_ms: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    status: str = "success"  # success, error, in_progress
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "parent_trace_id": self.parent_trace_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "duration_ms": self.duration_ms,
            "metadata": self.metadata,
            "status": self.status,
            "error_message": self.error_message
        }


@dataclass
class DataLineage:
    trace_id: str
    source_document: str
    document_section: str
    chunk_ids: List[str] = field(default_factory=list)
    embedding_ids: List[str] = field(default_factory=list)
    evidence_ids: List[str] = field(default_factory=list)
    score_ids: List[str] = field(default_factory=list)
    final_report_id: Optional[str] = None


class TraceManager:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(TraceManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized'):
            return
        self._initialized = True
        self._events: Dict[str, TraceEvent] = {}
        self._lineage: Dict[str, DataLineage] = {}
        self._parent_child_map: Dict[str, List[str]] = {}
        self._current_trace_stack: List[str] = []
        self._lock = threading.RLock()
    
    def generate_trace_id(self) -> str:
        """Generate a unique trace identifier."""
        return str(uuid.uuid4())
    
    def start_trace(self, event_type: TraceEventType, parent_trace_id: Optional[str] = None, 
                   metadata: Optional[Dict[str, Any]] = None) -> str:
        """Start a new trace event and return its trace ID."""
        trace_id = self.generate_trace_id()
        
        with self._lock:
            event = TraceEvent(
                trace_id=trace_id,
                parent_trace_id=parent_trace_id,
                event_type=event_type,
                timestamp=datetime.datetime.utcnow(),
                metadata=metadata or {},
                status="in_progress"
            )
            
            self._events[trace_id] = event
            
            # Update parent-child relationships
            if parent_trace_id:
                if parent_trace_id not in self._parent_child_map:
                    self._parent_child_map[parent_trace_id] = []
                self._parent_child_map[parent_trace_id].append(trace_id)
            
            self._current_trace_stack.append(trace_id)
            
        return trace_id
    
    def end_trace(self, trace_id: str, status: str = "success", 
                  error_message: Optional[str] = None, 
                  additional_metadata: Optional[Dict[str, Any]] = None):
        """Complete a trace event with final status and timing."""
        with self._lock:
            if trace_id not in self._events:
                raise ValueError(f"Trace ID {trace_id} not found")
            
            event = self._events[trace_id]
            end_time = datetime.datetime.utcnow()
            event.duration_ms = (end_time - event.timestamp).total_seconds() * 1000
            event.status = status
            event.error_message = error_message
            
            if additional_metadata:
                event.metadata.update(additional_metadata)
            
            # Remove from current trace stack if present
            if trace_id in self._current_trace_stack:
                self._current_trace_stack.remove(trace_id)
    
    @contextmanager
    def trace_context(self, event_type: TraceEventType, parent_trace_id: Optional[str] = None,
                     metadata: Optional[Dict[str, Any]] = None):
        """Context manager for automatic trace lifecycle management."""
        trace_id = self.start_trace(event_type, parent_trace_id, metadata)
        try:
            yield trace_id
            self.end_trace(trace_id, "success")
        except Exception as e:
            self.end_trace(trace_id, "error", str(e))
            raise
    
    def get_current_trace_id(self) -> Optional[str]:
        """Get the current active trace ID."""
        with self._lock:
            return self._current_trace_stack[-1] if self._current_trace_stack else None
    
    def create_lineage(self, trace_id: str, source_document: str, document_section: str) -> str:
        """Create a new data lineage record."""
        with self._lock:
            lineage = DataLineage(
                trace_id=trace_id,
                source_document=source_document,
                document_section=document_section
            )
            self._lineage[trace_id] = lineage
            return trace_id
    
    def update_lineage(self, trace_id: str, **kwargs):
        """Update lineage with new processing stage information."""
        with self._lock:
            if trace_id not in self._lineage:
                raise ValueError(f"Lineage for trace ID {trace_id} not found")
            
            lineage = self._lineage[trace_id]
            for key, value in kwargs.items():
                if hasattr(lineage, key):
                    current_value = getattr(lineage, key)
                    if isinstance(current_value, list):
                        if isinstance(value, list):
                            current_value.extend(value)
                        else:
                            current_value.append(value)
                    else:
                        setattr(lineage, key, value)
    
    def get_lineage(self, trace_id: str) -> Optional[DataLineage]:
        """Retrieve lineage information for a trace ID."""
        with self._lock:
            return self._lineage.get(trace_id)
    
    def get_trace_tree(self, root_trace_id: str) -> Dict[str, Any]:
        """Get the complete trace tree starting from a root trace ID."""
        with self._lock:
            def build_tree(trace_id: str) -> Dict[str, Any]:
                if trace_id not in self._events:
                    return {}
                
                event = self._events[trace_id]
                tree = {
                    "event": event.to_dict(),
                    "children": []
                }
                
                if trace_id in self._parent_child_map:
                    for child_id in self._parent_child_map[trace_id]:
                        child_tree = build_tree(child_id)
                        if child_tree:
                            tree["children"].append(child_tree)
                
                return tree
            
            return build_tree(root_trace_id)
    
    def get_source_lineage(self, final_trace_id: str) -> List[Dict[str, Any]]:
        """Trace back from final result to all source documents and sections."""
        with self._lock:
            lineage_chain = []
            
            def trace_back(trace_id: str, visited: set):
                if trace_id in visited or trace_id not in self._events:
                    return
                
                visited.add(trace_id)
                event = self._events[trace_id]
                lineage = self._lineage.get(trace_id)
                
                lineage_info = {
                    "trace_id": trace_id,
                    "event_type": event.event_type.value,
                    "timestamp": event.timestamp.isoformat(),
                    "status": event.status,
                    "metadata": event.metadata
                }
                
                if lineage:
                    lineage_info.update({
                        "source_document": lineage.source_document,
                        "document_section": lineage.document_section,
                        "chunk_ids": lineage.chunk_ids,
                        "embedding_ids": lineage.embedding_ids,
                        "evidence_ids": lineage.evidence_ids,
                        "score_ids": lineage.score_ids,
                        "final_report_id": lineage.final_report_id
                    })
                
                lineage_chain.append(lineage_info)
                
                # Trace back to parent
                if event.parent_trace_id:
                    trace_back(event.parent_trace_id, visited)
            
            trace_back(final_trace_id, set())
            return lineage_chain
    
    def export_traces(self, format: str = "json") -> str:
        """Export all trace data in specified format."""
        with self._lock:
            data = {
                "events": [event.to_dict() for event in self._events.values()],
                "lineage": {tid: {
                    "trace_id": lineage.trace_id,
                    "source_document": lineage.source_document,
                    "document_section": lineage.document_section,
                    "chunk_ids": lineage.chunk_ids,
                    "embedding_ids": lineage.embedding_ids,
                    "evidence_ids": lineage.evidence_ids,
                    "score_ids": lineage.score_ids,
                    "final_report_id": lineage.final_report_id
                } for tid, lineage in self._lineage.items()},
                "parent_child_map": self._parent_child_map
            }
            
            if format.lower() == "json":
                return json.dumps(data, indent=2, default=str)
            else:
                raise ValueError(f"Unsupported export format: {format}")
    
    def clear_traces(self):
        """Clear all trace data (use with caution)."""
        with self._lock:
            self._events.clear()
            self._lineage.clear()
            self._parent_child_map.clear()
            self._current_trace_stack.clear()