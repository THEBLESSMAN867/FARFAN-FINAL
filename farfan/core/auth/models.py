"""
Authentication models and data structures.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class UserRole(str, Enum):
    """User role enumeration"""
    ADMIN = "admin"
    USER = "user"
    READONLY = "readonly"


class AuthProvider(str, Enum):
    """Authentication provider enumeration"""
    TOKEN = "token"
    GOOGLE_CLOUD_IAM = "google_cloud_iam"


class User(BaseModel):
    """User authentication model"""
    user_id: str = Field(..., description="Unique user identifier")
    email: Optional[str] = Field(None, description="User email address")
    roles: List[UserRole] = Field(default_factory=list, description="User roles")
    permissions: List[str] = Field(default_factory=list, description="User permissions")
    provider: AuthProvider = Field(..., description="Authentication provider")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional user metadata")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="User creation timestamp")
    last_login: Optional[datetime] = Field(None, description="Last login timestamp")
    is_active: bool = Field(default=True, description="Whether user is active")


class AuthContext(BaseModel):
    """Authentication context for requests"""
    user: User = Field(..., description="Authenticated user")
    token: Optional[str] = Field(None, description="Authentication token")
    scopes: List[str] = Field(default_factory=list, description="Token scopes")
    expires_at: Optional[datetime] = Field(None, description="Token expiration time")
    authenticated_at: datetime = Field(default_factory=datetime.utcnow, description="Authentication timestamp")
    
    def has_permission(self, permission: str) -> bool:
        """Check if user has specific permission"""
        return permission in self.user.permissions
    
    def has_role(self, role: UserRole) -> bool:
        """Check if user has specific role"""
        return role in self.user.roles
    
    def is_admin(self) -> bool:
        """Check if user is admin"""
        return self.has_role(UserRole.ADMIN)
    
    def can_read(self) -> bool:
        """Check if user can read resources"""
        return self.has_role(UserRole.READONLY) or self.has_role(UserRole.USER) or self.has_role(UserRole.ADMIN)
    
    def can_write(self) -> bool:
        """Check if user can write resources"""
        return self.has_role(UserRole.USER) or self.has_role(UserRole.ADMIN)


class AuthError(Exception):
    """Base authentication error"""
    def __init__(self, message: str, status_code: int = 401):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class UnauthorizedError(AuthError):
    """Unauthorized access error"""
    def __init__(self, message: str = "Unauthorized access"):
        super().__init__(message, 401)


class ForbiddenError(AuthError):
    """Forbidden access error"""
    def __init__(self, message: str = "Forbidden access"):
        super().__init__(message, 403)


class InvalidTokenError(AuthError):
    """Invalid token error"""
    def __init__(self, message: str = "Invalid authentication token"):
        super().__init__(message, 401)