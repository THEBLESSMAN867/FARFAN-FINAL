"""
Pytest configuration and fixtures for F.A.R.F.A.N tests
"""

import pytest
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import main modules
from farfan.core import *
from farfan.schemas import *


@pytest.fixture
def sample_data():
    """Sample data for testing"""
    return {
        "name": "test_document",
        "description": "Test document for validation",
        "size": 1024,
        "tags": ["test", "sample"]
    }


@pytest.fixture  
def validation_rules():
    """Sample validation rules"""
    from farfan.core.validation import ValidationRule
    return [
        ValidationRule("name", "length", min=3, max=50),
        ValidationRule("size", "range", min=0, max=10000),
        ValidationRule("tags", "type", type=list)
    ]


@pytest.fixture
def mapping_config():
    """Sample mapping configuration"""  
    from farfan.core.mapping import FieldMapping
    return [
        FieldMapping("name", "document_name"),
        FieldMapping("size", "file_size_bytes"),
        FieldMapping("tags", "categories")
    ]