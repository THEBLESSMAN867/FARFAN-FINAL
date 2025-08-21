"""
Comprehensive traceability system for NLP engine.
Creates and maintains complete audit trail from document ingestion through final scoring.
"""

import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Union
from dataclasses import dataclass, asdict
from enum import Enum
import hashlib
import pickle
import sqlite3
from pathlib import Path


class NodeType(Enum):
    """Types of nodes in the provenance chain."""
    DOCUMENT_INGESTION = "document_ingestion"
    DOCUMENT_CHUNK = "document_chunk"
    EMBEDDING_GENERATION = "embedding_generation"
    RETRIEVAL_OPERATION = "retrieval_operation"
    SCORING_COMPUTATION = "scoring_computation"
    AGGREGATION_STEP = "aggregation_step"
    FINAL_RESULT = "final_result"


@dataclass
class ProcessingMetadata:
    """Metadata for processing steps."""
    step_name: str
    parameters: Dict[str, Any]
    execution_time_ms: float
    memory_usage_mb: Optional[float] = None
    model_version: Optional[str] = None
    algorithm_config: Optional[Dict[str, Any]] = None


@dataclass
class LineageNode:
    """Node in the provenance chain representing a single processing step."""
    node_id: str
    node_type: NodeType
    timestamp: datetime
    content: Union[str, Dict[str, Any], List[Any]]
    content_hash: str
    parent_ids: List[str]
    child_ids: List[str]
    metadata: ProcessingMetadata
    source_document_id: Optional[str] = None
    chunk_index: Optional[int] = None
    
    def __post_init__(self):
        """Generate content hash if not provided."""
        if not self.content_hash:
            self.content_hash = self._generate_content_hash()
    
    def _generate_content_hash(self) -> str:
        """Generate SHA-256 hash of content."""
        content_str = json.dumps(self.content, sort_keys=True, default=str)
        return hashlib.sha256(content_str.encode()).hexdigest()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        data['node_type'] = self.node_type.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LineageNode':
        """Create from dictionary."""
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        data['node_type'] = NodeType(data['node_type'])
        metadata_dict = data['metadata']
        data['metadata'] = ProcessingMetadata(**metadata_dict)
        return cls(**data)


@dataclass
class ProvenanceChain:
    """Complete provenance chain for a processing pipeline."""
    chain_id: str
    root_document_id: str
    final_result_id: str
    nodes: Dict[str, LineageNode]
    edges: List[tuple[str, str]]  # (parent_id, child_id)
    created_at: datetime
    updated_at: datetime
    
    def add_node(self, node: LineageNode) -> None:
        """Add node to the provenance chain."""
        self.nodes[node.node_id] = node
        self.updated_at = datetime.now()
        
        # Add edges for parent-child relationships
        for parent_id in node.parent_ids:
            self.edges.append((parent_id, node.node_id))
            if parent_id in self.nodes:
                self.nodes[parent_id].child_ids.append(node.node_id)
    
    def get_lineage_to_source(self, node_id: str) -> List[LineageNode]:
        """Get complete lineage from node back to source document."""
        lineage = []
        visited = set()
        
        def traverse(current_id: str):
            if current_id in visited or current_id not in self.nodes:
                return
            
            visited.add(current_id)
            node = self.nodes[current_id]
            lineage.append(node)
            
            for parent_id in node.parent_ids:
                traverse(parent_id)
        
        traverse(node_id)
        return sorted(lineage, key=lambda x: x.timestamp)
    
    def get_descendants(self, node_id: str) -> List[LineageNode]:
        """Get all descendants of a node."""
        descendants = []
        visited = set()
        
        def traverse(current_id: str):
            if current_id in visited or current_id not in self.nodes:
                return
            
            visited.add(current_id)
            if current_id != node_id:  # Don't include the starting node
                descendants.append(self.nodes[current_id])
            
            for child_id in self.nodes[current_id].child_ids:
                traverse(child_id)
        
        traverse(node_id)
        return sorted(descendants, key=lambda x: x.timestamp)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'chain_id': self.chain_id,
            'root_document_id': self.root_document_id,
            'final_result_id': self.final_result_id,
            'nodes': {k: v.to_dict() for k, v in self.nodes.items()},
            'edges': self.edges,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProvenanceChain':
        """Create from dictionary."""
        nodes = {k: LineageNode.from_dict(v) for k, v in data['nodes'].items()}
        return cls(
            chain_id=data['chain_id'],
            root_document_id=data['root_document_id'],
            final_result_id=data['final_result_id'],
            nodes=nodes,
            edges=data['edges'],
            created_at=datetime.fromisoformat(data['created_at']),
            updated_at=datetime.fromisoformat(data['updated_at'])
        )


class TraceabilityStore:
    """Persistent storage for traceability data."""
    
    def __init__(self, db_path: str = "traceability.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database with required tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS provenance_chains (
                chain_id TEXT PRIMARY KEY,
                root_document_id TEXT,
                final_result_id TEXT,
                data TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lineage_nodes (
                node_id TEXT PRIMARY KEY,
                chain_id TEXT,
                node_type TEXT,
                content_hash TEXT,
                source_document_id TEXT,
                data TEXT,
                timestamp TEXT,
                FOREIGN KEY (chain_id) REFERENCES provenance_chains (chain_id)
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_nodes_chain_id ON lineage_nodes(chain_id)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_nodes_source_doc ON lineage_nodes(source_document_id)
        ''')
        
        conn.commit()
        conn.close()
    
    def store_provenance_chain(self, chain: ProvenanceChain) -> None:
        """Store provenance chain in database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Store chain
        cursor.execute('''
            INSERT OR REPLACE INTO provenance_chains 
            (chain_id, root_document_id, final_result_id, data, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            chain.chain_id,
            chain.root_document_id,
            chain.final_result_id,
            json.dumps(chain.to_dict()),
            chain.created_at.isoformat(),
            chain.updated_at.isoformat()
        ))
        
        # Store nodes
        for node in chain.nodes.values():
            cursor.execute('''
                INSERT OR REPLACE INTO lineage_nodes 
                (node_id, chain_id, node_type, content_hash, source_document_id, data, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                node.node_id,
                chain.chain_id,
                node.node_type.value,
                node.content_hash,
                node.source_document_id,
                json.dumps(node.to_dict()),
                node.timestamp.isoformat()
            ))
        
        conn.commit()
        conn.close()
    
    def load_provenance_chain(self, chain_id: str) -> Optional[ProvenanceChain]:
        """Load provenance chain from database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT data FROM provenance_chains WHERE chain_id = ?', (chain_id,))
        result = cursor.fetchone()
        
        conn.close()
        
        if result:
            return ProvenanceChain.from_dict(json.loads(result[0]))
        return None
    
    def get_chains_for_document(self, document_id: str) -> List[str]:
        """Get all chain IDs for a source document."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT DISTINCT chain_id FROM lineage_nodes 
            WHERE source_document_id = ?
        ''', (document_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        return [r[0] for r in results]


class TraceabilityManager:
    """Main manager for traceability system."""
    
    def __init__(self, store_path: str = "traceability.db"):
        self.store = TraceabilityStore(store_path)
        self.active_chains: Dict[str, ProvenanceChain] = {}
    
    def start_provenance_chain(self, document_id: str) -> str:
        """Start new provenance chain for document processing."""
        chain_id = str(uuid.uuid4())
        now = datetime.now()
        
        chain = ProvenanceChain(
            chain_id=chain_id,
            root_document_id=document_id,
            final_result_id="",  # Will be set when final result is added
            nodes={},
            edges=[],
            created_at=now,
            updated_at=now
        )
        
        self.active_chains[chain_id] = chain
        return chain_id
    
    def create_node(
        self,
        chain_id: str,
        node_type: NodeType,
        content: Union[str, Dict[str, Any], List[Any]],
        parent_ids: List[str],
        metadata: ProcessingMetadata,
        source_document_id: Optional[str] = None,
        chunk_index: Optional[int] = None
    ) -> str:
        """Create new lineage node in provenance chain."""
        if chain_id not in self.active_chains:
            raise ValueError(f"Chain {chain_id} not found")
        
        node_id = str(uuid.uuid4())
        node = LineageNode(
            node_id=node_id,
            node_type=node_type,
            timestamp=datetime.now(),
            content=content,
            content_hash="",  # Will be generated in __post_init__
            parent_ids=parent_ids,
            child_ids=[],
            metadata=metadata,
            source_document_id=source_document_id,
            chunk_index=chunk_index
        )
        
        chain = self.active_chains[chain_id]
        chain.add_node(node)
        
        # Update final result ID if this is a final result
        if node_type == NodeType.FINAL_RESULT:
            chain.final_result_id = node_id
        
        return node_id
    
    def finalize_chain(self, chain_id: str) -> None:
        """Finalize and persist provenance chain."""
        if chain_id not in self.active_chains:
            raise ValueError(f"Chain {chain_id} not found")
        
        chain = self.active_chains[chain_id]
        self.store.store_provenance_chain(chain)
        del self.active_chains[chain_id]
    
    def get_chain(self, chain_id: str) -> Optional[ProvenanceChain]:
        """Get provenance chain (from active or stored)."""
        if chain_id in self.active_chains:
            return self.active_chains[chain_id]
        return self.store.load_provenance_chain(chain_id)
    
    def trace_to_source(self, chain_id: str, node_id: str) -> List[LineageNode]:
        """Trace node lineage back to source document."""
        chain = self.get_chain(chain_id)
        if not chain:
            raise ValueError(f"Chain {chain_id} not found")
        
        return chain.get_lineage_to_source(node_id)
    
    def get_evidence_for_result(self, chain_id: str, result_node_id: str) -> Dict[str, Any]:
        """Get all evidence that contributed to a final result."""
        chain = self.get_chain(chain_id)
        if not chain:
            raise ValueError(f"Chain {chain_id} not found")
        
        lineage = chain.get_lineage_to_source(result_node_id)
        
        evidence = {
            'result_node': chain.nodes[result_node_id],
            'source_documents': [],
            'processing_steps': [],
            'evidence_chunks': []
        }
        
        for node in lineage:
            if node.node_type == NodeType.DOCUMENT_INGESTION:
                evidence['source_documents'].append(node)
            elif node.node_type == NodeType.DOCUMENT_CHUNK:
                evidence['evidence_chunks'].append(node)
            else:
                evidence['processing_steps'].append(node)
        
        return evidence
    
    def audit_score_calculation(self, chain_id: str, score_node_id: str) -> Dict[str, Any]:
        """Provide complete audit trail for a score calculation."""
        chain = self.get_chain(chain_id)
        if not chain:
            raise ValueError(f"Chain {chain_id} not found")
        
        score_node = chain.nodes[score_node_id]
        lineage = chain.get_lineage_to_source(score_node_id)
        
        audit = {
            'score_details': {
                'node_id': score_node_id,
                'score_value': score_node.content,
                'computation_metadata': score_node.metadata,
                'timestamp': score_node.timestamp
            },
            'input_evidence': [],
            'processing_chain': [],
            'source_attribution': {}
        }
        
        # Group by source document
        source_docs = {}
        for node in lineage:
            if node.source_document_id:
                if node.source_document_id not in source_docs:
                    source_docs[node.source_document_id] = []
                source_docs[node.source_document_id].append(node)
            
            if node.node_type in [NodeType.DOCUMENT_CHUNK, NodeType.EMBEDDING_GENERATION, NodeType.RETRIEVAL_OPERATION]:
                audit['input_evidence'].append({
                    'node_id': node.node_id,
                    'type': node.node_type.value,
                    'content_hash': node.content_hash,
                    'timestamp': node.timestamp,
                    'chunk_index': node.chunk_index
                })
            
            audit['processing_chain'].append({
                'node_id': node.node_id,
                'type': node.node_type.value,
                'step_name': node.metadata.step_name,
                'parameters': node.metadata.parameters,
                'execution_time_ms': node.metadata.execution_time_ms
            })
        
        audit['source_attribution'] = {
            doc_id: len(nodes) for doc_id, nodes in source_docs.items()
        }
        
        return audit