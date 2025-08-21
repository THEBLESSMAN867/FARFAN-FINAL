"""
Evidence repository for storing and querying classified evidence objects.
Provides filtering and retrieval based on classification metadata.
"""

from typing import List, Set, Dict, Any, Optional, Union
import json
from datetime import datetime
from pathlib import Path

from ..models.evidence import (
    Evidence, EvidenceQuestion, ClassificationMetadata,
    EvidenceDimension, DecaloguePoint, DNPStandard
)


class EvidenceRepository:
    """
    Repository for managing evidence objects with classification-based querying.
    """
    
    def __init__(self, storage_path: Optional[str] = None):
        """Initialize repository with optional file storage path."""
        self.evidence_store: Dict[str, Evidence] = {}
        self.question_store: Dict[str, EvidenceQuestion] = {}
        self.storage_path = Path(storage_path) if storage_path else None
        
        # Create indexes for efficient querying
        self._dimension_index: Dict[EvidenceDimension, Set[str]] = {}
        self._question_index: Dict[str, Set[str]] = {}
        self._decalogue_index: Dict[DecaloguePoint, Set[str]] = {}
        self._dnp_index: Dict[DNPStandard, Set[str]] = {}
        
        self._initialize_indexes()
        
        if self.storage_path and self.storage_path.exists():
            self._load_from_storage()
    
    def _initialize_indexes(self):
        """Initialize empty indexes."""
        for dimension in EvidenceDimension:
            self._dimension_index[dimension] = set()
        for point in DecaloguePoint:
            self._decalogue_index[point] = set()
        for standard in DNPStandard:
            self._dnp_index[standard] = set()
    
    def add_evidence(self, evidence: Evidence) -> None:
        """Add evidence to repository and update indexes."""
        self.evidence_store[evidence.id] = evidence
        self._update_indexes(evidence)
        
        if self.storage_path:
            self._save_to_storage()
    
    def add_question(self, question: EvidenceQuestion) -> None:
        """Add question to repository."""
        self.question_store[question.id] = question
        
        if self.storage_path:
            self._save_to_storage()
    
    def get_evidence(self, evidence_id: str) -> Optional[Evidence]:
        """Retrieve evidence by ID."""
        return self.evidence_store.get(evidence_id)
    
    def get_question(self, question_id: str) -> Optional[EvidenceQuestion]:
        """Retrieve question by ID."""
        return self.question_store.get(question_id)
    
    def get_all_evidence(self) -> List[Evidence]:
        """Get all evidence objects."""
        return list(self.evidence_store.values())
    
    def get_all_questions(self) -> List[EvidenceQuestion]:
        """Get all question objects."""
        return list(self.question_store.values())
    
    def filter_by_dimension(self, dimension: EvidenceDimension) -> List[Evidence]:
        """Filter evidence by dimension."""
        evidence_ids = self._dimension_index.get(dimension, set())
        return [self.evidence_store[eid] for eid in evidence_ids if eid in self.evidence_store]
    
    def filter_by_question(self, question_id: str) -> List[Evidence]:
        """Filter evidence by question ID."""
        evidence_ids = self._question_index.get(question_id, set())
        return [self.evidence_store[eid] for eid in evidence_ids if eid in self.evidence_store]
    
    def filter_by_decalogue_point(self, point: DecaloguePoint) -> List[Evidence]:
        """Filter evidence by Decalogue point."""
        evidence_ids = self._decalogue_index.get(point, set())
        return [self.evidence_store[eid] for eid in evidence_ids if eid in self.evidence_store]
    
    def filter_by_dnp_standard(self, standard: DNPStandard) -> List[Evidence]:
        """Filter evidence by DNP standard."""
        evidence_ids = self._dnp_index.get(standard, set())
        return [self.evidence_store[eid] for eid in evidence_ids if eid in self.evidence_store]
    
    def filter_by_multiple_criteria(self, 
                                   dimensions: Optional[List[EvidenceDimension]] = None,
                                   questions: Optional[List[str]] = None,
                                   decalogue_points: Optional[List[DecaloguePoint]] = None,
                                   dnp_standards: Optional[List[DNPStandard]] = None,
                                   operator: str = 'AND') -> List[Evidence]:
        """
        Filter evidence by multiple criteria.
        
        Args:
            dimensions: List of dimensions to filter by
            questions: List of question IDs to filter by
            decalogue_points: List of Decalogue points to filter by
            dnp_standards: List of DNP standards to filter by
            operator: 'AND' (all criteria must match) or 'OR' (any criteria can match)
        
        Returns:
            List of evidence matching the criteria
        """
        result_sets = []
        
        if dimensions:
            dimension_sets = [self._dimension_index.get(dim, set()) for dim in dimensions]
            if operator == 'AND':
                dimension_result = set.intersection(*dimension_sets) if dimension_sets else set()
            else:  # OR
                dimension_result = set.union(*dimension_sets) if dimension_sets else set()
            result_sets.append(dimension_result)
        
        if questions:
            question_sets = [self._question_index.get(qid, set()) for qid in questions]
            if operator == 'AND':
                question_result = set.intersection(*question_sets) if question_sets else set()
            else:  # OR
                question_result = set.union(*question_sets) if question_sets else set()
            result_sets.append(question_result)
        
        if decalogue_points:
            decalogue_sets = [self._decalogue_index.get(point, set()) for point in decalogue_points]
            if operator == 'AND':
                decalogue_result = set.intersection(*decalogue_sets) if decalogue_sets else set()
            else:  # OR
                decalogue_result = set.union(*decalogue_sets) if decalogue_sets else set()
            result_sets.append(decalogue_result)
        
        if dnp_standards:
            dnp_sets = [self._dnp_index.get(standard, set()) for standard in dnp_standards]
            if operator == 'AND':
                dnp_result = set.intersection(*dnp_sets) if dnp_sets else set()
            else:  # OR
                dnp_result = set.union(*dnp_sets) if dnp_sets else set()
            result_sets.append(dnp_result)
        
        if not result_sets:
            return []
        
        # Combine all result sets
        if operator == 'AND':
            final_ids = set.intersection(*result_sets)
        else:  # OR
            final_ids = set.union(*result_sets)
        
        return [self.evidence_store[eid] for eid in final_ids if eid in self.evidence_store]
    
    def search_evidence(self, query: str, search_fields: List[str] = None) -> List[Evidence]:
        """
        Search evidence by text query.
        
        Args:
            query: Text to search for
            search_fields: Fields to search in ['title', 'content', 'source']
        
        Returns:
            List of evidence containing the query
        """
        if search_fields is None:
            search_fields = ['title', 'content']
        
        query_lower = query.lower()
        results = []
        
        for evidence in self.evidence_store.values():
            found = False
            
            if 'title' in search_fields and query_lower in evidence.title.lower():
                found = True
            elif 'content' in search_fields and query_lower in evidence.content.lower():
                found = True
            elif 'source' in search_fields and query_lower in evidence.source.lower():
                found = True
            
            if found:
                results.append(evidence)
        
        return results
    
    def get_classification_statistics(self) -> Dict[str, Any]:
        """Get statistics about classifications in the repository."""
        stats = {
            'total_evidence': len(self.evidence_store),
            'total_questions': len(self.question_store),
            'dimensions': {},
            'decalogue_points': {},
            'dnp_standards': {},
            'questions': {}
        }
        
        # Count by dimension
        for dim, evidence_ids in self._dimension_index.items():
            stats['dimensions'][dim.value] = len(evidence_ids)
        
        # Count by Decalogue point
        for point, evidence_ids in self._decalogue_index.items():
            stats['decalogue_points'][point.value] = len(evidence_ids)
        
        # Count by DNP standard
        for standard, evidence_ids in self._dnp_index.items():
            stats['dnp_standards'][standard.value] = len(evidence_ids)
        
        # Count by question
        for question_id, evidence_ids in self._question_index.items():
            stats['questions'][question_id] = len(evidence_ids)
        
        return stats
    
    def update_evidence(self, evidence: Evidence) -> None:
        """Update existing evidence and refresh indexes."""
        if evidence.id in self.evidence_store:
            # Remove from old indexes
            old_evidence = self.evidence_store[evidence.id]
            self._remove_from_indexes(old_evidence)
            
            # Add updated evidence
            self.evidence_store[evidence.id] = evidence
            self._update_indexes(evidence)
            
            if self.storage_path:
                self._save_to_storage()
    
    def remove_evidence(self, evidence_id: str) -> bool:
        """Remove evidence from repository."""
        if evidence_id in self.evidence_store:
            evidence = self.evidence_store[evidence_id]
            self._remove_from_indexes(evidence)
            del self.evidence_store[evidence_id]
            
            if self.storage_path:
                self._save_to_storage()
            return True
        return False
    
    def _update_indexes(self, evidence: Evidence) -> None:
        """Update all indexes with evidence classification."""
        # Update dimension index
        for dimension in evidence.classification.dimensions:
            self._dimension_index[dimension].add(evidence.id)
        
        # Update question index
        for question_id in evidence.classification.questions:
            if question_id not in self._question_index:
                self._question_index[question_id] = set()
            self._question_index[question_id].add(evidence.id)
        
        # Update Decalogue index
        for point in evidence.classification.decalogue_points:
            self._decalogue_index[point].add(evidence.id)
        
        # Update DNP index
        for standard in evidence.classification.dnp_standards:
            self._dnp_index[standard].add(evidence.id)
    
    def _remove_from_indexes(self, evidence: Evidence) -> None:
        """Remove evidence from all indexes."""
        # Remove from dimension index
        for dimension in evidence.classification.dimensions:
            self._dimension_index[dimension].discard(evidence.id)
        
        # Remove from question index
        for question_id in evidence.classification.questions:
            if question_id in self._question_index:
                self._question_index[question_id].discard(evidence.id)
        
        # Remove from Decalogue index
        for point in evidence.classification.decalogue_points:
            self._decalogue_index[point].discard(evidence.id)
        
        # Remove from DNP index
        for standard in evidence.classification.dnp_standards:
            self._dnp_index[standard].discard(evidence.id)
    
    def _save_to_storage(self) -> None:
        """Save repository data to file storage."""
        if not self.storage_path:
            return
        
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        data = {
            'evidence': {eid: evidence.to_dict() for eid, evidence in self.evidence_store.items()},
            'questions': {qid: {
                'id': q.id,
                'category': q.category,
                'text': q.text,
                'dimension': q.dimension.value,
                'priority': q.priority,
                'tags': q.tags
            } for qid, q in self.question_store.items()},
            'metadata': {
                'version': '1.0.0',
                'saved_at': datetime.now().isoformat()
            }
        }
        
        with open(self.storage_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def _load_from_storage(self) -> None:
        """Load repository data from file storage."""
        if not self.storage_path or not self.storage_path.exists():
            return
        
        with open(self.storage_path, 'r') as f:
            data = json.load(f)
        
        # Load evidence
        for evidence_data in data.get('evidence', {}).values():
            evidence = Evidence.from_dict(evidence_data)
            self.evidence_store[evidence.id] = evidence
            self._update_indexes(evidence)
        
        # Load questions
        for question_data in data.get('questions', {}).values():
            question = EvidenceQuestion(
                id=question_data['id'],
                category=question_data['category'],
                text=question_data['text'],
                dimension=EvidenceDimension(question_data['dimension']),
                priority=question_data.get('priority', 1),
                tags=question_data.get('tags', [])
            )
            self.question_store[question.id] = question