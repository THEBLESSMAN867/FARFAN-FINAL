from typing import List, Dict, Any, Optional
from pathlib import Path
import hashlib
from farfan.microservices.tracing import TraceManager, TraceEventType
from tracing.decorators import trace_pipeline_stage


class DocumentProcessor:
    def __init__(self):
        self.trace_manager = TraceManager()
    
    @trace_pipeline_stage("document_ingestion")
    def ingest_document(self, document_path: str) -> Dict[str, Any]:
        """Ingest a document and create initial trace lineage."""
        path = Path(document_path)
        
        if not path.exists():
            raise FileNotFoundError(f"Document not found: {document_path}")
        
        # Read document content
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Create document hash for tracking
        doc_hash = hashlib.md5(content.encode()).hexdigest()
        
        # Get current trace ID and create lineage
        trace_id = self.trace_manager.get_current_trace_id()
        if trace_id:
            self.trace_manager.create_lineage(
                trace_id=trace_id,
                source_document=str(path.absolute()),
                document_section="full_document"
            )
        
        return {
            "document_id": doc_hash,
            "path": str(path.absolute()),
            "content": content,
            "size_bytes": len(content.encode()),
            "trace_id": trace_id
        }
    
    @trace_pipeline_stage("document_ingestion")
    def ingest_document_sections(self, document_path: str, sections: List[str]) -> List[Dict[str, Any]]:
        """Ingest specific sections of a document with separate lineage tracking."""
        path = Path(document_path)
        
        if not path.exists():
            raise FileNotFoundError(f"Document not found: {document_path}")
        
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        results = []
        for section in sections:
            # Create separate trace for each section
            parent_trace_id = self.trace_manager.get_current_trace_id()
            
            with self.trace_manager.trace_context(
                TraceEventType.DOCUMENT_INGESTION,
                parent_trace_id,
                {"section": section, "document_path": document_path}
            ) as section_trace_id:
                
                # Extract section content (simplified - assumes sections are marked)
                section_content = self._extract_section_content(content, section)
                section_hash = hashlib.md5(section_content.encode()).hexdigest()
                
                # Create lineage for this section
                self.trace_manager.create_lineage(
                    trace_id=section_trace_id,
                    source_document=str(path.absolute()),
                    document_section=section
                )
                
                results.append({
                    "document_id": section_hash,
                    "path": str(path.absolute()),
                    "section": section,
                    "content": section_content,
                    "size_bytes": len(section_content.encode()),
                    "trace_id": section_trace_id
                })
        
        return results
    
    def _extract_section_content(self, content: str, section: str) -> str:
        """Extract content for a specific section (simplified implementation)."""
        # This is a simplified implementation - in reality, this would use
        # more sophisticated document parsing based on the document format
        lines = content.split('\n')
        section_lines = []
        in_section = False
        
        for line in lines:
            if section.lower() in line.lower():
                in_section = True
            elif in_section and line.strip() and any(keyword in line.lower() for keyword in ['section', 'chapter', 'part']):
                break
            
            if in_section:
                section_lines.append(line)
        
        return '\n'.join(section_lines) if section_lines else content[:1000]  # Fallback
    
    def get_document_metadata(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get metadata about an ingested document including trace information."""
        # This would typically query a document store
        # For now, return basic trace information
        return {
            "document_id": document_id,
            "processing_traces": []  # Would be populated from trace manager
        }