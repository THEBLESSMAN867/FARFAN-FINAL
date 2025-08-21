"""
Validation utilities for data validation and quality checks
"""

from typing import Dict, Any, List, Optional, Union, Callable
from dataclasses import dataclass
from abc import ABC, abstractmethod
import re
from datetime import datetime


@dataclass
class ValidationResult:
    """Result of validation operation"""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    
    def add_error(self, message: str):
        """Add an error message"""
        self.errors.append(message)
        self.is_valid = False
    
    def add_warning(self, message: str):
        """Add a warning message"""
        self.warnings.append(message)


@dataclass 
class ValidationRule:
    """Represents a validation rule"""
    field_name: str
    rule_type: str
    parameters: Dict[str, Any]
    required: bool = True
    error_message: Optional[str] = None


class Validator(ABC):
    """Abstract base validator"""
    
    @abstractmethod
    def validate(self, data: Dict[str, Any], 
                rules: List[ValidationRule]) -> ValidationResult:
        """Validate data against rules"""
        pass


class SimpleValidator(Validator):
    """Simple implementation of validator"""
    
    def validate(self, data: Dict[str, Any], 
                rules: List[ValidationRule]) -> ValidationResult:
        """Validate data using provided rules"""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        
        for rule in rules:
            try:
                self._validate_field(data, rule, result)
            except Exception as e:
                result.add_error(f"Validation error for {rule.field_name}: {e}")
        
        return result
    
    def _validate_field(self, data: Dict[str, Any], 
                       rule: ValidationRule, result: ValidationResult):
        """Validate a single field"""
        field_value = data.get(rule.field_name)
        
        # Check required fields
        if rule.required and (field_value is None or field_value == ""):
            result.add_error(rule.error_message or 
                           f"Required field {rule.field_name} is missing")
            return
        
        if field_value is None:
            return
        
        # Apply validation based on rule type
        if rule.rule_type == "type":
            self._validate_type(field_value, rule, result)
        elif rule.rule_type == "range":
            self._validate_range(field_value, rule, result)
        elif rule.rule_type == "length":
            self._validate_length(field_value, rule, result)
        elif rule.rule_type == "regex":
            self._validate_regex(field_value, rule, result)
        elif rule.rule_type == "enum":
            self._validate_enum(field_value, rule, result)
        elif rule.rule_type == "custom":
            self._validate_custom(field_value, rule, result)
    
    def _validate_type(self, value: Any, rule: ValidationRule, result: ValidationResult):
        """Validate value type"""
        expected_type = rule.parameters.get("type")
        if not isinstance(value, expected_type):
            result.add_error(f"Field {rule.field_name} must be of type {expected_type.__name__}")
    
    def _validate_range(self, value: Union[int, float], 
                       rule: ValidationRule, result: ValidationResult):
        """Validate numeric range"""
        min_val = rule.parameters.get("min")
        max_val = rule.parameters.get("max")
        
        if min_val is not None and value < min_val:
            result.add_error(f"Field {rule.field_name} must be >= {min_val}")
        if max_val is not None and value > max_val:
            result.add_error(f"Field {rule.field_name} must be <= {max_val}")
    
    def _validate_length(self, value: str, rule: ValidationRule, result: ValidationResult):
        """Validate string length"""
        min_len = rule.parameters.get("min", 0)
        max_len = rule.parameters.get("max")
        
        if len(value) < min_len:
            result.add_error(f"Field {rule.field_name} must have at least {min_len} characters")
        if max_len is not None and len(value) > max_len:
            result.add_error(f"Field {rule.field_name} must have at most {max_len} characters")
    
    def _validate_regex(self, value: str, rule: ValidationRule, result: ValidationResult):
        """Validate using regex pattern"""
        pattern = rule.parameters.get("pattern")
        if not re.match(pattern, value):
            result.add_error(f"Field {rule.field_name} does not match required format")
    
    def _validate_enum(self, value: Any, rule: ValidationRule, result: ValidationResult):
        """Validate against allowed values"""
        allowed_values = rule.parameters.get("values", [])
        if value not in allowed_values:
            result.add_error(f"Field {rule.field_name} must be one of: {allowed_values}")
    
    def _validate_custom(self, value: Any, rule: ValidationRule, result: ValidationResult):
        """Validate using custom function"""
        custom_fn = rule.parameters.get("function")
        if custom_fn and not custom_fn(value):
            result.add_error(rule.error_message or 
                           f"Field {rule.field_name} failed custom validation")


class DataValidator:
    """Main data validation utility class"""
    
    def __init__(self, validator: Validator = None):
        self.validator = validator or SimpleValidator()
    
    def create_rule(self, field_name: str, rule_type: str, **kwargs) -> ValidationRule:
        """Create a validation rule"""
        return ValidationRule(
            field_name=field_name,
            rule_type=rule_type,
            parameters=kwargs,
            required=kwargs.pop("required", True),
            error_message=kwargs.pop("error_message", None)
        )
    
    def validate_data(self, data: Dict[str, Any], 
                     rules: List[ValidationRule]) -> ValidationResult:
        """Validate data against rules"""
        return self.validator.validate(data, rules)
    
    def validate_batch(self, data_list: List[Dict[str, Any]], 
                      rules: List[ValidationRule]) -> List[ValidationResult]:
        """Validate a batch of data items"""
        return [self.validate_data(item, rules) for item in data_list]


# Common validation functions
def is_email(value: str) -> bool:
    """Check if value is valid email"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, value))


def is_url(value: str) -> bool:
    """Check if value is valid URL"""
    pattern = r'^https?://[^\s/$.?#].[^\s]*$'
    return bool(re.match(pattern, value))


def is_positive(value: Union[int, float]) -> bool:
    """Check if numeric value is positive"""
    return value > 0


def is_non_negative(value: Union[int, float]) -> bool:
    """Check if numeric value is non-negative"""
    return value >= 0


# Default validator instance
default_validator = DataValidator()

__all__ = [
    "ValidationResult",
    "ValidationRule",
    "Validator",
    "SimpleValidator", 
    "DataValidator",
    "default_validator",
    "is_email",
    "is_url",
    "is_positive",
    "is_non_negative"
]