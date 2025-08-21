"""
PDT Ingestion Engine Python Client Library

A comprehensive client library for interacting with the PDT processing API,
providing type-safe methods for document processing, model training, and system monitoring.
"""

from .client import PDTClient
from .exceptions import PDTClientError, PDTAPIError, PDTValidationError
from .auth import AuthConfig, TokenAuth, GoogleCloudAuth

__version__ = "1.0.0"
__all__ = [
    "PDTClient",
    "PDTClientError", 
    "PDTAPIError",
    "PDTValidationError",
    "AuthConfig",
    "TokenAuth", 
    "GoogleCloudAuth"
]