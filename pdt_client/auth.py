"""
Authentication providers for the PDT client library.
"""

import time
from abc import ABC, abstractmethod
from typing import Dict, Optional, Any
from dataclasses import dataclass

try:
    from google.auth import default as google_default_credentials
    from google.auth.transport.requests import Request as GoogleRequest
    from google.oauth2 import service_account
    GOOGLE_AUTH_AVAILABLE = True
except ImportError:
    GOOGLE_AUTH_AVAILABLE = False


@dataclass
class AuthConfig:
    """Configuration for authentication providers."""
    auth_type: str
    token: Optional[str] = None
    service_account_path: Optional[str] = None
    project_id: Optional[str] = None
    scopes: Optional[list] = None


class AuthProvider(ABC):
    """Base class for authentication providers."""
    
    @abstractmethod
    def get_headers(self) -> Dict[str, str]:
        """Get authentication headers for requests."""
        pass
    
    @abstractmethod
    def refresh_if_needed(self) -> None:
        """Refresh credentials if needed."""
        pass


class TokenAuth(AuthProvider):
    """Token-based authentication provider."""
    
    def __init__(self, token: str):
        self.token = token
    
    def get_headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}
    
    def refresh_if_needed(self) -> None:
        """No refresh needed for static tokens."""
        pass


class GoogleCloudAuth(AuthProvider):
    """Google Cloud authentication provider."""
    
    def __init__(
        self, 
        service_account_path: Optional[str] = None,
        project_id: Optional[str] = None,
        scopes: Optional[list] = None
    ):
        if not GOOGLE_AUTH_AVAILABLE:
            raise ImportError(
                "Google Cloud authentication requires 'google-auth' package. "
                "Install with: pip install google-auth"
            )
        
        self.service_account_path = service_account_path
        self.project_id = project_id
        self.scopes = scopes or ['https://www.googleapis.com/auth/cloud-platform']
        
        self._credentials = None
        self._token_expiry = 0
        self._refresh_credentials()
    
    def _refresh_credentials(self):
        """Refresh Google Cloud credentials."""
        if self.service_account_path:
            self._credentials = service_account.Credentials.from_service_account_file(
                self.service_account_path,
                scopes=self.scopes
            )
        else:
            self._credentials, _ = google_default_credentials(scopes=self.scopes)
        
        # Get fresh token
        request = GoogleRequest()
        self._credentials.refresh(request)
        self._token_expiry = time.time() + 3600  # Assume 1 hour expiry
    
    def get_headers(self) -> Dict[str, str]:
        self.refresh_if_needed()
        return {"Authorization": f"Bearer {self._credentials.token}"}
    
    def refresh_if_needed(self) -> None:
        """Refresh credentials if they're about to expire."""
        if time.time() >= (self._token_expiry - 300):  # Refresh 5 minutes early
            self._refresh_credentials()


class NoAuth(AuthProvider):
    """No authentication provider."""
    
    def get_headers(self) -> Dict[str, str]:
        return {}
    
    def refresh_if_needed(self) -> None:
        pass