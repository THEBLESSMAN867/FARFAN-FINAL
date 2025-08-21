"""
Common utilities and helper functions
"""

import hashlib
from pathlib import Path
from typing import Dict, Any, Optional, List


def generate_hash(content: bytes) -> str:
    """Generate SHA256 hash of content"""
    return hashlib.sha256(content).hexdigest()


def ensure_path_exists(path: Path) -> None:
    """Ensure directory path exists"""
    path.mkdir(parents=True, exist_ok=True)


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe filesystem operations"""
    import re
    return re.sub(r'[^\w\-_\.]', '_', filename)


def deep_merge_dicts(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
    """Deep merge two dictionaries"""
    result = dict1.copy()
    for key, value in dict2.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_dicts(result[key], value)
        else:
            result[key] = value
    return result