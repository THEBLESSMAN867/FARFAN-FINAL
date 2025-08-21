"""
Contract versioning system using semantic versioning headers for microservices.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Union, Literal
from enum import Enum
import re

from pydantic import BaseModel, Field, ConfigDict, validator, model_validator

class VersionType(str, Enum):
    """Version type enumeration"""
    MAJOR = "major"
    MINOR = "minor" 
    PATCH = "patch"


class CompatibilityLevel(str, Enum):
    """API compatibility levels"""
    BREAKING = "breaking"
    COMPATIBLE = "compatible"
    DEPRECATED = "deprecated"


class ChangeType(str, Enum):
    """Types of API changes"""
    FIELD_ADDED = "field_added"
    FIELD_REMOVED = "field_removed"
    FIELD_RENAMED = "field_renamed"
    FIELD_TYPE_CHANGED = "field_type_changed"
    ENDPOINT_ADDED = "endpoint_added"
    ENDPOINT_REMOVED = "endpoint_removed"
    ENDPOINT_DEPRECATED = "endpoint_deprecated"
    VALIDATION_ADDED = "validation_added"
    VALIDATION_REMOVED = "validation_removed"
    ENUM_VALUE_ADDED = "enum_value_added"
    ENUM_VALUE_REMOVED = "enum_value_removed"


# Version Models

class SemanticVersion(BaseModel):
    """Semantic version representation"""
    major: int = Field(..., ge=0, description="Major version number")
    minor: int = Field(..., ge=0, description="Minor version number") 
    patch: int = Field(..., ge=0, description="Patch version number")
    prerelease: Optional[str] = Field(None, description="Pre-release identifier")
    build: Optional[str] = Field(None, description="Build metadata")

    @classmethod
    def from_string(cls, version_string: str) -> 'SemanticVersion':
        """Parse semantic version from string"""
        pattern = r'^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$'
        match = re.match(pattern, version_string)
        
        if not match:
            raise ValueError(f"Invalid semantic version: {version_string}")
        
        major, minor, patch, prerelease, build = match.groups()
        return cls(
            major=int(major),
            minor=int(minor),
            patch=int(patch),
            prerelease=prerelease,
            build=build
        )

    def to_string(self) -> str:
        """Convert to semantic version string"""
        version = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            version += f"-{self.prerelease}"
        if self.build:
            version += f"+{self.build}"
        return version

    def is_compatible_with(self, other: 'SemanticVersion') -> bool:
        """Check if this version is compatible with another"""
        # Same major version = compatible
        if self.major == other.major:
            return True
        # Different major version = breaking change
        return False

    def __str__(self) -> str:
        return self.to_string()

    def __lt__(self, other: 'SemanticVersion') -> bool:
        """Compare versions for ordering"""
        if self.major != other.major:
            return self.major < other.major
        if self.minor != other.minor:
            return self.minor < other.minor
        if self.patch != other.patch:
            return self.patch < other.patch
        
        # Handle pre-release versions
        if self.prerelease is None and other.prerelease is not None:
            return False  # Release > pre-release
        if self.prerelease is not None and other.prerelease is None:
            return True   # Pre-release < release
        if self.prerelease is not None and other.prerelease is not None:
            return self.prerelease < other.prerelease
        
        return False  # Equal


# Contract Version Models

class ContractChange(BaseModel):
    """Represents a single contract change"""
    change_id: str = Field(..., description="Unique change identifier")
    change_type: ChangeType = Field(..., description="Type of change")
    component: str = Field(..., description="Component affected (endpoint, model, field)")
    description: str = Field(..., description="Human-readable change description")
    compatibility_impact: CompatibilityLevel = Field(..., description="Compatibility impact")
    
    # Change details
    old_value: Optional[Any] = Field(None, description="Previous value/definition")
    new_value: Optional[Any] = Field(None, description="New value/definition")
    
    # Migration information
    migration_guide: Optional[str] = Field(None, description="Migration guidance")
    deprecation_date: Optional[datetime] = Field(None, description="Deprecation date if applicable")
    removal_date: Optional[datetime] = Field(None, description="Planned removal date")


class ContractVersion(BaseModel):
    """Contract version metadata"""
    version: SemanticVersion = Field(..., description="Semantic version")
    contract_name: str = Field(..., description="Name of the contract")
    service_name: str = Field(..., description="Service that owns the contract")
    
    # Version metadata
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Version creation timestamp")
    created_by: str = Field(..., description="Version creator")
    release_notes: str = Field(..., description="Release notes for this version")
    
    # Compatibility information
    compatible_versions: List[str] = Field(default_factory=list, description="Compatible version ranges")
    deprecated_features: List[str] = Field(default_factory=list, description="Deprecated features")
    
    # Changes from previous version
    changes: List[ContractChange] = Field(default_factory=list, description="Changes from previous version")
    
    # Schema information
    openapi_schema: Optional[Dict[str, Any]] = Field(None, description="OpenAPI schema for this version")
    schema_hash: Optional[str] = Field(None, description="Hash of the schema for quick comparison")


# Version Headers and Middleware

class VersionHeaders(BaseModel):
    """Standard versioning headers for HTTP requests/responses"""
    api_version: str = Field(..., description="API version being used")
    contract_version: str = Field(..., description="Contract schema version")
    client_version: Optional[str] = Field(None, description="Client version (if known)")
    supported_versions: Optional[List[str]] = Field(None, description="Supported versions by service")
    deprecated_version: Optional[bool] = Field(None, description="Whether the requested version is deprecated")
    min_supported_version: Optional[str] = Field(None, description="Minimum supported version")
    max_supported_version: Optional[str] = Field(None, description="Maximum supported version")

    @classmethod
    def from_http_headers(cls, headers: Dict[str, str]) -> 'VersionHeaders':
        """Create from HTTP headers dictionary"""
        return cls(
            api_version=headers.get('API-Version', '1.0.0'),
            contract_version=headers.get('Contract-Version', '1.0.0'),
            client_version=headers.get('Client-Version'),
            supported_versions=headers.get('Supported-Versions', '').split(',') if headers.get('Supported-Versions') else None,
            deprecated_version=headers.get('Deprecated-Version', '').lower() == 'true' if headers.get('Deprecated-Version') else None,
            min_supported_version=headers.get('Min-Supported-Version'),
            max_supported_version=headers.get('Max-Supported-Version')
        )

    def to_http_headers(self) -> Dict[str, str]:
        """Convert to HTTP headers dictionary"""
        headers = {
            'API-Version': self.api_version,
            'Contract-Version': self.contract_version
        }
        
        if self.client_version:
            headers['Client-Version'] = self.client_version
        if self.supported_versions:
            headers['Supported-Versions'] = ','.join(self.supported_versions)
        if self.deprecated_version is not None:
            headers['Deprecated-Version'] = str(self.deprecated_version).lower()
        if self.min_supported_version:
            headers['Min-Supported-Version'] = self.min_supported_version
        if self.max_supported_version:
            headers['Max-Supported-Version'] = self.max_supported_version
        
        return headers


# Version Compatibility Models

class CompatibilityRule(BaseModel):
    """Rules for version compatibility checking"""
    rule_id: str = Field(..., description="Unique rule identifier")
    source_version: str = Field(..., description="Source version pattern")
    target_version: str = Field(..., description="Target version pattern")
    compatibility: CompatibilityLevel = Field(..., description="Compatibility level")
    conditions: List[str] = Field(default_factory=list, description="Conditions for this rule")
    exceptions: List[str] = Field(default_factory=list, description="Exceptions to this rule")


class VersionCompatibilityMatrix(BaseModel):
    """Compatibility matrix for contract versions"""
    contract_name: str = Field(..., description="Contract name")
    service_name: str = Field(..., description="Service name")
    
    # Version information
    available_versions: List[str] = Field(..., description="All available versions")
    supported_versions: List[str] = Field(..., description="Currently supported versions") 
    deprecated_versions: List[str] = Field(..., description="Deprecated versions")
    
    # Compatibility rules
    compatibility_rules: List[CompatibilityRule] = Field(..., description="Compatibility rules")
    default_version: str = Field(..., description="Default version if none specified")
    
    # Metadata
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")


# Migration and Transformation Models

class FieldMapping(BaseModel):
    """Field mapping for schema transformation"""
    source_field: str = Field(..., description="Source field path")
    target_field: str = Field(..., description="Target field path")
    transformation: Optional[str] = Field(None, description="Transformation function")
    default_value: Optional[Any] = Field(None, description="Default value if source missing")
    required: bool = Field(default=True, description="Whether field is required")


class SchemaTransformation(BaseModel):
    """Schema transformation definition"""
    transformation_id: str = Field(..., description="Unique transformation identifier")
    source_version: str = Field(..., description="Source schema version")
    target_version: str = Field(..., description="Target schema version")
    
    # Transformation rules
    field_mappings: List[FieldMapping] = Field(..., description="Field mapping rules")
    custom_transformations: Dict[str, str] = Field(default_factory=dict, description="Custom transformation functions")
    validation_rules: List[str] = Field(default_factory=list, description="Post-transformation validations")
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    tested: bool = Field(default=False, description="Whether transformation has been tested")


class MigrationPlan(BaseModel):
    """Migration plan between contract versions"""
    plan_id: str = Field(..., description="Unique migration plan identifier")
    source_version: str = Field(..., description="Source version")
    target_version: str = Field(..., description="Target version")
    
    # Migration steps
    transformations: List[SchemaTransformation] = Field(..., description="Required transformations")
    breaking_changes: List[ContractChange] = Field(default_factory=list, description="Breaking changes")
    deprecation_warnings: List[str] = Field(default_factory=list, description="Deprecation warnings")
    
    # Timeline
    migration_deadline: Optional[datetime] = Field(None, description="Migration deadline")
    estimated_effort_hours: Optional[int] = Field(None, description="Estimated migration effort")
    
    # Resources
    documentation_links: List[str] = Field(default_factory=list, description="Migration documentation")
    support_contacts: List[str] = Field(default_factory=list, description="Support contact information")


# Event Versioning

class VersionedEvent(BaseModel):
    """Event with version information"""
    event_id: str = Field(..., description="Event identifier")
    event_version: SemanticVersion = Field(..., description="Event schema version")
    payload_version: SemanticVersion = Field(..., description="Payload schema version")
    
    # Event data
    event_type: str = Field(..., description="Event type")
    payload: Dict[str, Any] = Field(..., description="Event payload")
    
    # Version metadata
    schema_evolution: Optional[List[ContractChange]] = Field(None, description="Schema evolution history")
    backward_compatible: bool = Field(default=True, description="Whether event is backward compatible")
    forward_compatible: bool = Field(default=False, description="Whether event is forward compatible")
    
    # Processing hints
    transformation_required: bool = Field(default=False, description="Whether transformation is required")
    supported_consumers: List[str] = Field(default_factory=list, description="Supported consumer versions")


class EventVersionRegistry(BaseModel):
    """Registry of event versions and their compatibility"""
    event_type: str = Field(..., description="Event type name")
    current_version: SemanticVersion = Field(..., description="Current event version")
    
    # Version history
    version_history: List[ContractVersion] = Field(..., description="Event version history")
    compatibility_matrix: Dict[str, List[str]] = Field(..., description="Version compatibility matrix")
    
    # Consumer information
    active_consumers: Dict[str, List[str]] = Field(..., description="Active consumers by version")
    deprecated_consumers: Dict[str, List[str]] = Field(..., description="Deprecated consumers by version")
    
    # Metadata
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    maintained_by: str = Field(..., description="Team/person maintaining this event")