"""
Syntax validation utility using AST parsing for Python files.
Safely checks Python syntax without executing code.
"""

import ast
import os
from typing import Dict, List, Optional, NamedTuple
from dataclasses import dataclass
from enum import Enum


class ValidationStatus(Enum):
    """Status of syntax validation"""
    VALID = "valid"
    INVALID = "invalid"
    FILE_ERROR = "file_error"


@dataclass
class SyntaxErrorDetails:
    """Details about a syntax error"""
    line_number: int
    column: Optional[int]
    error_type: str
    message: str
    text: Optional[str] = None


@dataclass
class ValidationResult:
    """Result of syntax validation"""
    status: ValidationStatus
    file_path: str
    errors: List[SyntaxErrorDetails]
    warnings: List[str]
    
    @property
    def is_valid(self) -> bool:
        """Check if the file has valid syntax"""
        return self.status == ValidationStatus.VALID
    
    @property
    def has_errors(self) -> bool:
        """Check if there are syntax errors"""
        return len(self.errors) > 0


class PythonSyntaxValidator:
    """Python syntax validator using AST parsing"""
    
    def __init__(self, encoding: str = 'utf-8'):
        """
        Initialize the validator
        
        Args:
            encoding: Default encoding for reading files
        """
        self.encoding = encoding
        self.supported_encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
    
    def validate_file(self, file_path: str) -> ValidationResult:
        """
        Validate Python syntax of a file using AST parsing
        
        Args:
            file_path: Path to the Python file to validate
            
        Returns:
            ValidationResult with syntax validation details
        """
        # Initialize result
        result = ValidationResult(
            status=ValidationStatus.VALID,
            file_path=file_path,
            errors=[],
            warnings=[]
        )
        
        # Check if file exists
        if not os.path.exists(file_path):
            result.status = ValidationStatus.FILE_ERROR
            result.errors.append(SyntaxErrorDetails(
                line_number=0,
                column=None,
                error_type="FileNotFoundError",
                message=f"File not found: {file_path}"
            ))
            return result
        
        # Check if it's a Python file
        if not self._is_python_file(file_path):
            result.warnings.append(f"File does not appear to be a Python file: {file_path}")
        
        # Try to read the file with different encodings
        source_code, encoding_used = self._read_file_with_encoding(file_path)
        if source_code is None:
            result.status = ValidationStatus.FILE_ERROR
            result.errors.append(SyntaxErrorDetails(
                line_number=0,
                column=None,
                error_type="EncodingError",
                message=f"Could not read file with supported encodings: {', '.join(self.supported_encodings)}"
            ))
            return result
        
        if encoding_used != self.encoding:
            result.warnings.append(f"File read with encoding '{encoding_used}' instead of default '{self.encoding}'")
        
        # Parse the AST
        try:
            # Parse the source code into AST
            ast.parse(source_code, filename=file_path)
            
        except SyntaxError as e:
            # Handle syntax errors
            result.status = ValidationStatus.INVALID
            result.errors.append(SyntaxErrorDetails(
                line_number=e.lineno or 0,
                column=e.offset,
                error_type="SyntaxError",
                message=str(e.msg) if e.msg else "Syntax error",
                text=e.text
            ))
            
        except ValueError as e:
            # Handle other parsing errors (like null bytes)
            result.status = ValidationStatus.INVALID
            result.errors.append(SyntaxErrorDetails(
                line_number=0,
                column=None,
                error_type="ValueError",
                message=str(e)
            ))
            
        except Exception as e:
            # Handle unexpected errors
            result.status = ValidationStatus.FILE_ERROR
            result.errors.append(SyntaxErrorDetails(
                line_number=0,
                column=None,
                error_type=type(e).__name__,
                message=f"Unexpected error during parsing: {str(e)}"
            ))
        
        return result
    
    def validate_string(self, source_code: str, filename: str = "<string>") -> ValidationResult:
        """
        Validate Python syntax from a string
        
        Args:
            source_code: Python source code as string
            filename: Optional filename for error reporting
            
        Returns:
            ValidationResult with syntax validation details
        """
        result = ValidationResult(
            status=ValidationStatus.VALID,
            file_path=filename,
            errors=[],
            warnings=[]
        )
        
        try:
            # Parse the source code into AST
            ast.parse(source_code, filename=filename)
            
        except SyntaxError as e:
            result.status = ValidationStatus.INVALID
            result.errors.append(SyntaxErrorDetails(
                line_number=e.lineno or 0,
                column=e.offset,
                error_type="SyntaxError",
                message=str(e.msg) if e.msg else "Syntax error",
                text=e.text
            ))
            
        except ValueError as e:
            result.status = ValidationStatus.INVALID
            result.errors.append(SyntaxErrorDetails(
                line_number=0,
                column=None,
                error_type="ValueError",
                message=str(e)
            ))
            
        except Exception as e:
            result.status = ValidationStatus.FILE_ERROR
            result.errors.append(SyntaxErrorDetails(
                line_number=0,
                column=None,
                error_type=type(e).__name__,
                message=f"Unexpected error during parsing: {str(e)}"
            ))
        
        return result
    
    def validate_multiple_files(self, file_paths: List[str]) -> Dict[str, ValidationResult]:
        """
        Validate syntax of multiple Python files
        
        Args:
            file_paths: List of paths to Python files
            
        Returns:
            Dictionary mapping file paths to validation results
        """
        results = {}
        for file_path in file_paths:
            results[file_path] = self.validate_file(file_path)
        return results
    
    def _is_python_file(self, file_path: str) -> bool:
        """
        Check if a file appears to be a Python file
        
        Args:
            file_path: Path to the file
            
        Returns:
            True if it appears to be a Python file
        """
        # Check extension
        if file_path.endswith(('.py', '.pyw', '.pyi')):
            return True
        
        # Check shebang for files without extension
        try:
            with open(file_path, 'rb') as f:
                first_line = f.readline().decode('utf-8', errors='ignore')
                if first_line.startswith('#!') and 'python' in first_line.lower():
                    return True
        except (OSError, UnicodeDecodeError):
            pass
        
        return False
    
    def _read_file_with_encoding(self, file_path: str) -> tuple[Optional[str], Optional[str]]:
        """
        Try to read a file with different encodings
        
        Args:
            file_path: Path to the file
            
        Returns:
            Tuple of (content, encoding_used) or (None, None) if failed
        """
        for encoding in self.supported_encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return f.read(), encoding
            except (UnicodeDecodeError, OSError):
                continue
        
        return None, None
    
    def format_result(self, result: ValidationResult, verbose: bool = False) -> str:
        """
        Format validation result as a human-readable string
        
        Args:
            result: ValidationResult to format
            verbose: Include detailed information
            
        Returns:
            Formatted string representation
        """
        lines = []
        
        # Header
        status_symbol = "✓" if result.is_valid else "✗"
        lines.append(f"{status_symbol} {result.file_path}: {result.status.value.upper()}")
        
        # Errors
        if result.errors:
            lines.append("  Syntax Errors:")
            for error in result.errors:
                location = f"line {error.line_number}"
                if error.column is not None:
                    location += f", column {error.column}"
                
                lines.append(f"    {error.error_type} at {location}: {error.message}")
                
                if verbose and error.text:
                    lines.append(f"      >>> {error.text.strip()}")
        
        # Warnings
        if result.warnings and verbose:
            lines.append("  Warnings:")
            for warning in result.warnings:
                lines.append(f"    {warning}")
        
        return "\n".join(lines)


def validate_python_file(file_path: str) -> ValidationResult:
    """
    Convenience function to validate a single Python file
    
    Args:
        file_path: Path to the Python file
        
    Returns:
        ValidationResult
    """
    validator = PythonSyntaxValidator()
    return validator.validate_file(file_path)


def validate_python_code(source_code: str, filename: str = "<string>") -> ValidationResult:
    """
    Convenience function to validate Python code from string
    
    Args:
        source_code: Python source code
        filename: Optional filename for error reporting
        
    Returns:
        ValidationResult
    """
    validator = PythonSyntaxValidator()
    return validator.validate_string(source_code, filename)