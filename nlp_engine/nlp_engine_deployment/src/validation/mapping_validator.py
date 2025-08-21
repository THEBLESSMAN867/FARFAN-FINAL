"""
Advanced validation logic for DNP question mappings
Ensures data integrity and compliance with DNP standards
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
import logging
from enum import Enum

try:
    from ..mapping.dnp_question_mapping import (
        DNPQuestionMappingSystem, 
        QuestionMapping,
        ValidationResult,
        DNPValueChainPosition,
        DecalogoPoint
    )
except ImportError:
    from mapping.dnp_question_mapping import (
        DNPQuestionMappingSystem, 
        QuestionMapping,
        ValidationResult,
        DNPValueChainPosition,
        DecalogoPoint
    )

logger = logging.getLogger(__name__)


class ValidationSeverity(Enum):
    """Validation error severity levels"""
    CRITICAL = "critical"
    ERROR = "error" 
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationIssue:
    """Represents a specific validation issue"""
    severity: ValidationSeverity
    code: str
    message: str
    affected_items: List[str] = field(default_factory=list)
    recommendation: Optional[str] = None


@dataclass
class ComprehensiveValidationResult:
    """Extended validation result with detailed analysis"""
    is_valid: bool
    overall_score: float
    issues: List[ValidationIssue] = field(default_factory=list)
    statistics: Dict = field(default_factory=dict)
    compliance_metrics: Dict = field(default_factory=dict)


class MappingValidator:
    """Comprehensive validator for DNP question mappings"""
    
    def __init__(self, mapping_system: DNPQuestionMappingSystem):
        self.mapping_system = mapping_system
        self.validation_rules = self._initialize_validation_rules()
    
    def _initialize_validation_rules(self) -> Dict:
        """Initialize validation rules based on DNP standards"""
        return {
            "mandatory_mappings": {
                "all_questions_mapped": "Every question must have Decálogo and value chain mapping",
                "critical_dimensions_covered": "DE1 and DE2 must be fully mapped",
                "value_chain_completeness": "Each Decálogo point must cover full value chain"
            },
            "logical_coherence": {
                "dimension_alignment": "Questions must align with their dimension purpose",
                "value_chain_sequence": "Mappings must respect logical value chain flow",
                "decalogo_relevance": "Questions must be relevant to assigned Decálogo point"
            },
            "coverage_requirements": {
                "decalogo_coverage": "All 11 Decálogo points must be addressed",
                "value_chain_distribution": "Each value chain position must be represented",
                "dimension_balance": "Dimensions must have balanced coverage"
            },
            "quality_standards": {
                "evidence_completeness": "Expected evidence must be detailed and specific",
                "question_clarity": "Questions must be clear and unambiguous",
                "weight_validity": "Question weights must be reasonable and sum correctly"
            }
        }
    
    def validate_comprehensive(self) -> ComprehensiveValidationResult:
        """Perform comprehensive validation of all mappings"""
        result = ComprehensiveValidationResult(is_valid=True, overall_score=0.0)
        
        # Run all validation checks
        result.issues.extend(self._validate_mandatory_mappings())
        result.issues.extend(self._validate_logical_coherence())
        result.issues.extend(self._validate_coverage_requirements())
        result.issues.extend(self._validate_quality_standards())
        
        # Calculate overall validation status
        critical_issues = [i for i in result.issues if i.severity == ValidationSeverity.CRITICAL]
        error_issues = [i for i in result.issues if i.severity == ValidationSeverity.ERROR]
        
        result.is_valid = len(critical_issues) == 0 and len(error_issues) == 0
        result.overall_score = self._calculate_validation_score(result.issues)
        
        # Generate statistics
        result.statistics = self._generate_validation_statistics(result.issues)
        result.compliance_metrics = self._calculate_compliance_metrics()
        
        logger.info(f"Comprehensive validation completed. Score: {result.overall_score:.2f}")
        return result
    
    def _validate_mandatory_mappings(self) -> List[ValidationIssue]:
        """Validate that all mandatory mappings are present"""
        issues = []
        
        # Check all questions have both mappings
        unmapped_questions = []
        for question_id, mapping in self.mapping_system.mappings.items():
            if not mapping.decalogo_point or not mapping.value_chain_position:
                unmapped_questions.append(question_id)
        
        if unmapped_questions:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.CRITICAL,
                code="MISSING_MANDATORY_MAPPINGS",
                message=f"Questions missing Decálogo or value chain mappings: {unmapped_questions}",
                affected_items=unmapped_questions,
                recommendation="Assign both Decálogo point and value chain position to all questions"
            ))
        
        # Check critical dimensions (DE1, DE2) are fully covered
        for dimension in ["DE1", "DE2"]:
            dim_mappings = self.mapping_system.get_mappings_by_dimension(dimension)
            incomplete_mappings = [
                m.question_id for m in dim_mappings 
                if not m.decalogo_point or not m.value_chain_position
            ]
            if incomplete_mappings:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.CRITICAL,
                    code="CRITICAL_DIMENSION_INCOMPLETE",
                    message=f"Critical dimension {dimension} has incomplete mappings",
                    affected_items=incomplete_mappings,
                    recommendation=f"Complete all mappings for {dimension} questions"
                ))
        
        return issues
    
    def _validate_logical_coherence(self) -> List[ValidationIssue]:
        """Validate logical coherence of mappings"""
        issues = []
        
        # Validate dimension-specific mapping logic
        dimension_rules = {
            "DE1": {
                "expected_positions": [DNPValueChainPosition.PRODUCTS, DNPValueChainPosition.RESULTS, DNPValueChainPosition.IMPACTS],
                "rationale": "DE1 focuses on intervention logic from products to impacts"
            },
            "DE2": {
                "expected_positions": [DNPValueChainPosition.INPUTS, DNPValueChainPosition.ACTIVITIES, DNPValueChainPosition.PRODUCTS, DNPValueChainPosition.RESULTS, DNPValueChainPosition.IMPACTS],
                "rationale": "DE2 covers full value chain for thematic inclusion"
            },
            "DE3": {
                "expected_positions": [DNPValueChainPosition.INPUTS, DNPValueChainPosition.ACTIVITIES, DNPValueChainPosition.PRODUCTS, DNPValueChainPosition.RESULTS],
                "rationale": "DE3 focuses on resource planning and implementation"
            },
            "DE4": {
                "expected_positions": [DNPValueChainPosition.INPUTS, DNPValueChainPosition.ACTIVITIES, DNPValueChainPosition.PRODUCTS, DNPValueChainPosition.RESULTS, DNPValueChainPosition.IMPACTS],
                "rationale": "DE4 evaluates complete value chain"
            }
        }
        
        for dimension, rules in dimension_rules.items():
            dim_mappings = self.mapping_system.get_mappings_by_dimension(dimension)
            positions_used = {m.value_chain_position for m in dim_mappings}
            unexpected_positions = positions_used - set(rules["expected_positions"])
            
            if unexpected_positions:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    code="UNEXPECTED_VALUE_CHAIN_POSITION",
                    message=f"Dimension {dimension} uses unexpected value chain positions: {[p.value for p in unexpected_positions]}",
                    affected_items=[dimension],
                    recommendation=f"Review mappings - {rules['rationale']}"
                ))
        
        # Validate question-specific logic
        problematic_mappings = []
        for question_id, mapping in self.mapping_system.mappings.items():
            if self._is_mapping_logically_inconsistent(mapping):
                problematic_mappings.append(question_id)
        
        if problematic_mappings:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="LOGICALLY_INCONSISTENT_MAPPINGS",
                message="Some mappings may be logically inconsistent",
                affected_items=problematic_mappings,
                recommendation="Review question content vs. assigned mappings"
            ))
        
        return issues
    
    def _validate_coverage_requirements(self) -> List[ValidationIssue]:
        """Validate coverage requirements across frameworks"""
        issues = []
        
        # Check Decálogo point coverage
        mapped_points = {m.decalogo_point for m in self.mapping_system.mappings.values()}
        all_points = set(DecalogoPoint)
        missing_points = all_points - mapped_points
        
        if missing_points:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="INCOMPLETE_DECALOGO_COVERAGE",
                message=f"Missing Decálogo points: {[p.name for p in missing_points]}",
                affected_items=[p.name for p in missing_points],
                recommendation="Ensure all 11 Decálogo points have at least one mapped question"
            ))
        
        # Check value chain coverage per Decálogo point
        for point in DecalogoPoint:
            point_mappings = self.mapping_system.get_mappings_by_decalogo_point(point)
            if point_mappings:
                positions_covered = {m.value_chain_position for m in point_mappings}
                # Critical points should have broader coverage
                if point in [DecalogoPoint.VIDA_SEGURIDAD, DecalogoPoint.SALUD, DecalogoPoint.AGUA_AMBIENTE]:
                    if len(positions_covered) < 3:
                        issues.append(ValidationIssue(
                            severity=ValidationSeverity.WARNING,
                            code="INSUFFICIENT_VALUE_CHAIN_COVERAGE",
                            message=f"Critical Decálogo point {point.name} has limited value chain coverage",
                            affected_items=[point.name],
                            recommendation="Expand value chain coverage for critical rights"
                        ))
        
        # Check dimension balance
        dimension_counts = {}
        for mapping in self.mapping_system.mappings.values():
            dimension_counts[mapping.dimension_id] = dimension_counts.get(mapping.dimension_id, 0) + 1
        
        total_questions = len(self.mapping_system.mappings)
        for dimension, count in dimension_counts.items():
            percentage = count / total_questions
            if dimension in ["DE1", "DE2"] and percentage < 0.15:  # Critical dimensions need >=15%
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    code="DIMENSION_UNDER_REPRESENTED",
                    message=f"Critical dimension {dimension} is under-represented ({percentage:.1%})",
                    affected_items=[dimension],
                    recommendation="Ensure critical dimensions have adequate question coverage"
                ))
        
        return issues
    
    def _validate_quality_standards(self) -> List[ValidationIssue]:
        """Validate quality standards for mappings"""
        issues = []
        
        # Check evidence completeness
        insufficient_evidence = []
        for question_id, mapping in self.mapping_system.mappings.items():
            if len(mapping.expected_evidence) < 50:  # Minimum evidence description length
                insufficient_evidence.append(question_id)
        
        if insufficient_evidence:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="INSUFFICIENT_EVIDENCE_DETAIL",
                message="Some questions have insufficient evidence descriptions",
                affected_items=insufficient_evidence,
                recommendation="Provide detailed and specific expected evidence for each question"
            ))
        
        # Check question text clarity
        unclear_questions = []
        for question_id, mapping in self.mapping_system.mappings.items():
            if len(mapping.question_text) < 20 or "?" not in mapping.question_text:
                unclear_questions.append(question_id)
        
        if unclear_questions:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="UNCLEAR_QUESTION_TEXT",
                message="Some questions may be unclear or improperly formatted",
                affected_items=unclear_questions,
                recommendation="Ensure questions are clear, specific, and properly formatted"
            ))
        
        # Validate weights
        invalid_weights = []
        for question_id, mapping in self.mapping_system.mappings.items():
            if not (0.1 <= mapping.weight <= 3.0):  # Reasonable weight range
                invalid_weights.append(question_id)
        
        if invalid_weights:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="INVALID_QUESTION_WEIGHTS",
                message="Some questions have invalid weights",
                affected_items=invalid_weights,
                recommendation="Ensure question weights are between 0.1 and 3.0"
            ))
        
        return issues
    
    def _is_mapping_logically_inconsistent(self, mapping: QuestionMapping) -> bool:
        """Check if a specific mapping is logically inconsistent"""
        # Example logic checks - can be expanded
        question_text = mapping.question_text.lower()
        
        # Check if impact-related questions are mapped to impacts
        if "impacto" in question_text and mapping.value_chain_position != DNPValueChainPosition.IMPACTS:
            return True
        
        # Check if product-related questions are mapped to products
        if "producto" in question_text and mapping.value_chain_position != DNPValueChainPosition.PRODUCTS:
            return True
        
        # Check if budget-related questions in DE3 are properly mapped
        if (mapping.dimension_id == "DE3" and 
            ("presupuesto" in question_text or "recurso" in question_text) and
            mapping.value_chain_position not in [DNPValueChainPosition.INPUTS, DNPValueChainPosition.ACTIVITIES]):
            return True
        
        return False
    
    def _calculate_validation_score(self, issues: List[ValidationIssue]) -> float:
        """Calculate overall validation score based on issues"""
        total_score = 100.0
        
        for issue in issues:
            if issue.severity == ValidationSeverity.CRITICAL:
                total_score -= 20.0
            elif issue.severity == ValidationSeverity.ERROR:
                total_score -= 10.0
            elif issue.severity == ValidationSeverity.WARNING:
                total_score -= 3.0
            # INFO issues don't reduce score
        
        return max(0.0, total_score)
    
    def _generate_validation_statistics(self, issues: List[ValidationIssue]) -> Dict:
        """Generate statistics about validation results"""
        stats = {
            "total_issues": len(issues),
            "by_severity": {},
            "by_code": {},
            "affected_questions": set(),
            "coverage_analysis": {}
        }
        
        for issue in issues:
            # Count by severity
            severity_name = issue.severity.value
            stats["by_severity"][severity_name] = stats["by_severity"].get(severity_name, 0) + 1
            
            # Count by code
            stats["by_code"][issue.code] = stats["by_code"].get(issue.code, 0) + 1
            
            # Track affected questions
            stats["affected_questions"].update(issue.affected_items)
        
        stats["affected_questions"] = len(stats["affected_questions"])
        
        # Coverage analysis
        mapping_stats = self.mapping_system.get_mapping_statistics()
        stats["coverage_analysis"] = {
            "questions_per_decalogo_point": len(mapping_stats["by_decalogo_point"]),
            "questions_per_value_chain_position": len(mapping_stats["by_value_chain_position"]),
            "average_questions_per_dimension": sum(mapping_stats["by_dimension"].values()) / len(mapping_stats["by_dimension"])
        }
        
        return stats
    
    def _calculate_compliance_metrics(self) -> Dict:
        """Calculate compliance metrics with DNP standards"""
        metrics = {}
        
        # Mapping completeness
        total_questions = len(self.mapping_system.mappings)
        fully_mapped = sum(1 for m in self.mapping_system.mappings.values() 
                          if m.decalogo_point and m.value_chain_position)
        metrics["mapping_completeness"] = fully_mapped / total_questions if total_questions > 0 else 0
        
        # Framework coverage
        mapped_points = len({m.decalogo_point for m in self.mapping_system.mappings.values()})
        metrics["decalogo_coverage"] = mapped_points / len(DecalogoPoint)
        
        mapped_positions = len({m.value_chain_position for m in self.mapping_system.mappings.values()})
        metrics["value_chain_coverage"] = mapped_positions / len(DNPValueChainPosition)
        
        # Dimension balance (coefficient of variation)
        dimension_counts = {}
        for mapping in self.mapping_system.mappings.values():
            dimension_counts[mapping.dimension_id] = dimension_counts.get(mapping.dimension_id, 0) + 1
        
        if dimension_counts:
            counts = list(dimension_counts.values())
            mean_count = sum(counts) / len(counts)
            variance = sum((x - mean_count) ** 2 for x in counts) / len(counts)
            std_dev = variance ** 0.5
            metrics["dimension_balance"] = 1.0 - (std_dev / mean_count) if mean_count > 0 else 0
        else:
            metrics["dimension_balance"] = 0
        
        # Overall compliance score
        metrics["overall_compliance"] = (
            metrics["mapping_completeness"] * 0.4 +
            metrics["decalogo_coverage"] * 0.3 +
            metrics["value_chain_coverage"] * 0.2 +
            metrics["dimension_balance"] * 0.1
        )
        
        return metrics
    
    def validate_question_before_use(self, question_id: str) -> bool:
        """Validate a specific question before using it in evaluation pipeline"""
        mapping = self.mapping_system.get_mapping(question_id)
        
        if not mapping:
            logger.error(f"Question {question_id} not found in mapping system")
            return False
        
        # Check mandatory fields
        if not mapping.decalogo_point:
            logger.error(f"Question {question_id} missing Decálogo point assignment")
            return False
        
        if not mapping.value_chain_position:
            logger.error(f"Question {question_id} missing value chain position")
            return False
        
        # Check evidence completeness
        if len(mapping.expected_evidence) < 10:
            logger.warning(f"Question {question_id} has minimal expected evidence")
            return False
        
        logger.info(f"Question {question_id} validation passed")
        return True
    
    def generate_validation_report(self, result: ComprehensiveValidationResult) -> str:
        """Generate human-readable validation report"""
        report = []
        report.append("=== DNP Question Mapping Validation Report ===")
        report.append(f"Overall Score: {result.overall_score:.1f}/100")
        report.append(f"Status: {'PASSED' if result.is_valid else 'FAILED'}")
        report.append("")
        
        # Issues summary
        if result.issues:
            report.append("=== Issues Found ===")
            for issue in sorted(result.issues, key=lambda x: x.severity.value):
                report.append(f"[{issue.severity.value.upper()}] {issue.code}")
                report.append(f"  Message: {issue.message}")
                if issue.affected_items:
                    report.append(f"  Affected: {', '.join(issue.affected_items[:5])}")
                if issue.recommendation:
                    report.append(f"  Recommendation: {issue.recommendation}")
                report.append("")
        
        # Statistics
        if result.statistics:
            report.append("=== Statistics ===")
            report.append(f"Total Issues: {result.statistics['total_issues']}")
            if result.statistics['by_severity']:
                for severity, count in result.statistics['by_severity'].items():
                    report.append(f"  {severity.title()}: {count}")
            report.append("")
        
        # Compliance metrics
        if result.compliance_metrics:
            report.append("=== Compliance Metrics ===")
            for metric, value in result.compliance_metrics.items():
                if isinstance(value, float):
                    report.append(f"{metric.replace('_', ' ').title()}: {value:.1%}")
                else:
                    report.append(f"{metric.replace('_', ' ').title()}: {value}")
        
        return "\n".join(report)