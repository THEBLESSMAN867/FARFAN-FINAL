"""
Tests for the syntax validator module
"""

import os
import tempfile
import pytest
from ingestion_engine.syntax_validator import (
    PythonSyntaxValidator,
    ValidationResult,
    ValidationStatus,
    SyntaxErrorDetails,
    validate_python_file,
    validate_python_code
)


class TestPythonSyntaxValidator:
    """Tests for PythonSyntaxValidator class"""
    
    def setup_method(self):
        """Setup for each test method"""
        self.validator = PythonSyntaxValidator()
    
    def test_valid_python_code(self):
        """Test validation of valid Python code"""
        valid_code = """
def hello_world():
    print("Hello, World!")
    return 42

class TestClass:
    def __init__(self, value):
        self.value = value
    
    def get_value(self):
        return self.value

if __name__ == "__main__":
    obj = TestClass(10)
    print(obj.get_value())
    hello_world()
"""
        result = self.validator.validate_string(valid_code)
        
        assert result.is_valid
        assert result.status == ValidationStatus.VALID
        assert len(result.errors) == 0
    
    def test_invalid_python_code_syntax_error(self):
        """Test validation of Python code with syntax errors"""
        invalid_code = """
def broken_function():
    print("Missing closing parenthesis"
    return None
"""
        result = self.validator.validate_string(invalid_code)
        
        assert not result.is_valid
        assert result.status == ValidationStatus.INVALID
        assert len(result.errors) == 1
        assert result.errors[0].error_type == "SyntaxError"
        assert result.errors[0].line_number > 0
    
    def test_invalid_python_code_indentation_error(self):
        """Test validation of Python code with indentation errors"""
        invalid_code = """
def bad_indentation():
print("This line has bad indentation")
    return None
"""
        result = self.validator.validate_string(invalid_code)
        
        assert not result.is_valid
        assert result.status == ValidationStatus.INVALID
        assert len(result.errors) == 1
        assert result.errors[0].error_type == "SyntaxError"
    
    def test_valid_file_validation(self):
        """Test validation of a valid Python file"""
        valid_content = """
# Valid Python file
import os
import sys

def main():
    print("This is a valid Python file")
    return 0

if __name__ == "__main__":
    sys.exit(main())
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(valid_content)
            f.flush()
            
            try:
                result = self.validator.validate_file(f.name)
                
                assert result.is_valid
                assert result.status == ValidationStatus.VALID
                assert len(result.errors) == 0
                assert result.file_path == f.name
            finally:
                os.unlink(f.name)
    
    def test_invalid_file_validation(self):
        """Test validation of an invalid Python file"""
        invalid_content = """
# Invalid Python file
import os

def broken_function():
    print("Unclosed string literal
    return None
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(invalid_content)
            f.flush()
            
            try:
                result = self.validator.validate_file(f.name)
                
                assert not result.is_valid
                assert result.status == ValidationStatus.INVALID
                assert len(result.errors) == 1
                assert result.errors[0].error_type == "SyntaxError"
            finally:
                os.unlink(f.name)
    
    def test_nonexistent_file(self):
        """Test validation of a non-existent file"""
        result = self.validator.validate_file("/path/that/does/not/exist.py")
        
        assert not result.is_valid
        assert result.status == ValidationStatus.FILE_ERROR
        assert len(result.errors) == 1
        assert result.errors[0].error_type == "FileNotFoundError"
    
    def test_encoding_handling(self):
        """Test handling of different file encodings"""
        # Test UTF-8 with BOM
        content_with_bom = """
# -*- coding: utf-8 -*-
def función_con_acentos():
    return "Hola, múndo!"
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', encoding='utf-8-sig', delete=False) as f:
            f.write(content_with_bom)
            f.flush()
            
            try:
                result = self.validator.validate_file(f.name)
                assert result.is_valid
                assert len(result.warnings) == 1  # Warning about encoding
            finally:
                os.unlink(f.name)
    
    def test_validate_multiple_files(self):
        """Test validation of multiple files"""
        valid_content = "def valid_function(): pass"
        invalid_content = "def invalid_function( pass"
        
        files = []
        try:
            # Create valid file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(valid_content)
                files.append(f.name)
            
            # Create invalid file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(invalid_content)
                files.append(f.name)
            
            results = self.validator.validate_multiple_files(files)
            
            assert len(results) == 2
            assert results[files[0]].is_valid
            assert not results[files[1]].is_valid
            
        finally:
            for file_path in files:
                if os.path.exists(file_path):
                    os.unlink(file_path)
    
    def test_non_python_file_warning(self):
        """Test warning for non-Python files"""
        content = "This is not Python code"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write(content)
            f.flush()
            
            try:
                result = self.validator.validate_file(f.name)
                assert len(result.warnings) > 0
                assert "does not appear to be a Python file" in result.warnings[0]
            finally:
                os.unlink(f.name)
    
    def test_format_result_verbose(self):
        """Test formatting of validation results"""
        invalid_code = 'print("unclosed string'
        result = self.validator.validate_string(invalid_code, "test.py")
        
        formatted = self.validator.format_result(result, verbose=True)
        
        assert "test.py" in formatted
        assert "INVALID" in formatted
        assert "SyntaxError" in formatted
        assert "line" in formatted
    
    def test_format_result_simple(self):
        """Test simple formatting of validation results"""
        valid_code = 'print("valid code")'
        result = self.validator.validate_string(valid_code, "test.py")
        
        formatted = self.validator.format_result(result, verbose=False)
        
        assert "test.py" in formatted
        assert "VALID" in formatted
        assert "✓" in formatted


class TestConvenienceFunctions:
    """Test convenience functions"""
    
    def test_validate_python_file_function(self):
        """Test validate_python_file convenience function"""
        valid_content = "def test(): pass"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(valid_content)
            f.flush()
            
            try:
                result = validate_python_file(f.name)
                assert result.is_valid
                assert isinstance(result, ValidationResult)
            finally:
                os.unlink(f.name)
    
    def test_validate_python_code_function(self):
        """Test validate_python_code convenience function"""
        valid_code = "x = 1 + 2"
        result = validate_python_code(valid_code)
        
        assert result.is_valid
        assert isinstance(result, ValidationResult)
        
        invalid_code = "x = 1 + "
        result = validate_python_code(invalid_code)
        
        assert not result.is_valid
        assert len(result.errors) > 0


class TestEdgeCases:
    """Test edge cases and special scenarios"""
    
    def test_empty_file(self):
        """Test validation of empty Python file"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write("")  # Empty file
            f.flush()
            
            try:
                validator = PythonSyntaxValidator()
                result = validator.validate_file(f.name)
                assert result.is_valid  # Empty files are valid Python
            finally:
                os.unlink(f.name)
    
    def test_only_comments(self):
        """Test validation of file with only comments"""
        comment_only = """
# This is a comment
# Another comment
"""
        validator = PythonSyntaxValidator()
        result = validator.validate_string(comment_only)
        assert result.is_valid
    
    def test_unicode_content(self):
        """Test validation of files with unicode content"""
        unicode_content = """
# -*- coding: utf-8 -*-
def greet():
    return "¡Hola! 你好! こんにちは"

emoji_string = "🐍 Python is awesome! 🚀"
"""
        validator = PythonSyntaxValidator()
        result = validator.validate_string(unicode_content)
        assert result.is_valid
    
    def test_null_bytes_in_file(self):
        """Test handling of null bytes in files"""
        content_with_nulls = "print('hello')\x00print('world')"
        
        validator = PythonSyntaxValidator()
        result = validator.validate_string(content_with_nulls)
        
        assert not result.is_valid
        assert result.status == ValidationStatus.INVALID
        assert len(result.errors) == 1
        assert result.errors[0].error_type == "ValueError"