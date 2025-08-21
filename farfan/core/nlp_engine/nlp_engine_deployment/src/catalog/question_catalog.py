"""
Question Catalog Integration System
Handles importing and managing evaluation questions with mandatory normative mappings
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Union, Any
import json
import csv
import logging
from pathlib import Path
from enum import Enum
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False
    pd = None

try:
    from ..mapping.dnp_question_mapping import (
        DNPQuestionMappingSystem,
        QuestionMapping,
        DNPValueChainPosition,
        DecalogoPoint,
        ValidationResult
    )
    from ..validation.mapping_validator import (
        MappingValidator,
        ComprehensiveValidationResult,
        ValidationSeverity
    )
except ImportError:
    from mapping.dnp_question_mapping import (
        DNPQuestionMappingSystem,
        QuestionMapping,
        DNPValueChainPosition,
        DecalogoPoint,
        ValidationResult
    )
    from validation.mapping_validator import (
        MappingValidator,
        ComprehensiveValidationResult,
        ValidationSeverity
    )

logger = logging.getLogger(__name__)


class ImportFormat(Enum):
    """Supported import formats"""
    JSON = "json"
    CSV = "csv"
    EXCEL = "excel"
    YAML = "yaml"


class ImportStatus(Enum):
    """Import operation status"""
    SUCCESS = "success"
    PARTIAL = "partial" 
    FAILED = "failed"


@dataclass
class ImportResult:
    """Result of question import operation"""
    status: ImportStatus
    imported_count: int
    skipped_count: int
    error_count: int
    validation_result: Optional[ComprehensiveValidationResult] = None
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass 
class QuestionCatalogEntry:
    """Enhanced question catalog entry with normative mappings"""
    question_id: str
    dimension_id: str
    question_text: str
    expected_evidence: str
    decalogo_point: Optional[int] = None
    value_chain_position: Optional[str] = None
    mandatory: bool = True
    weight: float = 1.0
    subdimension: Optional[str] = None
    category: Optional[str] = None
    source: Optional[str] = None
    version: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class QuestionCatalogSystem:
    """System for managing question catalogs with mandatory normative mappings"""
    
    def __init__(self, mapping_system: Optional[DNPQuestionMappingSystem] = None):
        self.mapping_system = mapping_system or DNPQuestionMappingSystem()
        self.validator = MappingValidator(self.mapping_system)
        self.catalog: Dict[str, QuestionCatalogEntry] = {}
        self.import_requirements = self._initialize_import_requirements()
    
    def _initialize_import_requirements(self) -> Dict[str, Any]:
        """Initialize requirements for question imports"""
        return {
            "required_fields": [
                "question_id",
                "dimension_id", 
                "question_text",
                "expected_evidence",
                "decalogo_point",
                "value_chain_position"
            ],
            "optional_fields": [
                "mandatory",
                "weight", 
                "subdimension",
                "category",
                "source",
                "version"
            ],
            "field_validations": {
                "question_id": lambda x: isinstance(x, str) and len(x) > 0,
                "dimension_id": lambda x: x in ["DE1", "DE2", "DE3", "DE4"],
                "decalogo_point": lambda x: isinstance(x, int) and 1 <= x <= 11,
                "value_chain_position": lambda x: x in [pos.value for pos in DNPValueChainPosition],
                "weight": lambda x: isinstance(x, (int, float)) and 0.1 <= x <= 3.0,
                "mandatory": lambda x: isinstance(x, bool)
            },
            "dimension_specific_rules": {
                "DE1": {
                    "allowed_value_chain": ["products", "results", "impacts"],
                    "min_weight": 0.5,
                    "requires_evidence_detail": True
                },
                "DE2": {
                    "allowed_value_chain": ["inputs", "activities", "products", "results", "impacts"],
                    "min_weight": 0.3,
                    "requires_subdimension": True
                },
                "DE3": {
                    "allowed_value_chain": ["inputs", "activities", "products", "results"],
                    "min_weight": 0.5,
                    "budget_related": True
                },
                "DE4": {
                    "allowed_value_chain": ["inputs", "activities", "products", "results", "impacts"],
                    "min_weight": 0.5,
                    "full_chain_coverage": True
                }
            }
        }
    
    def import_questions_from_json(self, filepath: str, validate_immediately: bool = True) -> ImportResult:
        """Import questions from JSON file with mandatory validation"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if isinstance(data, dict) and "questions" in data:
                questions_data = data["questions"]
            elif isinstance(data, list):
                questions_data = data
            else:
                return ImportResult(
                    status=ImportStatus.FAILED,
                    imported_count=0,
                    skipped_count=0,
                    error_count=1,
                    errors=["Invalid JSON structure. Expected list or dict with 'questions' key"]
                )
            
            return self._import_questions_data(questions_data, ImportFormat.JSON, validate_immediately)
            
        except Exception as e:
            logger.error(f"Failed to import questions from {filepath}: {e}")
            return ImportResult(
                status=ImportStatus.FAILED,
                imported_count=0,
                skipped_count=0,
                error_count=1,
                errors=[f"Import failed: {str(e)}"]
            )
    
    def import_questions_from_csv(self, filepath: str, validate_immediately: bool = True) -> ImportResult:
        """Import questions from CSV file with mandatory validation"""
        if not HAS_PANDAS:
            return ImportResult(
                status=ImportStatus.FAILED,
                imported_count=0,
                skipped_count=0,
                error_count=1,
                errors=["pandas is required for CSV import but not installed"]
            )
            
        try:
            df = pd.read_csv(filepath)
            questions_data = df.to_dict('records')
            
            return self._import_questions_data(questions_data, ImportFormat.CSV, validate_immediately)
            
        except Exception as e:
            logger.error(f"Failed to import questions from CSV {filepath}: {e}")
            return ImportResult(
                status=ImportStatus.FAILED,
                imported_count=0,
                skipped_count=0,
                error_count=1,
                errors=[f"CSV import failed: {str(e)}"]
            )
    
    def import_questions_from_excel(self, filepath: str, sheet_name: str = 'questions', 
                                   validate_immediately: bool = True) -> ImportResult:
        """Import questions from Excel file with mandatory validation"""
        if not HAS_PANDAS:
            return ImportResult(
                status=ImportStatus.FAILED,
                imported_count=0,
                skipped_count=0,
                error_count=1,
                errors=["pandas is required for Excel import but not installed"]
            )
            
        try:
            df = pd.read_excel(filepath, sheet_name=sheet_name)
            questions_data = df.to_dict('records')
            
            return self._import_questions_data(questions_data, ImportFormat.EXCEL, validate_immediately)
            
        except Exception as e:
            logger.error(f"Failed to import questions from Excel {filepath}: {e}")
            return ImportResult(
                status=ImportStatus.FAILED,
                imported_count=0,
                skipped_count=0,
                error_count=1,
                errors=[f"Excel import failed: {str(e)}"]
            )
    
    def _import_questions_data(self, questions_data: List[Dict], 
                              format_type: ImportFormat,
                              validate_immediately: bool) -> ImportResult:
        """Core logic for importing question data with validation"""
        result = ImportResult(
            status=ImportStatus.SUCCESS,
            imported_count=0,
            skipped_count=0,
            error_count=0
        )
        
        new_catalog = {}
        new_mappings = {}
        
        for i, question_data in enumerate(questions_data):
            try:
                # Validate required fields
                validation_result = self._validate_question_data(question_data, i)
                if not validation_result.is_valid:
                    result.errors.extend(validation_result.missing_mappings)
                    result.errors.extend(validation_result.invalid_mappings)
                    result.error_count += 1
                    continue
                
                # Create catalog entry
                catalog_entry = self._create_catalog_entry(question_data)
                
                # Create mapping entry
                mapping_entry = self._create_mapping_entry(question_data, catalog_entry)
                
                # Store for batch validation
                new_catalog[catalog_entry.question_id] = catalog_entry
                new_mappings[catalog_entry.question_id] = mapping_entry
                
                result.imported_count += 1
                
            except Exception as e:
                error_msg = f"Row {i+1}: {str(e)}"
                result.errors.append(error_msg)
                result.error_count += 1
                logger.error(error_msg)
        
        # Update systems if we have valid imports
        if result.imported_count > 0:
            # Update catalog
            self.catalog.update(new_catalog)
            
            # Update mapping system
            for question_id, mapping in new_mappings.items():
                self.mapping_system.mappings[question_id] = mapping
            
            # Validate if requested
            if validate_immediately:
                result.validation_result = self.validator.validate_comprehensive()
                if not result.validation_result.is_valid:
                    # Check for critical issues that should fail the import
                    critical_issues = [
                        i for i in result.validation_result.issues 
                        if i.severity == ValidationSeverity.CRITICAL
                    ]
                    if critical_issues:
                        result.status = ImportStatus.FAILED
                        result.errors.extend([f"Critical validation error: {i.message}" for i in critical_issues])
                    else:
                        result.status = ImportStatus.PARTIAL
                        result.warnings.extend([f"Validation warning: {i.message}" for i in result.validation_result.issues])
        
        # Determine final status
        if result.error_count > 0:
            if result.imported_count > 0:
                result.status = ImportStatus.PARTIAL
            else:
                result.status = ImportStatus.FAILED
        
        logger.info(f"Import completed: {result.imported_count} imported, {result.skipped_count} skipped, {result.error_count} errors")
        return result
    
    def _validate_question_data(self, question_data: Dict, row_index: int) -> ValidationResult:
        """Validate individual question data before import"""
        validation_result = ValidationResult(is_valid=True)
        
        # Check required fields
        for field in self.import_requirements["required_fields"]:
            if field not in question_data or question_data[field] is None or question_data[field] == "":
                validation_result.missing_mappings.append(f"Row {row_index+1}: Missing required field '{field}'")
                validation_result.is_valid = False
        
        if not validation_result.is_valid:
            return validation_result
        
        # Validate field values
        for field, validator in self.import_requirements["field_validations"].items():
            if field in question_data and question_data[field] is not None:
                if not validator(question_data[field]):
                    validation_result.invalid_mappings.append(f"Row {row_index+1}: Invalid value for '{field}': {question_data[field]}")
                    validation_result.is_valid = False
        
        # Validate dimension-specific rules
        dimension_id = question_data.get("dimension_id")
        if dimension_id in self.import_requirements["dimension_specific_rules"]:
            rules = self.import_requirements["dimension_specific_rules"][dimension_id]
            
            # Check value chain position
            value_chain_position = question_data.get("value_chain_position")
            if value_chain_position and value_chain_position not in rules.get("allowed_value_chain", []):
                validation_result.invalid_mappings.append(
                    f"Row {row_index+1}: Invalid value chain position '{value_chain_position}' for dimension {dimension_id}"
                )
                validation_result.is_valid = False
            
            # Check minimum weight
            weight = question_data.get("weight", 1.0)
            min_weight = rules.get("min_weight", 0)
            if weight < min_weight:
                validation_result.warnings.append(
                    f"Row {row_index+1}: Weight {weight} is below recommended minimum {min_weight} for {dimension_id}"
                )
            
            # Check evidence detail requirement
            if rules.get("requires_evidence_detail") and len(question_data.get("expected_evidence", "")) < 50:
                validation_result.warnings.append(
                    f"Row {row_index+1}: {dimension_id} requires detailed evidence descriptions (minimum 50 characters)"
                )
        
        return validation_result
    
    def _create_catalog_entry(self, question_data: Dict) -> QuestionCatalogEntry:
        """Create catalog entry from validated question data"""
        return QuestionCatalogEntry(
            question_id=question_data["question_id"],
            dimension_id=question_data["dimension_id"],
            question_text=question_data["question_text"],
            expected_evidence=question_data["expected_evidence"],
            decalogo_point=question_data.get("decalogo_point"),
            value_chain_position=question_data.get("value_chain_position"),
            mandatory=question_data.get("mandatory", True),
            weight=question_data.get("weight", 1.0),
            subdimension=question_data.get("subdimension"),
            category=question_data.get("category"),
            source=question_data.get("source", "imported"),
            version=question_data.get("version", "1.0"),
            metadata={
                k: v for k, v in question_data.items()
                if k not in self.import_requirements["required_fields"] + self.import_requirements["optional_fields"]
            }
        )
    
    def _create_mapping_entry(self, question_data: Dict, catalog_entry: QuestionCatalogEntry) -> QuestionMapping:
        """Create mapping entry from catalog entry"""
        return QuestionMapping(
            question_id=catalog_entry.question_id,
            dimension_id=catalog_entry.dimension_id,
            decalogo_point=DecalogoPoint(catalog_entry.decalogo_point),
            value_chain_position=DNPValueChainPosition(catalog_entry.value_chain_position),
            question_text=catalog_entry.question_text,
            expected_evidence=catalog_entry.expected_evidence,
            mandatory=catalog_entry.mandatory,
            weight=catalog_entry.weight
        )
    
    def validate_catalog_integrity(self) -> ComprehensiveValidationResult:
        """Validate entire catalog integrity"""
        return self.validator.validate_comprehensive()
    
    def validate_question_before_pipeline_use(self, question_id: str) -> bool:
        """Validate specific question before using in evaluation pipeline"""
        # Check if question exists in catalog
        if question_id not in self.catalog:
            logger.error(f"Question {question_id} not found in catalog")
            return False
        
        # Use mapping validator
        return self.validator.validate_question_before_use(question_id)
    
    def get_questions_by_dimension(self, dimension_id: str) -> List[QuestionCatalogEntry]:
        """Get all questions for a specific dimension"""
        return [entry for entry in self.catalog.values() if entry.dimension_id == dimension_id]
    
    def get_questions_by_decalogo_point(self, point: int) -> List[QuestionCatalogEntry]:
        """Get all questions for a specific Decálogo point"""
        return [entry for entry in self.catalog.values() if entry.decalogo_point == point]
    
    def get_questions_by_value_chain_position(self, position: str) -> List[QuestionCatalogEntry]:
        """Get all questions for a specific value chain position"""
        return [entry for entry in self.catalog.values() if entry.value_chain_position == position]
    
    def export_catalog_template(self, filepath: str, format_type: ImportFormat = ImportFormat.CSV):
        """Export template for question catalog import"""
        template_data = {
            "question_id": ["Q1_EXAMPLE", "D1_EXAMPLE", "CV1_EXAMPLE"],
            "dimension_id": ["DE1", "DE2", "DE4"],
            "question_text": [
                "¿El PDT define productos medibles alineados con la prioridad?",
                "Línea base 2023 con fuente citada",
                "Diagnóstico con línea base y brechas claras"
            ],
            "expected_evidence": [
                "Listado exhaustivo de productos concretos y medibles con valor meta cuantificable",
                "Tabla o gráfico con valor de 2023 + referencia",
                "Diagnóstico con datos de línea base y identificación de brechas detalladas"
            ],
            "decalogo_point": [1, 1, 1],
            "value_chain_position": ["products", "inputs", "inputs"],
            "mandatory": [True, True, True],
            "weight": [1.0, 1.0, 1.0],
            "subdimension": ["", "2.1_diagnostico", ""],
            "category": ["logic", "inclusion", "value_chain"],
            "source": ["DNP_Methodology", "DNP_Methodology", "DNP_Methodology"],
            "version": ["1.0", "1.0", "1.0"]
        }
        
        if format_type == ImportFormat.CSV:
            if not HAS_PANDAS:
                logger.error("pandas is required for CSV export but not installed")
                return
            df = pd.DataFrame(template_data)
            df.to_csv(filepath, index=False)
        elif format_type == ImportFormat.EXCEL:
            if not HAS_PANDAS:
                logger.error("pandas is required for Excel export but not installed")
                return
            df = pd.DataFrame(template_data)
            df.to_excel(filepath, index=False, sheet_name='questions')
        elif format_type == ImportFormat.JSON:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump({"questions": [dict(zip(template_data.keys(), values)) 
                                       for values in zip(*template_data.values())]}, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Template exported to {filepath}")
    
    def generate_import_report(self, import_result: ImportResult) -> str:
        """Generate human-readable import report"""
        report = []
        report.append("=== Question Catalog Import Report ===")
        report.append(f"Status: {import_result.status.value.upper()}")
        report.append(f"Imported: {import_result.imported_count}")
        report.append(f"Skipped: {import_result.skipped_count}")
        report.append(f"Errors: {import_result.error_count}")
        report.append("")
        
        if import_result.errors:
            report.append("=== Errors ===")
            for error in import_result.errors[:10]:  # Limit to first 10 errors
                report.append(f"• {error}")
            if len(import_result.errors) > 10:
                report.append(f"... and {len(import_result.errors) - 10} more errors")
            report.append("")
        
        if import_result.warnings:
            report.append("=== Warnings ===")
            for warning in import_result.warnings[:5]:  # Limit to first 5 warnings
                report.append(f"• {warning}")
            if len(import_result.warnings) > 5:
                report.append(f"... and {len(import_result.warnings) - 5} more warnings")
            report.append("")
        
        if import_result.validation_result:
            report.append("=== Validation Results ===")
            report.append(f"Overall Score: {import_result.validation_result.overall_score:.1f}/100")
            report.append(f"Valid: {'Yes' if import_result.validation_result.is_valid else 'No'}")
            
            if import_result.validation_result.compliance_metrics:
                report.append("\n=== Compliance Metrics ===")
                for metric, value in import_result.validation_result.compliance_metrics.items():
                    if isinstance(value, float):
                        report.append(f"{metric.replace('_', ' ').title()}: {value:.1%}")
        
        return "\n".join(report)
    
    def get_catalog_statistics(self) -> Dict[str, Any]:
        """Get comprehensive catalog statistics"""
        stats = {
            "total_questions": len(self.catalog),
            "by_dimension": {},
            "by_decalogo_point": {},
            "by_value_chain_position": {},
            "by_mandatory": {"true": 0, "false": 0},
            "weight_distribution": {"min": 0, "max": 0, "avg": 0},
            "completeness": {
                "with_mappings": 0,
                "missing_decalogo": 0,
                "missing_value_chain": 0
            }
        }
        
        if not self.catalog:
            return stats
        
        weights = []
        for entry in self.catalog.values():
            # Count by dimension
            stats["by_dimension"][entry.dimension_id] = stats["by_dimension"].get(entry.dimension_id, 0) + 1
            
            # Count by Decálogo point
            if entry.decalogo_point:
                stats["by_decalogo_point"][entry.decalogo_point] = stats["by_decalogo_point"].get(entry.decalogo_point, 0) + 1
            else:
                stats["completeness"]["missing_decalogo"] += 1
            
            # Count by value chain position
            if entry.value_chain_position:
                stats["by_value_chain_position"][entry.value_chain_position] = stats["by_value_chain_position"].get(entry.value_chain_position, 0) + 1
            else:
                stats["completeness"]["missing_value_chain"] += 1
            
            # Count by mandatory
            stats["by_mandatory"]["true" if entry.mandatory else "false"] += 1
            
            # Collect weights
            weights.append(entry.weight)
            
            # Count complete mappings
            if entry.decalogo_point and entry.value_chain_position:
                stats["completeness"]["with_mappings"] += 1
        
        # Weight statistics
        if weights:
            stats["weight_distribution"]["min"] = min(weights)
            stats["weight_distribution"]["max"] = max(weights)
            stats["weight_distribution"]["avg"] = sum(weights) / len(weights)
        
        return stats