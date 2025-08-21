"""
Exception classes for the PDT client library.
"""

from typing import Optional, Dict, Any, List


class PDTClientError(Exception):
    """Base exception for PDT client errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class PDTAPIError(PDTClientError):
    """Exception raised for API-level errors."""
    
    def __init__(
        self, 
        message: str, 
        status_code: int, 
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, details)
        self.status_code = status_code
        self.error_code = error_code


class PDTValidationError(PDTClientError):
    """Exception raised for validation errors."""
    
    def __init__(
        self, 
        message: str, 
        validation_errors: Optional[List[Dict[str, str]]] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, details)
        self.validation_errors = validation_errors or []


class PDTTimeoutError(PDTClientError):
    """Exception raised when operations timeout."""
    pass


class PDTAuthenticationError(PDTClientError):
    """Exception raised for authentication failures."""
    pass


class PDTNetworkError(PDTClientError):
    """Exception raised for network-related failures."""
    pass