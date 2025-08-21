"""
Centralized contract registry using FastAPI's OpenAPI specification generation
combined with Ray's service discovery for microservices interface management.

This module provides a centralized registry for service contracts, enabling
dynamic service discovery and schema compatibility validation.
"""

from .service_registry import *
from .contract_registry import *
from .ray_discovery import *
from .compatibility import *