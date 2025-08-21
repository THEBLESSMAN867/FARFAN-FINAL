"""
Contract validation utilities and schema compatibility checkers.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Set, Tuple, Union
import json
import hashlib
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict, validator
from .versioning import SemanticVersion, CompatibilityLevel, ChangeType, ContractChange

class ValidationSeverity(str, Enum):
    """Validation issue severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ValidationResult(BaseModel):
    """Result of contract validation"""
    is_valid: bool = Field(..., description="Whether validation passed")
    severity: ValidationSeverity = Field(..., description="Highest severity of issues found")
    issues: List['ValidationIssue'] = Field(default_factory=list, description="Validation issues found")
    schema_hash: str = Field(..., description="Hash of validated schema")
    validation_timestamp: datetime = Field(default_factory=datetime.utcnow, description="Validation timestamp")


class ValidationIssue(BaseModel):
    """Individual validation issue"""
    issue_id: str = Field(..., description="Unique issue identifier")
    severity: ValidationSeverity = Field(..., description="Issue severity")
    category: str = Field(..., description="Issue category")
    message: str = Field(..., description="Human-readable issue message")
    
    # Location information
    schema_path: Optional[str] = Field(None, description="JSON path where issue was found")
    field_name: Optional[str] = Field(None, description="Field name if applicable")
    
    # Fix information
    suggested_fix: Optional[str] = Field(None, description="Suggested fix for the issue")
    auto_fixable: bool = Field(default=False, description="Whether issue can be automatically fixed")
    
    # References
    rule_id: Optional[str] = Field(None, description="Validation rule that triggered this issue")
    documentation_url: Optional[str] = Field(None, description="Documentation URL for more information")


# Schema Validation Models

class SchemaValidationRule(BaseModel):
    """Individual schema validation rule"""
    rule_id: str = Field(..., description="Unique rule identifier")
    rule_name: str = Field(..., description="Human-readable rule name")
    description: str = Field(..., description="Rule description")
    severity: ValidationSeverity = Field(..., description="Default severity for violations")
    
    # Rule configuration
    enabled: bool = Field(default=True, description="Whether rule is enabled")
    categories: List[str] = Field(..., description="Rule categories")
    
    # Rule logic (would be implemented as Python functions)
    validation_function: str = Field(..., description="Name of validation function")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Rule parameters")


class SchemaValidationConfig(BaseModel):
    """Configuration for schema validation"""
    config_id: str = Field(..., description="Configuration identifier")
    name: str = Field(..., description="Configuration name")
    
    # Rule configuration
    enabled_rules: List[str] = Field(..., description="List of enabled rule IDs")
    disabled_rules: List[str] = Field(default_factory=list, description="List of disabled rule IDs")
    rule_overrides: Dict[str, Dict[str, Any]] = Field(default_factory=dict, description="Rule parameter overrides")
    
    # Severity configuration
    min_severity: ValidationSeverity = Field(default=ValidationSeverity.WARNING, description="Minimum severity to report")
    fail_on_severity: ValidationSeverity = Field(default=ValidationSeverity.ERROR, description="Severity that causes validation failure")
    
    # Output configuration
    include_suggestions: bool = Field(default=True, description="Include fix suggestions in results")
    include_documentation: bool = Field(default=True, description="Include documentation links in results")


# Compatibility Validation

class CompatibilityCheck(BaseModel):
    """Compatibility check between two schemas"""
    check_id: str = Field(..., description="Unique check identifier")
    source_version: SemanticVersion = Field(..., description="Source schema version")
    target_version: SemanticVersion = Field(..., description="Target schema version")
    
    # Check results
    is_compatible: bool = Field(..., description="Whether schemas are compatible")
    compatibility_level: CompatibilityLevel = Field(..., description="Level of compatibility")
    breaking_changes: List[ContractChange] = Field(default_factory=list, description="Breaking changes found")
    
    # Analysis details
    added_fields: List[str] = Field(default_factory=list, description="Fields added in target")
    removed_fields: List[str] = Field(default_factory=list, description="Fields removed from source")
    changed_fields: List[str] = Field(default_factory=list, description="Fields that changed type/validation")
    
    # Metadata
    checked_at: datetime = Field(default_factory=datetime.utcnow, description="Check timestamp")
    check_duration_ms: float = Field(..., description="Time taken for compatibility check")


class BreakingChangeAnalysis(BaseModel):
    """Analysis of breaking changes between schema versions"""
    analysis_id: str = Field(..., description="Analysis identifier")
    source_schema: Dict[str, Any] = Field(..., description="Source schema definition")
    target_schema: Dict[str, Any] = Field(..., description="Target schema definition")
    
    # Change detection results
    detected_changes: List[ContractChange] = Field(..., description="All detected changes")
    breaking_changes: List[ContractChange] = Field(..., description="Breaking changes only")
    safe_changes: List[ContractChange] = Field(..., description="Safe/compatible changes")
    
    # Impact assessment
    affected_consumers: List[str] = Field(default_factory=list, description="Consumers affected by changes")
    migration_complexity: Literal["low", "medium", "high"] = Field(..., description="Migration complexity assessment")
    estimated_impact_score: float = Field(..., ge=0.0, le=1.0, description="Impact score (0=no impact, 1=maximum impact)")
    
    # Recommendations
    recommended_version_bump: Literal["patch", "minor", "major"] = Field(..., description="Recommended version bump")
    migration_recommendations: List[str] = Field(default_factory=list, description="Migration recommendations")


# Schema Registry Integration

class SchemaRegistryEntry(BaseModel):
    """Entry in the schema registry"""
    schema_id: str = Field(..., description="Unique schema identifier")
    schema_name: str = Field(..., description="Schema name")
    version: SemanticVersion = Field(..., description="Schema version")
    
    # Schema content
    schema_definition: Dict[str, Any] = Field(..., description="Schema definition (JSON Schema or OpenAPI)")
    schema_format: Literal["json_schema", "openapi", "protobuf"] = Field(..., description="Schema format")
    schema_hash: str = Field(..., description="Schema content hash")
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    created_by: str = Field(..., description="Creator identifier")
    description: str = Field(..., description="Schema description")
    tags: List[str] = Field(default_factory=list, description="Schema tags")
    
    # Relationships
    service_name: str = Field(..., description="Owning service")
    dependencies: List[str] = Field(default_factory=list, description="Dependent schema IDs")
    consumers: List[str] = Field(default_factory=list, description="Known consumer services")
    
    # Validation status
    validation_status: Literal["valid", "invalid", "unknown"] = Field(default="unknown", description="Last validation status")
    last_validated: Optional[datetime] = Field(None, description="Last validation timestamp")
    validation_errors: List[str] = Field(default_factory=list, description="Last validation errors")


class SchemaEvolutionHistory(BaseModel):
    """History of schema evolution"""
    schema_name: str = Field(..., description="Schema name")
    service_name: str = Field(..., description="Owning service")
    
    # Version history
    versions: List[SchemaRegistryEntry] = Field(..., description="All schema versions")
    version_timeline: List[Tuple[datetime, str]] = Field(..., description="Version release timeline")
    
    # Evolution analysis
    evolution_patterns: Dict[str, int] = Field(default_factory=dict, description="Common evolution patterns")
    breaking_change_frequency: float = Field(default=0.0, description="Frequency of breaking changes")
    compatibility_score: float = Field(default=1.0, ge=0.0, le=1.0, description="Overall compatibility score")
    
    # Metadata
    analyzed_at: datetime = Field(default_factory=datetime.utcnow, description="Analysis timestamp")


# Contract Testing Models

class ContractTest(BaseModel):
    """Individual contract test case"""
    test_id: str = Field(..., description="Unique test identifier")
    test_name: str = Field(..., description="Test name")
    description: str = Field(..., description="Test description")
    
    # Test configuration
    provider_service: str = Field(..., description="Service providing the contract")
    consumer_service: str = Field(..., description="Service consuming the contract")
    contract_version: str = Field(..., description="Contract version being tested")
    
    # Test specification
    request_schema: Dict[str, Any] = Field(..., description="Expected request schema")
    response_schema: Dict[str, Any] = Field(..., description="Expected response schema")
    test_data: List[Dict[str, Any]] = Field(..., description="Test data samples")
    
    # Validation rules
    custom_validations: List[str] = Field(default_factory=list, description="Custom validation rules")
    performance_requirements: Dict[str, float] = Field(default_factory=dict, description="Performance requirements")


class ContractTestResult(BaseModel):
    """Result of contract test execution"""
    test_id: str = Field(..., description="Test identifier")
    test_run_id: str = Field(..., description="Unique test run identifier")
    
    # Execution results
    passed: bool = Field(..., description="Whether test passed")
    execution_time_ms: float = Field(..., description="Test execution time")
    
    # Detailed results
    schema_validation_results: List[ValidationResult] = Field(..., description="Schema validation results")
    performance_results: Dict[str, float] = Field(default_factory=dict, description="Performance test results")
    
    # Error information
    failures: List[str] = Field(default_factory=list, description="Test failures")
    errors: List[str] = Field(default_factory=list, description="Test errors")
    
    # Metadata
    executed_at: datetime = Field(default_factory=datetime.utcnow, description="Execution timestamp")
    environment: str = Field(..., description="Test environment")


class ContractTestSuite(BaseModel):
    """Suite of contract tests"""
    suite_id: str = Field(..., description="Test suite identifier")
    suite_name: str = Field(..., description="Test suite name")
    
    # Test configuration
    tests: List[ContractTest] = Field(..., description="Tests in this suite")
    global_config: Dict[str, Any] = Field(default_factory=dict, description="Global test configuration")
    
    # Execution metadata
    last_run_at: Optional[datetime] = Field(None, description="Last execution timestamp")
    success_rate: float = Field(default=0.0, ge=0.0, le=1.0, description="Historical success rate")


# Validation Utilities

class SchemaValidator:
    """Schema validation utilities (implementation would be in a separate module)"""
    
    @staticmethod
    def calculate_schema_hash(schema: Dict[str, Any]) -> str:
        """Calculate deterministic hash of schema"""
        schema_json = json.dumps(schema, sort_keys=True, separators=(',', ':'))
        return hashlib.sha256(schema_json.encode('utf-8')).hexdigest()
    
    @staticmethod
    def extract_field_paths(schema: Dict[str, Any], prefix: str = "") -> Set[str]:
        """Extract all field paths from schema"""
        paths = set()
        
        if 'properties' in schema:
            for field_name, field_schema in schema['properties'].items():
                field_path = f"{prefix}.{field_name}" if prefix else field_name
                paths.add(field_path)
                
                # Recursively process nested objects
                if isinstance(field_schema, dict) and 'properties' in field_schema:
                    paths.update(SchemaValidator.extract_field_paths(field_schema, field_path))
        
        return paths
    
    @staticmethod
    def compare_schemas(source: Dict[str, Any], target: Dict[str, Any]) -> List[ContractChange]:
        """Compare two schemas and detect changes"""
        changes = []
        
        source_paths = SchemaValidator.extract_field_paths(source)
        target_paths = SchemaValidator.extract_field_paths(target)
        
        # Detect added fields
        added_fields = target_paths - source_paths
        for field_path in added_fields:
            changes.append(ContractChange(
                change_id=f"added_{field_path}",
                change_type=ChangeType.FIELD_ADDED,
                component=field_path,
                description=f"Field '{field_path}' was added",
                compatibility_impact=CompatibilityLevel.COMPATIBLE
            ))
        
        # Detect removed fields  
        removed_fields = source_paths - target_paths
        for field_path in removed_fields:
            changes.append(ContractChange(
                change_id=f"removed_{field_path}",
                change_type=ChangeType.FIELD_REMOVED,
                component=field_path,
                description=f"Field '{field_path}' was removed",
                compatibility_impact=CompatibilityLevel.BREAKING
            ))
        
        return changes


# Automated Quality Gates

class QualityGateRule(BaseModel):
    """Quality gate rule definition"""
    rule_id: str = Field(..., description="Unique rule identifier")
    rule_name: str = Field(..., description="Rule name")
    description: str = Field(..., description="Rule description")
    
    # Rule configuration
    rule_type: Literal["schema_compatibility", "performance", "coverage", "complexity"] = Field(..., description="Type of quality gate rule")
    threshold_value: float = Field(..., description="Threshold value for the rule")
    comparison_operator: Literal["<", "<=", "==", ">=", ">", "!="] = Field(..., description="Comparison operator")
    
    # Rule behavior
    blocking: bool = Field(default=True, description="Whether rule failure blocks deployment")
    warning_threshold: Optional[float] = Field(None, description="Threshold for warning (non-blocking)")
    
    # Metadata
    enabled: bool = Field(default=True, description="Whether rule is enabled")
    tags: List[str] = Field(default_factory=list, description="Rule tags")


class QualityGateResult(BaseModel):
    """Result of quality gate evaluation"""
    gate_id: str = Field(..., description="Quality gate identifier")
    passed: bool = Field(..., description="Whether quality gate passed")
    score: float = Field(..., description="Overall quality score")
    
    # Rule results
    rule_results: List['QualityGateRuleResult'] = Field(..., description="Individual rule results")
    blocking_failures: List[str] = Field(default_factory=list, description="Blocking rule failures")
    warnings: List[str] = Field(default_factory=list, description="Non-blocking warnings")
    
    # Metadata
    evaluated_at: datetime = Field(default_factory=datetime.utcnow, description="Evaluation timestamp")
    evaluation_duration_ms: float = Field(..., description="Evaluation duration")


class QualityGateRuleResult(BaseModel):
    """Result of individual quality gate rule"""
    rule_id: str = Field(..., description="Rule identifier")
    passed: bool = Field(..., description="Whether rule passed")
    actual_value: float = Field(..., description="Actual measured value")
    threshold_value: float = Field(..., description="Required threshold value")
    message: str = Field(..., description="Result message")
    blocking: bool = Field(..., description="Whether failure is blocking")


class QualityGateConfiguration(BaseModel):
    """Configuration for quality gates"""
    config_id: str = Field(..., description="Configuration identifier")
    name: str = Field(..., description="Configuration name")
    
    # Gate configuration
    rules: List[QualityGateRule] = Field(..., description="Quality gate rules")
    overall_pass_threshold: float = Field(default=0.8, ge=0.0, le=1.0, description="Overall pass threshold")
    
    # Behavior configuration
    fail_fast: bool = Field(default=False, description="Stop on first blocking failure")
    generate_report: bool = Field(default=True, description="Generate detailed report")
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")