"""
Schema compatibility quality gates for automated validation before deployment.
"""

import logging
import json
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum

from ..contracts.validators import (
    ValidationResult, ValidationIssue, ValidationSeverity,
    SchemaValidator, BreakingChangeAnalysis, CompatibilityCheck
)
from ..contracts.versioning import SemanticVersion, CompatibilityLevel, ContractChange

logger = logging.getLogger(__name__)

class SchemaGateResult(str, Enum):
    """Schema gate evaluation results"""
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    BLOCKED = "blocked"


@dataclass
class SchemaGateConfig:
    """Configuration for schema quality gate"""
    gate_id: str
    name: str
    description: str
    
    # Validation thresholds
    max_breaking_changes: int = 0
    max_warnings: int = 5
    max_errors: int = 0
    allow_field_additions: bool = True
    allow_field_deprecations: bool = True
    require_version_increment: bool = True
    
    # Compatibility requirements
    min_backward_compatibility: CompatibilityLevel = CompatibilityLevel.COMPATIBLE
    required_consumer_versions: List[str] = field(default_factory=list)
    
    # Blocking conditions
    block_on_breaking_changes: bool = True
    block_on_missing_documentation: bool = False
    block_on_performance_regression: bool = False
    
    # Approval requirements
    require_manual_approval: bool = False
    required_approvers: List[str] = field(default_factory=list)
    approval_timeout: timedelta = field(default_factory=lambda: timedelta(hours=24))


@dataclass
class SchemaGateEvaluation:
    """Result of schema gate evaluation"""
    gate_id: str
    result: SchemaGateResult
    score: float  # 0.0 to 1.0
    
    # Detailed results
    validation_results: List[ValidationResult] = field(default_factory=list)
    compatibility_checks: List[CompatibilityCheck] = field(default_factory=list)
    breaking_changes: List[ContractChange] = field(default_factory=list)
    
    # Gate-specific results
    issues_found: int = 0
    critical_issues: int = 0
    warnings: int = 0
    
    # Decision information
    decision_reason: str = ""
    recommendations: List[str] = field(default_factory=list)
    required_actions: List[str] = field(default_factory=list)
    
    # Approval tracking
    approval_required: bool = False
    approvals_received: List[str] = field(default_factory=list)
    approval_deadline: Optional[datetime] = None
    
    # Metadata
    evaluated_at: datetime = field(default_factory=datetime.now)
    evaluated_by: str = "system"
    schema_version: str = ""
    previous_schema_version: str = ""


class SchemaCompatibilityGate:
    """Quality gate for schema compatibility validation"""
    
    def __init__(self, config: SchemaGateConfig):
        self.config = config
        self.schema_validator = SchemaValidator()
        self._evaluation_history: List[SchemaGateEvaluation] = []
    
    async def evaluate(
        self,
        current_schema: Dict[str, Any],
        previous_schema: Optional[Dict[str, Any]] = None,
        schema_version: str = "1.0.0",
        consumer_schemas: Optional[List[Dict[str, Any]]] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> SchemaGateEvaluation:
        """Evaluate schema against quality gate criteria"""
        
        evaluation = SchemaGateEvaluation(
            gate_id=self.config.gate_id,
            result=SchemaGateResult.PASSED,
            score=1.0,
            schema_version=schema_version,
            previous_schema_version=previous_schema.get("version", "0.0.0") if previous_schema else "0.0.0"
        )
        
        try:
            # 1. Basic schema validation
            validation_result = await self._validate_schema(current_schema)
            evaluation.validation_results.append(validation_result)
            
            # 2. Breaking change analysis
            if previous_schema:
                breaking_changes = await self._analyze_breaking_changes(
                    previous_schema, current_schema
                )
                evaluation.breaking_changes = breaking_changes
            
            # 3. Consumer compatibility checks
            if consumer_schemas:
                compatibility_checks = await self._check_consumer_compatibility(
                    current_schema, consumer_schemas
                )
                evaluation.compatibility_checks = compatibility_checks
            
            # 4. Version increment validation
            if self.config.require_version_increment and previous_schema:
                await self._validate_version_increment(
                    previous_schema.get("version", "0.0.0"), schema_version, evaluation
                )
            
            # 5. Calculate overall score and result
            evaluation = await self._calculate_final_result(evaluation)
            
            # 6. Determine approval requirements
            evaluation = await self._check_approval_requirements(evaluation)
            
            # 7. Generate recommendations
            evaluation.recommendations = await self._generate_recommendations(evaluation)
            
            # Store evaluation
            self._evaluation_history.append(evaluation)
            
            logger.info(f"Schema gate {self.config.gate_id} evaluation: {evaluation.result}")
            return evaluation
            
        except Exception as e:
            logger.error(f"Error in schema gate evaluation: {e}")
            evaluation.result = SchemaGateResult.FAILED
            evaluation.decision_reason = f"Evaluation error: {str(e)}"
            return evaluation
    
    async def _validate_schema(self, schema: Dict[str, Any]) -> ValidationResult:
        """Perform basic schema validation"""
        try:
            # Check required fields
            issues = []
            
            if "openapi" not in schema and "$schema" not in schema:
                issues.append(ValidationIssue(
                    issue_id="missing_schema_type",
                    severity=ValidationSeverity.ERROR,
                    category="schema_format",
                    message="Schema must specify OpenAPI version or JSON Schema version"
                ))
            
            # Check for API paths/endpoints
            if "paths" in schema and not schema["paths"]:
                issues.append(ValidationIssue(
                    issue_id="no_endpoints",
                    severity=ValidationSeverity.WARNING,
                    category="api_completeness",
                    message="No API endpoints defined"
                ))
            
            # Check for component schemas
            if "components" in schema and "schemas" in schema["components"]:
                for schema_name, schema_def in schema["components"]["schemas"].items():
                    if not isinstance(schema_def, dict):
                        issues.append(ValidationIssue(
                            issue_id=f"invalid_schema_{schema_name}",
                            severity=ValidationSeverity.ERROR,
                            category="schema_definition",
                            message=f"Schema definition for '{schema_name}' is not valid"
                        ))
            
            # Calculate validation score
            error_count = sum(1 for issue in issues if issue.severity == ValidationSeverity.ERROR)
            warning_count = sum(1 for issue in issues if issue.severity == ValidationSeverity.WARNING)
            
            is_valid = error_count == 0
            max_severity = ValidationSeverity.ERROR if error_count > 0 else (
                ValidationSeverity.WARNING if warning_count > 0 else ValidationSeverity.INFO
            )
            
            return ValidationResult(
                is_valid=is_valid,
                severity=max_severity,
                issues=issues,
                schema_hash=self.schema_validator.calculate_schema_hash(schema)
            )
            
        except Exception as e:
            logger.error(f"Schema validation error: {e}")
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                issues=[ValidationIssue(
                    issue_id="validation_error",
                    severity=ValidationSeverity.ERROR,
                    category="validation",
                    message=f"Validation failed: {str(e)}"
                )],
                schema_hash=""
            )
    
    async def _analyze_breaking_changes(
        self,
        old_schema: Dict[str, Any],
        new_schema: Dict[str, Any]
    ) -> List[ContractChange]:
        """Analyze breaking changes between schema versions"""
        try:
            changes = self.schema_validator.compare_schemas(old_schema, new_schema)
            
            # Additional breaking change detection
            breaking_changes = []
            
            for change in changes:
                if change.compatibility_impact == CompatibilityLevel.BREAKING:
                    breaking_changes.append(change)
            
            # Check for removed endpoints
            old_paths = set(old_schema.get("paths", {}).keys())
            new_paths = set(new_schema.get("paths", {}).keys())
            removed_paths = old_paths - new_paths
            
            for path in removed_paths:
                breaking_changes.append(ContractChange(
                    change_id=f"removed_endpoint_{path}",
                    change_type="endpoint_removed",
                    component=path,
                    description=f"Endpoint '{path}' was removed",
                    compatibility_impact=CompatibilityLevel.BREAKING,
                    migration_guide=f"Update clients to remove calls to '{path}'"
                ))
            
            return breaking_changes
            
        except Exception as e:
            logger.error(f"Breaking change analysis error: {e}")
            return []
    
    async def _check_consumer_compatibility(
        self,
        provider_schema: Dict[str, Any],
        consumer_schemas: List[Dict[str, Any]]
    ) -> List[CompatibilityCheck]:
        """Check compatibility with consumer schemas"""
        compatibility_checks = []
        
        for i, consumer_schema in enumerate(consumer_schemas):
            try:
                # This is a simplified compatibility check
                # In practice, you'd use a sophisticated schema compatibility library
                
                consumer_version = consumer_schema.get("version", f"consumer_{i}")
                is_compatible = True
                compatibility_level = CompatibilityLevel.COMPATIBLE
                breaking_changes = []
                
                # Check if consumer expectations are met by provider
                consumer_paths = set(consumer_schema.get("paths", {}).keys())
                provider_paths = set(provider_schema.get("paths", {}).keys())
                
                missing_paths = consumer_paths - provider_paths
                if missing_paths:
                    is_compatible = False
                    compatibility_level = CompatibilityLevel.BREAKING
                    
                    for path in missing_paths:
                        breaking_changes.append(ContractChange(
                            change_id=f"missing_path_{path}",
                            change_type="endpoint_removed",
                            component=path,
                            description=f"Consumer expects endpoint '{path}' which is not provided",
                            compatibility_impact=CompatibilityLevel.BREAKING
                        ))
                
                compatibility_check = CompatibilityCheck(
                    check_id=f"consumer_compatibility_{i}",
                    source_version=SemanticVersion.from_string(consumer_version),
                    target_version=SemanticVersion.from_string(provider_schema.get("version", "1.0.0")),
                    is_compatible=is_compatible,
                    compatibility_level=compatibility_level,
                    breaking_changes=breaking_changes,
                    check_duration_ms=10.0  # Placeholder
                )
                
                compatibility_checks.append(compatibility_check)
                
            except Exception as e:
                logger.error(f"Consumer compatibility check error: {e}")
        
        return compatibility_checks
    
    async def _validate_version_increment(
        self,
        old_version: str,
        new_version: str,
        evaluation: SchemaGateEvaluation
    ) -> None:
        """Validate that version was properly incremented"""
        try:
            old_sem_ver = SemanticVersion.from_string(old_version)
            new_sem_ver = SemanticVersion.from_string(new_version)
            
            # Check if version increased
            if not (new_sem_ver > old_sem_ver):
                evaluation.critical_issues += 1
                evaluation.required_actions.append(
                    f"Version must be incremented from {old_version} to a higher version"
                )
            
            # Check if version increment matches breaking changes
            has_breaking_changes = len(evaluation.breaking_changes) > 0
            
            if has_breaking_changes and new_sem_ver.major == old_sem_ver.major:
                evaluation.warnings += 1
                evaluation.recommendations.append(
                    "Consider incrementing major version due to breaking changes"
                )
                
        except Exception as e:
            logger.error(f"Version validation error: {e}")
    
    async def _calculate_final_result(self, evaluation: SchemaGateEvaluation) -> SchemaGateEvaluation:
        """Calculate final gate result and score"""
        try:
            # Count issues
            for validation_result in evaluation.validation_results:
                evaluation.issues_found += len(validation_result.issues)
                evaluation.critical_issues += sum(
                    1 for issue in validation_result.issues 
                    if issue.severity == ValidationSeverity.ERROR
                )
                evaluation.warnings += sum(
                    1 for issue in validation_result.issues 
                    if issue.severity == ValidationSeverity.WARNING
                )
            
            # Add breaking changes to critical issues
            evaluation.critical_issues += len(evaluation.breaking_changes)
            
            # Determine result based on config thresholds
            if evaluation.critical_issues > self.config.max_errors:
                evaluation.result = SchemaGateResult.FAILED
                evaluation.decision_reason = f"Too many critical issues: {evaluation.critical_issues} > {self.config.max_errors}"
            
            elif len(evaluation.breaking_changes) > self.config.max_breaking_changes:
                if self.config.block_on_breaking_changes:
                    evaluation.result = SchemaGateResult.BLOCKED
                    evaluation.decision_reason = f"Breaking changes detected: {len(evaluation.breaking_changes)}"
                else:
                    evaluation.result = SchemaGateResult.WARNING
                    evaluation.decision_reason = f"Breaking changes detected but not blocking: {len(evaluation.breaking_changes)}"
            
            elif evaluation.warnings > self.config.max_warnings:
                evaluation.result = SchemaGateResult.WARNING
                evaluation.decision_reason = f"Too many warnings: {evaluation.warnings} > {self.config.max_warnings}"
            
            else:
                evaluation.result = SchemaGateResult.PASSED
                evaluation.decision_reason = "All quality criteria met"
            
            # Calculate score
            max_possible_issues = 10  # Configurable
            issue_penalty = min(evaluation.issues_found / max_possible_issues, 1.0)
            breaking_change_penalty = min(len(evaluation.breaking_changes) * 0.2, 0.8)
            
            evaluation.score = max(1.0 - issue_penalty - breaking_change_penalty, 0.0)
            
            return evaluation
            
        except Exception as e:
            logger.error(f"Error calculating final result: {e}")
            evaluation.result = SchemaGateResult.FAILED
            evaluation.decision_reason = f"Calculation error: {str(e)}"
            return evaluation
    
    async def _check_approval_requirements(self, evaluation: SchemaGateEvaluation) -> SchemaGateEvaluation:
        """Check if manual approval is required"""
        try:
            approval_required = False
            
            # Check config requirements
            if self.config.require_manual_approval:
                approval_required = True
            
            # Require approval for breaking changes
            if evaluation.breaking_changes and self.config.required_approvers:
                approval_required = True
            
            # Require approval for blocked results
            if evaluation.result == SchemaGateResult.BLOCKED:
                approval_required = True
            
            evaluation.approval_required = approval_required
            
            if approval_required:
                evaluation.approval_deadline = datetime.now() + self.config.approval_timeout
            
            return evaluation
            
        except Exception as e:
            logger.error(f"Error checking approval requirements: {e}")
            return evaluation
    
    async def _generate_recommendations(self, evaluation: SchemaGateEvaluation) -> List[str]:
        """Generate recommendations based on evaluation results"""
        recommendations = []
        
        try:
            # Recommendations for breaking changes
            if evaluation.breaking_changes:
                recommendations.append("Consider implementing API versioning to maintain backward compatibility")
                recommendations.append("Provide migration documentation for breaking changes")
                
                if len(evaluation.breaking_changes) > 3:
                    recommendations.append("Consider splitting large changes into smaller, incremental updates")
            
            # Recommendations for validation issues
            critical_issues = sum(
                1 for result in evaluation.validation_results 
                for issue in result.issues 
                if issue.severity == ValidationSeverity.ERROR
            )
            
            if critical_issues > 0:
                recommendations.append("Fix all critical validation errors before deployment")
                recommendations.append("Run schema validation in CI/CD pipeline")
            
            # Performance recommendations
            if evaluation.issues_found > 10:
                recommendations.append("Consider simplifying API schema to reduce complexity")
            
            # Version recommendations
            if evaluation.breaking_changes:
                recommendations.append("Increment major version for breaking changes")
            elif evaluation.issues_found == 0:
                recommendations.append("Consider incrementing patch version for bug fixes")
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
        
        return recommendations
    
    def get_evaluation_history(self, limit: int = 10) -> List[SchemaGateEvaluation]:
        """Get recent evaluation history"""
        return self._evaluation_history[-limit:] if self._evaluation_history else []
    
    def get_approval_status(self, evaluation_id: str) -> Optional[Dict[str, Any]]:
        """Get approval status for an evaluation"""
        for evaluation in self._evaluation_history:
            if evaluation.gate_id == evaluation_id:
                return {
                    "approval_required": evaluation.approval_required,
                    "approvals_received": evaluation.approvals_received,
                    "required_approvers": self.config.required_approvers,
                    "approval_deadline": evaluation.approval_deadline,
                    "is_approved": len(evaluation.approvals_received) >= len(self.config.required_approvers)
                }
        return None
    
    async def add_approval(self, evaluation_id: str, approver: str) -> bool:
        """Add approval for an evaluation"""
        for evaluation in self._evaluation_history:
            if evaluation.gate_id == evaluation_id:
                if approver in self.config.required_approvers and approver not in evaluation.approvals_received:
                    evaluation.approvals_received.append(approver)
                    logger.info(f"Approval added by {approver} for evaluation {evaluation_id}")
                    return True
        return False


class SchemaGateManager:
    """Manager for multiple schema quality gates"""
    
    def __init__(self):
        self.gates: Dict[str, SchemaCompatibilityGate] = {}
        self.gate_configs: Dict[str, SchemaGateConfig] = {}
    
    def register_gate(self, config: SchemaGateConfig) -> None:
        """Register a new schema quality gate"""
        gate = SchemaCompatibilityGate(config)
        self.gates[config.gate_id] = gate
        self.gate_configs[config.gate_id] = config
        logger.info(f"Registered schema gate: {config.name}")
    
    def remove_gate(self, gate_id: str) -> None:
        """Remove a schema quality gate"""
        if gate_id in self.gates:
            del self.gates[gate_id]
            del self.gate_configs[gate_id]
            logger.info(f"Removed schema gate: {gate_id}")
    
    async def evaluate_all_gates(
        self,
        current_schema: Dict[str, Any],
        previous_schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, SchemaGateEvaluation]:
        """Evaluate schema against all registered gates"""
        results = {}
        
        for gate_id, gate in self.gates.items():
            try:
                evaluation = await gate.evaluate(current_schema, previous_schema, **kwargs)
                results[gate_id] = evaluation
            except Exception as e:
                logger.error(f"Error evaluating gate {gate_id}: {e}")
                # Create failed evaluation
                results[gate_id] = SchemaGateEvaluation(
                    gate_id=gate_id,
                    result=SchemaGateResult.FAILED,
                    score=0.0,
                    decision_reason=f"Evaluation error: {str(e)}"
                )
        
        return results
    
    def get_overall_result(self, gate_results: Dict[str, SchemaGateEvaluation]) -> SchemaGateResult:
        """Get overall result from all gate evaluations"""
        if not gate_results:
            return SchemaGateResult.FAILED
        
        # If any gate is blocked or failed, overall result is blocked/failed
        for result in gate_results.values():
            if result.result == SchemaGateResult.FAILED:
                return SchemaGateResult.FAILED
            elif result.result == SchemaGateResult.BLOCKED:
                return SchemaGateResult.BLOCKED
        
        # If any gate has warnings, overall result is warning
        for result in gate_results.values():
            if result.result == SchemaGateResult.WARNING:
                return SchemaGateResult.WARNING
        
        # All gates passed
        return SchemaGateResult.PASSED


# Pre-configured gate templates

class StandardSchemaGates:
    """Standard schema quality gate configurations"""
    
    @staticmethod
    def strict_compatibility_gate() -> SchemaGateConfig:
        """Strict compatibility gate - no breaking changes allowed"""
        return SchemaGateConfig(
            gate_id="strict_compatibility",
            name="Strict Compatibility Gate",
            description="Blocks any breaking changes",
            max_breaking_changes=0,
            max_warnings=3,
            max_errors=0,
            allow_field_additions=True,
            allow_field_deprecations=False,
            require_version_increment=True,
            block_on_breaking_changes=True,
            require_manual_approval=False
        )
    
    @staticmethod
    def development_gate() -> SchemaGateConfig:
        """Permissive gate for development environments"""
        return SchemaGateConfig(
            gate_id="development",
            name="Development Gate",
            description="Permissive gate for development",
            max_breaking_changes=5,
            max_warnings=10,
            max_errors=2,
            allow_field_additions=True,
            allow_field_deprecations=True,
            require_version_increment=False,
            block_on_breaking_changes=False,
            require_manual_approval=False
        )
    
    @staticmethod
    def production_gate() -> SchemaGateConfig:
        """Production-ready gate with manual approval"""
        return SchemaGateConfig(
            gate_id="production",
            name="Production Gate",
            description="Production deployment gate with approval",
            max_breaking_changes=1,
            max_warnings=5,
            max_errors=0,
            allow_field_additions=True,
            allow_field_deprecations=True,
            require_version_increment=True,
            block_on_breaking_changes=False,
            require_manual_approval=True,
            required_approvers=["tech_lead", "product_owner"],
            approval_timeout=timedelta(hours=48)
        )


# Factory functions

def create_schema_gate(config: SchemaGateConfig) -> SchemaCompatibilityGate:
    """Create schema compatibility gate"""
    return SchemaCompatibilityGate(config)

def create_schema_gate_manager() -> SchemaGateManager:
    """Create schema gate manager"""
    return SchemaGateManager()