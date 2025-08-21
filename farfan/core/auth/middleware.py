"""
Authentication middleware for FastAPI applications.
"""

import asyncio
from typing import Optional, List, Callable, Union
from fastapi import Request, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from functools import wraps

from .models import AuthContext, UnauthorizedError, ForbiddenError, UserRole
from .providers import BaseAuthProvider, TokenAuthProvider, GoogleCloudIAMProvider, AuthProviderFactory


class AuthMiddleware:
    """Authentication middleware for FastAPI"""
    
    def __init__(
        self,
        primary_provider: BaseAuthProvider,
        fallback_providers: Optional[List[BaseAuthProvider]] = None,
        excluded_paths: Optional[List[str]] = None
    ):
        self.primary_provider = primary_provider
        self.fallback_providers = fallback_providers or []
        self.excluded_paths = excluded_paths or []
        self.security = HTTPBearer(auto_error=False)
    
    async def __call__(self, request: Request):
        """Middleware execution"""
        # Check if path is excluded from authentication
        if self._is_excluded_path(request.url.path):
            return
        
        # Get authorization credentials
        credentials = await self.security(request)
        
        if not credentials:
            raise HTTPException(status_code=401, detail="Authentication required")
        
        try:
            # Try primary provider first
            auth_context = await self.primary_provider.authenticate(credentials.credentials)
            
            # Store auth context in request state
            request.state.auth_context = auth_context
            
        except (UnauthorizedError, ForbiddenError):
            # Try fallback providers
            auth_context = None
            for provider in self.fallback_providers:
                try:
                    auth_context = await provider.authenticate(credentials.credentials)
                    request.state.auth_context = auth_context
                    break
                except (UnauthorizedError, ForbiddenError):
                    continue
            
            if not auth_context:
                raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    
    def _is_excluded_path(self, path: str) -> bool:
        """Check if path is excluded from authentication"""
        for excluded_path in self.excluded_paths:
            if path.startswith(excluded_path):
                return True
        return False


# Dependency injection for authentication
security = HTTPBearer(auto_error=False)


async def get_auth_context(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> AuthContext:
    """Get authentication context from request"""
    # Check if auth context is already set by middleware
    if hasattr(request.state, 'auth_context'):
        return request.state.auth_context
    
    # If no middleware, try to authenticate directly
    if not credentials:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    # This should be configured with your auth provider
    # For now, raise an error indicating middleware should be used
    raise HTTPException(
        status_code=500,
        detail="Authentication middleware not properly configured"
    )


def require_auth(
    roles: Optional[List[UserRole]] = None,
    permissions: Optional[List[str]] = None
):
    """Decorator to require authentication and optionally specific roles/permissions"""
    
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Find the auth_context parameter
            auth_context = None
            for arg in args:
                if isinstance(arg, AuthContext):
                    auth_context = arg
                    break
            
            # If not found in args, look in kwargs
            if not auth_context:
                auth_context = kwargs.get('auth_context')
            
            # If still not found, try to get from request
            if not auth_context:
                for arg in args:
                    if hasattr(arg, '__class__') and arg.__class__.__name__ == 'Request':
                        if hasattr(arg.state, 'auth_context'):
                            auth_context = arg.state.auth_context
                            break
            
            if not auth_context:
                raise HTTPException(status_code=401, detail="Authentication required")
            
            # Check roles if specified
            if roles:
                user_roles = auth_context.user.roles
                if not any(role in user_roles for role in roles):
                    raise HTTPException(
                        status_code=403,
                        detail=f"Insufficient privileges. Required roles: {[r.value for r in roles]}"
                    )
            
            # Check permissions if specified
            if permissions:
                user_permissions = auth_context.user.permissions
                missing_permissions = [p for p in permissions if p not in user_permissions]
                if missing_permissions:
                    raise HTTPException(
                        status_code=403,
                        detail=f"Missing permissions: {missing_permissions}"
                    )
            
            # Call the original function
            if asyncio.iscoroutinefunction(func):
                return await func(*args, **kwargs)
            else:
                return func(*args, **kwargs)
        
        return wrapper
    return decorator


def require_roles(*roles: UserRole):
    """Decorator to require specific roles"""
    return require_auth(roles=list(roles))


def require_permissions(*permissions: str):
    """Decorator to require specific permissions"""
    return require_auth(permissions=list(permissions))


def admin_required():
    """Decorator to require admin role"""
    return require_roles(UserRole.ADMIN)


def user_required():
    """Decorator to require user role or higher"""
    return require_roles(UserRole.USER, UserRole.ADMIN)


def readonly_required():
    """Decorator to require readonly role or higher"""
    return require_roles(UserRole.READONLY, UserRole.USER, UserRole.ADMIN)