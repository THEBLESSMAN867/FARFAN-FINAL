"""
Version metadata and backward compatibility system for microservices contracts.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Set
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class CompatibilityLevel(str, Enum):
    """Backward compatibility levels"""
    BREAKING = "breaking"  # Breaking changes, major version bump required
    COMPATIBLE = "compatible"  # Backward compatible changes
    ADDITIVE = "additive"  # Only additive changes (new optional fields)
    PATCH = "patch"  # Bug fixes, no schema changes


class ChangeType(str, Enum):
    """Types of schema changes"""
    FIELD_ADDED = "field_added"
    FIELD_REMOVED = "field_removed"
    FIELD_RENAMED = "field_renamed"
    TYPE_CHANGED = "type_changed"
    CONSTRAINT_ADDED = "constraint_added"
    CONSTRAINT_REMOVED = "constraint_removed"
    ENUM_VALUE_ADDED = "enum_value_added"
    ENUM_VALUE_REMOVED = "enum_value_removed"
    DEFAULT_CHANGED = "default_changed"


class ContractVersion(BaseModel):
    """Version information for service contracts"""
    major: int = Field(..., ge=1, description="Major version (breaking changes)")
    minor: int = Field(..., ge=0, description="Minor version (compatible changes)")
    patch: int = Field(..., ge=0, description="Patch version (bug fixes)")
    
    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"
    
    def __lt__(self, other: 'ContractVersion') -> bool:
        return (self.major, self.minor, self.patch) < (other.major, other.minor, other.patch)
    
    def is_compatible_with(self, other: 'ContractVersion') -> bool:
        """Check if this version is backward compatible with another"""
        if self.major != other.major:
            return False
        return self >= other


class SchemaChange(BaseModel):
    """Individual schema change record"""
    change_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique change identifier")
    change_type: ChangeType = Field(..., description="Type of change")
    field_path: str = Field(..., description="Path to changed field (dot notation)")
    old_value: Optional[Any] = Field(None, description="Previous value")
    new_value: Optional[Any] = Field(None, description="New value")
    description: str = Field(..., description="Human-readable change description")
    compatibility_level: CompatibilityLevel = Field(..., description="Compatibility impact")
    migration_notes: Optional[str] = Field(None, description="Migration guidance")


class SchemaMetadata(BaseModel):
    """Metadata for service contract schemas"""
    schema_name: str = Field(..., description="Schema name/identifier")
    version: ContractVersion = Field(..., description="Current schema version")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Schema creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    
    # Authorship
    created_by: str = Field(..., description="Schema author")
    maintained_by: List[str] = Field(default_factory=list, description="Current maintainers")
    
    # Documentation
    description: str = Field(..., description="Schema description")
    documentation_url: Optional[str] = Field(None, description="External documentation URL")
    examples_url: Optional[str] = Field(None, description="Examples and usage URL")
    
    # Dependencies
    dependencies: Dict[str, ContractVersion] = Field(
        default_factory=dict, description="Dependencies on other schemas"
    )
    dependents: List[str] = Field(default_factory=list, description="Schemas that depend on this one")
    
    # Lifecycle
    deprecation_notice: Optional[str] = Field(None, description="Deprecation warning")
    sunset_date: Optional[datetime] = Field(None, description="Planned removal date")
    replacement_schema: Optional[str] = Field(None, description="Recommended replacement schema")


class BackwardCompatibilityMarker(BaseModel):
    """Marks backward compatibility constraints and migrations"""
    from_version: ContractVersion = Field(..., description="Source version")
    to_version: ContractVersion = Field(..., description="Target version")
    compatibility_level: CompatibilityLevel = Field(..., description="Overall compatibility level")
    
    # Change tracking
    changes: List[SchemaChange] = Field(default_factory=list, description="List of changes")
    breaking_changes: List[SchemaChange] = Field(default_factory=list, description="Breaking changes only")
    
    # Migration support
    migration_required: bool = Field(..., description="Whether migration is required")
    migration_script: Optional[str] = Field(None, description="Migration script or procedure")
    rollback_script: Optional[str] = Field(None, description="Rollback procedure")
    
    # Testing
    test_cases: List[str] = Field(default_factory=list, description="Compatibility test cases")
    validation_rules: List[str] = Field(default_factory=list, description="Validation rules to check")
    
    @validator('breaking_changes')
    def validate_breaking_changes(cls, v, values):
        """Ensure breaking changes are properly classified"""
        if 'changes' in values:
            expected_breaking = [c for c in values['changes'] if c.compatibility_level == CompatibilityLevel.BREAKING]
            if set(c.change_id for c in v) != set(c.change_id for c in expected_breaking):
                raise ValueError("breaking_changes must match changes with BREAKING compatibility level")
        return v


class VersionHistory(BaseModel):
    """Complete version history for a schema"""
    schema_name: str = Field(..., description="Schema identifier")
    current_version: ContractVersion = Field(..., description="Current active version")
    
    # Version timeline
    versions: List[SchemaMetadata] = Field(default_factory=list, description="All schema versions")
    compatibility_matrix: Dict[str, BackwardCompatibilityMarker] = Field(
        default_factory=dict, description="Compatibility relationships between versions"
    )
    
    # Support policy
    supported_versions: List[ContractVersion] = Field(
        default_factory=list, description="Currently supported versions"
    )
    deprecated_versions: List[ContractVersion] = Field(
        default_factory=list, description="Deprecated but still supported versions"
    )
    sunset_versions: List[ContractVersion] = Field(
        default_factory=list, description="Versions scheduled for removal"
    )
    
    def get_migration_path(self, from_version: ContractVersion, 
                          to_version: ContractVersion) -> List[BackwardCompatibilityMarker]:
        """Get migration path between two versions"""
        # Implementation would find the shortest path of compatible changes
        # This is a simplified version
        path_key = f"{from_version}->{to_version}"
        if path_key in self.compatibility_matrix:
            return [self.compatibility_matrix[path_key]]
        return []
    
    def is_version_supported(self, version: ContractVersion) -> bool:
        """Check if a version is currently supported"""
        return version in self.supported_versions or version == self.current_version


class ContractRegistry(BaseModel):
    """Registry of all service contracts and their versions"""
    registry_id: str = Field(default_factory=lambda: str(uuid4()), description="Registry identifier")
    last_updated: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    
    # Schema registry
    schemas: Dict[str, VersionHistory] = Field(default_factory=dict, description="All registered schemas")
    
    # Global policies
    default_support_policy: Dict[str, Any] = Field(
        default_factory=lambda: {
            "major_versions_supported": 2,
            "minor_versions_supported": 5,
            "deprecation_notice_period_days": 90,
            "sunset_grace_period_days": 180
        },
        description="Default version support policy"
    )
    
    def register_schema(self, metadata: SchemaMetadata) -> None:
        """Register a new schema version"""
        if metadata.schema_name not in self.schemas:
            self.schemas[metadata.schema_name] = VersionHistory(
                schema_name=metadata.schema_name,
                current_version=metadata.version,
                versions=[metadata],
                supported_versions=[metadata.version]
            )
        else:
            history = self.schemas[metadata.schema_name]
            history.versions.append(metadata)
            history.current_version = metadata.version
            # Update supported versions based on policy
            history.supported_versions = self._calculate_supported_versions(history)
    
    def _calculate_supported_versions(self, history: VersionHistory) -> List[ContractVersion]:
        """Calculate which versions should be supported based on policy"""
        versions = sorted([v.version for v in history.versions], reverse=True)
        policy = self.default_support_policy
        
        supported = []
        major_count = {}
        
        for version in versions:
            if version.major not in major_count:
                major_count[version.major] = 0
            
            if major_count[version.major] < policy["major_versions_supported"]:
                supported.append(version)
                major_count[version.major] += 1
        
        return supported