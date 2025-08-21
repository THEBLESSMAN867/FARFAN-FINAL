from typing import Dict, List, Set, Optional
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, Field

from models import Evidence, Metadata, Scoring, NormativeReference


class RelationshipType(str, Enum):
    """Types of relationships between entities."""
    ONE_TO_ONE = "one_to_one"
    ONE_TO_MANY = "one_to_many"
    MANY_TO_ONE = "many_to_one"
    MANY_TO_MANY = "many_to_many"


class EntityRelationship(BaseModel):
    """Definition of relationships between entities."""
    
    source_entity: str = Field(..., description="Source entity class name")
    target_entity: str = Field(..., description="Target entity class name") 
    relationship_type: RelationshipType = Field(..., description="Type of relationship")
    foreign_key_field: str = Field(..., description="Foreign key field name")
    reverse_field: Optional[str] = Field(None, description="Reverse relationship field name")
    cascade_delete: bool = Field(default=False, description="Whether to cascade deletes")
    required: bool = Field(default=True, description="Whether relationship is required")
    description: str = Field(..., description="Description of the relationship")


class RelationshipSchema(BaseModel):
    """Schema defining all relationships between data models."""
    
    relationships: List[EntityRelationship] = Field(default_factory=list)
    
    def __init__(self, **data):
        super().__init__(**data)
        self._initialize_relationships()
    
    def _initialize_relationships(self):
        """Initialize the relationship definitions."""
        self.relationships = [
            # Evidence -> Metadata (Many-to-One)
            EntityRelationship(
                source_entity="Evidence",
                target_entity="Metadata", 
                relationship_type=RelationshipType.MANY_TO_ONE,
                foreign_key_field="source_metadata.document_id",
                reverse_field="evidence_items",
                cascade_delete=False,
                required=True,
                description="Each evidence item belongs to a source document with metadata"
            ),
            
            # Evidence -> Scoring (One-to-One)
            EntityRelationship(
                source_entity="Evidence",
                target_entity="Scoring",
                relationship_type=RelationshipType.ONE_TO_ONE,
                foreign_key_field="evidence_id",
                reverse_field="evidence",
                cascade_delete=True,
                required=False,
                description="Each evidence item may have associated scoring"
            ),
            
            # Evidence -> NormativeReference (One-to-Many)
            EntityRelationship(
                source_entity="Evidence",
                target_entity="NormativeReference",
                relationship_type=RelationshipType.ONE_TO_MANY,
                foreign_key_field="evidence_id",
                reverse_field="evidence",
                cascade_delete=True,
                required=False,
                description="Each evidence item may have multiple normative references"
            ),
            
            # Evidence -> Evidence (Self-referential, Parent-Child)
            EntityRelationship(
                source_entity="Evidence",
                target_entity="Evidence",
                relationship_type=RelationshipType.ONE_TO_MANY,
                foreign_key_field="parent_evidence_id",
                reverse_field="child_evidence_ids",
                cascade_delete=False,
                required=False,
                description="Evidence items can have parent-child relationships"
            ),
            
            # Evidence -> Evidence (Self-referential, Related)
            EntityRelationship(
                source_entity="Evidence",
                target_entity="Evidence",
                relationship_type=RelationshipType.MANY_TO_MANY,
                foreign_key_field="related_evidence_ids",
                reverse_field="related_evidence_ids",
                cascade_delete=False,
                required=False,
                description="Evidence items can be related to other evidence items"
            )
        ]
    
    def get_relationships_by_source(self, source_entity: str) -> List[EntityRelationship]:
        """Get all relationships where the entity is the source."""
        return [rel for rel in self.relationships if rel.source_entity == source_entity]
    
    def get_relationships_by_target(self, target_entity: str) -> List[EntityRelationship]:
        """Get all relationships where the entity is the target.""" 
        return [rel for rel in self.relationships if rel.target_entity == target_entity]
    
    def get_foreign_keys_for_entity(self, entity_name: str) -> List[str]:
        """Get all foreign key fields for an entity."""
        foreign_keys = []
        for rel in self.get_relationships_by_source(entity_name):
            if rel.relationship_type in [RelationshipType.MANY_TO_ONE, RelationshipType.ONE_TO_ONE]:
                foreign_keys.append(rel.foreign_key_field)
        return foreign_keys
    
    def validate_relationship_integrity(
        self, 
        entity_data: Dict[str, List[BaseModel]]
    ) -> Dict[str, List[str]]:
        """Validate referential integrity across all relationships."""
        errors = {}
        
        for relationship in self.relationships:
            source_entities = entity_data.get(relationship.source_entity, [])
            target_entities = entity_data.get(relationship.target_entity, [])
            
            # Create set of target IDs for lookup
            target_ids = set()
            for entity in target_entities:
                if hasattr(entity, 'id'):
                    target_ids.add(entity.id)
                elif hasattr(entity, 'document_id'):  # Special case for Metadata
                    target_ids.add(entity.document_id)
            
            # Validate foreign key references
            relationship_errors = []
            for source_entity in source_entities:
                foreign_key_value = self._extract_foreign_key_value(
                    source_entity, 
                    relationship.foreign_key_field
                )
                
                if foreign_key_value is not None:
                    if isinstance(foreign_key_value, list):
                        # Many-to-many relationship
                        for fk_val in foreign_key_value:
                            if fk_val not in target_ids:
                                relationship_errors.append(
                                    f"Invalid foreign key reference: {fk_val} not found in {relationship.target_entity}"
                                )
                    else:
                        # One-to-one or many-to-one relationship
                        if foreign_key_value not in target_ids:
                            relationship_errors.append(
                                f"Invalid foreign key reference: {foreign_key_value} not found in {relationship.target_entity}"
                            )
                elif relationship.required:
                    relationship_errors.append(
                        f"Required relationship missing: {relationship.foreign_key_field} in {relationship.source_entity}"
                    )
            
            if relationship_errors:
                errors[f"{relationship.source_entity}->{relationship.target_entity}"] = relationship_errors
        
        return errors
    
    def _extract_foreign_key_value(self, entity: BaseModel, foreign_key_path: str):
        """Extract foreign key value from entity using dot notation path."""
        current = entity
        for part in foreign_key_path.split('.'):
            if hasattr(current, part):
                current = getattr(current, part)
            else:
                return None
        return current
    
    def get_relationship_graph(self) -> Dict[str, Dict[str, List[str]]]:
        """Get a graph representation of all relationships."""
        graph = {}
        
        for rel in self.relationships:
            if rel.source_entity not in graph:
                graph[rel.source_entity] = {"outgoing": [], "incoming": []}
            if rel.target_entity not in graph:
                graph[rel.target_entity] = {"outgoing": [], "incoming": []}
            
            graph[rel.source_entity]["outgoing"].append(rel.target_entity)
            graph[rel.target_entity]["incoming"].append(rel.source_entity)
        
        return graph