"""
Authentication and authorization module for PDT ingestion engine.
"""

from .middleware import (
    AuthMiddleware, 
    require_auth, 
    get_auth_context,
    require_roles,
    require_permissions,
    admin_required,
    user_required,
    readonly_required
)
from .providers import TokenAuthProvider, GoogleCloudIAMProvider, AuthProviderFactory
from .models import (
    User, 
    AuthContext, 
    UserRole, 
    AuthProvider,
    AuthError,
    UnauthorizedError,
    ForbiddenError,
    InvalidTokenError
)
from .utils import TokenGenerator, AuthUtils

__all__ = [
    # Middleware and decorators
    'AuthMiddleware',
    'require_auth',
    'get_auth_context',
    'require_roles',
    'require_permissions',
    'admin_required',
    'user_required',
    'readonly_required',
    
    # Providers
    'TokenAuthProvider',
    'GoogleCloudIAMProvider', 
    'AuthProviderFactory',
    
    # Models and enums
    'User',
    'AuthContext',
    'UserRole',
    'AuthProvider',
    
    # Exceptions
    'AuthError',
    'UnauthorizedError',
    'ForbiddenError',
    'InvalidTokenError',
    
    # Utilities
    'TokenGenerator',
    'AuthUtils'
]