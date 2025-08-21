"""
Authentication utilities and helper functions.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import secrets
import hashlib

from .models import User, UserRole, AuthProvider
from .providers import TokenAuthProvider


class TokenGenerator:
    """Utility class for generating authentication tokens"""
    
    @staticmethod
    def generate_api_key(length: int = 32) -> str:
        """Generate a secure API key"""
        return secrets.token_urlsafe(length)
    
    @staticmethod
    def generate_secret_key(length: int = 64) -> str:
        """Generate a secure secret key"""
        return secrets.token_urlsafe(length)
    
    @staticmethod
    def create_test_token(
        provider: TokenAuthProvider,
        user_id: str = "test_user",
        email: str = "test@example.com",
        roles: List[UserRole] = None,
        permissions: List[str] = None,
        expires_in: int = 3600
    ) -> str:
        """Create a test token for development"""
        if roles is None:
            roles = [UserRole.USER]
        if permissions is None:
            permissions = ["pdt:read", "pdt:write"]
        
        return provider.create_token(
            user_id=user_id,
            email=email,
            roles=roles,
            permissions=permissions,
            expires_in=expires_in
        )


class AuthUtils:
    """General authentication utilities"""
    
    @staticmethod
    def hash_token(token: str) -> str:
        """Hash a token for storage"""
        return hashlib.sha256(token.encode()).hexdigest()
    
    @staticmethod
    def create_admin_user(user_id: str, email: str) -> User:
        """Create an admin user"""
        return User(
            user_id=user_id,
            email=email,
            roles=[UserRole.ADMIN],
            permissions=[
                "pdt:read",
                "pdt:write",
                "pdt:delete",
                "system:admin",
                "users:manage"
            ],
            provider=AuthProvider.TOKEN,
            is_active=True
        )
    
    @staticmethod
    def create_regular_user(user_id: str, email: str) -> User:
        """Create a regular user"""
        return User(
            user_id=user_id,
            email=email,
            roles=[UserRole.USER],
            permissions=[
                "pdt:read",
                "pdt:write"
            ],
            provider=AuthProvider.TOKEN,
            is_active=True
        )
    
    @staticmethod
    def create_readonly_user(user_id: str, email: str) -> User:
        """Create a readonly user"""
        return User(
            user_id=user_id,
            email=email,
            roles=[UserRole.READONLY],
            permissions=["pdt:read"],
            provider=AuthProvider.TOKEN,
            is_active=True
        )
    
    @staticmethod
    def check_token_expiry(expires_at: Optional[datetime]) -> bool:
        """Check if a token has expired"""
        if not expires_at:
            return False
        return datetime.utcnow() > expires_at
    
    @staticmethod
    def get_permission_hierarchy() -> Dict[UserRole, List[str]]:
        """Get the permission hierarchy for different roles"""
        return {
            UserRole.READONLY: ["pdt:read"],
            UserRole.USER: ["pdt:read", "pdt:write"],
            UserRole.ADMIN: [
                "pdt:read",
                "pdt:write",
                "pdt:delete",
                "system:admin",
                "users:manage"
            ]
        }