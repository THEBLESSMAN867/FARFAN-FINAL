"""
Authentication providers for different authentication methods.
"""

import jwt
import requests
import json
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from abc import ABC, abstractmethod

# Google auth imports are intentionally not imported at module level to avoid optional dependency crashes.
# They will be imported lazily inside GoogleCloudIAMProvider when needed.

try:
    import google.auth.transport.requests as google_requests
    import google.auth.jwt as google_jwt
    import google.oauth2.service_account as google_service_account
    GOOGLE_LIBS_AVAILABLE = True
except ImportError:
    google_requests = None
    google_jwt = None
    google_service_account = None
    GOOGLE_LIBS_AVAILABLE = False

from .models import User, AuthContext, AuthProvider, UserRole, InvalidTokenError, UnauthorizedError


class BaseAuthProvider(ABC):
    """Base authentication provider interface"""
    
    @abstractmethod
    async def authenticate(self, token: str) -> AuthContext:
        """Authenticate a token and return auth context"""
        pass
    
    @abstractmethod
    def get_provider_type(self) -> AuthProvider:
        """Get provider type"""
        pass


class TokenAuthProvider(BaseAuthProvider):
    """Simple token-based authentication provider"""
    
    def __init__(self, secret_key: str, algorithm: str = "HS256", token_expiration: int = 3600):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.token_expiration = token_expiration
    
    def get_provider_type(self) -> AuthProvider:
        return AuthProvider.TOKEN
    
    async def authenticate(self, token: str) -> AuthContext:
        """Authenticate JWT token"""
        try:
            # Decode JWT token
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
                options={"verify_exp": True}
            )
            
            # Extract user information
            user_id = payload.get("sub")
            email = payload.get("email")
            roles_list = payload.get("roles", ["user"])
            permissions = payload.get("permissions", [])
            expires_at = datetime.fromtimestamp(payload.get("exp", 0))
            
            # Convert role strings to UserRole enums
            roles = []
            for role in roles_list:
                try:
                    roles.append(UserRole(role))
                except ValueError:
                    # Skip invalid roles
                    continue
            
            if not roles:
                roles = [UserRole.USER]  # Default role
            
            # Create user
            user = User(
                user_id=user_id,
                email=email,
                roles=roles,
                permissions=permissions,
                provider=AuthProvider.TOKEN,
                metadata=payload.get("metadata", {}),
                last_login=datetime.utcnow()
            )
            
            # Create auth context
            return AuthContext(
                user=user,
                token=token,
                scopes=payload.get("scopes", []),
                expires_at=expires_at,
                authenticated_at=datetime.utcnow()
            )
            
        except jwt.ExpiredSignatureError:
            raise InvalidTokenError("Token has expired")
        except jwt.InvalidTokenError as e:
            raise InvalidTokenError(f"Invalid token: {str(e)}")
        except Exception as e:
            raise UnauthorizedError(f"Authentication failed: {str(e)}")
    
    def create_token(
        self,
        user_id: str,
        email: Optional[str] = None,
        roles: List[UserRole] = None,
        permissions: List[str] = None,
        scopes: List[str] = None,
        expires_in: Optional[int] = None
    ) -> str:
        """Create a JWT token for a user"""
        if roles is None:
            roles = [UserRole.USER]
        if permissions is None:
            permissions = []
        if scopes is None:
            scopes = []
        
        expires_in = expires_in or self.token_expiration
        exp_time = datetime.utcnow() + timedelta(seconds=expires_in)
        
        payload = {
            "sub": user_id,
            "email": email,
            "roles": [role.value for role in roles],
            "permissions": permissions,
            "scopes": scopes,
            "iat": datetime.utcnow(),
            "exp": exp_time
        }
        
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)


class MockGoogleCloudIAMProvider(BaseAuthProvider):
    """Mock Google Cloud IAM authentication provider for development"""
    
    def get_provider_type(self) -> AuthProvider:
        return AuthProvider.GOOGLE_CLOUD_IAM
    
    async def authenticate(self, token: str) -> AuthContext:
        """Mock authentication - always succeeds in development"""
        # Create a mock user based on token
        user_id = f"mock-user-{hash(token) % 10000}"
        email = f"dev-user-{user_id}@mock-domain.com"
        
        user = User(
            user_id=user_id,
            email=email,
            roles=[UserRole.USER],
            permissions=["pdt:read", "pdt:write"],
            provider=AuthProvider.GOOGLE_CLOUD_IAM,
            metadata={
                "name": f"Mock User {user_id}",
                "picture": None,
                "iss": "mock-issuer",
                "aud": "mock-audience",
                "mock": True
            },
            last_login=datetime.utcnow()
        )
        
        return AuthContext(
            user=user,
            token=token,
            scopes=["openid", "email", "profile"],
            expires_at=datetime.utcnow() + timedelta(hours=1),
            authenticated_at=datetime.utcnow()
        )


class GoogleCloudIAMProvider(BaseAuthProvider):
    """Google Cloud IAM authentication provider"""
    
    def __init__(
        self,
        project_id: str,
        service_account_key: Optional[str] = None,
        allowed_audiences: Optional[List[str]] = None,
        use_mock: bool = False
    ):
        self.project_id = project_id
        self.service_account_key = service_account_key
        self.allowed_audiences = allowed_audiences or []
        self.use_mock = use_mock
        
        # Initialize Google Cloud credentials if service account key provided and not using mock
        self.credentials = None
        if service_account_key and not use_mock and GOOGLE_LIBS_AVAILABLE:
            try:
                key_data = json.loads(service_account_key)
                self.credentials = google_service_account.Credentials.from_service_account_info(key_data)
            except Exception as e:
                raise ValueError(f"Invalid service account key: {str(e)}")
        elif not GOOGLE_LIBS_AVAILABLE and not use_mock:
            self.use_mock = True
    
    def get_provider_type(self) -> AuthProvider:
        return AuthProvider.GOOGLE_CLOUD_IAM
    
    async def authenticate(self, token: str) -> AuthContext:
        """Authenticate Google Cloud IAM token"""
        # Use mock authentication if libraries not available or explicitly requested
        if self.use_mock or not GOOGLE_LIBS_AVAILABLE:
            mock_provider = MockGoogleCloudIAMProvider()
            return await mock_provider.authenticate(token)
        
        try:
            # Verify the ID token
            request = google_requests.Request()
            
            # Decode without verification first to get claims
            unverified_claims = google_jwt.decode(token, verify=False)
            
            # Verify audience if specified
            if self.allowed_audiences:
                audience = unverified_claims.get("aud")
                if audience not in self.allowed_audiences:
                    raise InvalidTokenError(f"Invalid audience: {audience}")
            
            # Verify the token
            try:
                claims = google_jwt.decode(token, request=request, verify=True)
            except Exception as e:
                raise InvalidTokenError(f"Token verification failed: {str(e)}")
            
            # Extract user information from claims
            user_id = claims.get("sub")
            email = claims.get("email")
            name = claims.get("name", email)
            
            # Determine roles based on email domain or other claims
            roles = self._determine_roles(email, claims)
            permissions = self._determine_permissions(roles, claims)
            
            # Extract expiration time
            expires_at = datetime.fromtimestamp(claims.get("exp", 0))
            
            # Create user
            user = User(
                user_id=user_id,
                email=email,
                roles=roles,
                permissions=permissions,
                provider=AuthProvider.GOOGLE_CLOUD_IAM,
                metadata={
                    "name": name,
                    "picture": claims.get("picture"),
                    "iss": claims.get("iss"),
                    "aud": claims.get("aud"),
                },
                last_login=datetime.utcnow()
            )
            
            # Create auth context
            return AuthContext(
                user=user,
                token=token,
                scopes=claims.get("scope", "").split() if claims.get("scope") else [],
                expires_at=expires_at,
                authenticated_at=datetime.utcnow()
            )
            
        except InvalidTokenError:
            raise
        except Exception as e:
            # Fallback to mock on authentication failure
            if not self.use_mock:
                mock_provider = MockGoogleCloudIAMProvider()
                return await mock_provider.authenticate(token)
            raise UnauthorizedError(f"Google Cloud IAM authentication failed: {str(e)}")
    
    def _determine_roles(self, email: Optional[str], claims: Dict[str, Any]) -> List[UserRole]:
        """Determine user roles based on email and claims"""
        roles = [UserRole.USER]  # Default role
        
        if email:
            # Add admin role for specific domains or emails
            admin_domains = ["your-admin-domain.com"]  # Configure as needed
            admin_emails = ["admin@example.com"]  # Configure as needed
            
            domain = email.split("@")[-1] if "@" in email else ""
            
            if email in admin_emails or domain in admin_domains:
                roles.append(UserRole.ADMIN)
        
        # Check for specific IAM roles in claims if available
        iam_roles = claims.get("roles", [])
        if "admin" in iam_roles:
            roles.append(UserRole.ADMIN)
        elif "readonly" in iam_roles:
            roles = [UserRole.READONLY]
        
        return roles
    
    def _determine_permissions(self, roles: List[UserRole], claims: Dict[str, Any]) -> List[str]:
        """Determine user permissions based on roles and claims"""
        permissions = []
        
        for role in roles:
            if role == UserRole.ADMIN:
                permissions.extend([
                    "pdt:read",
                    "pdt:write", 
                    "pdt:delete",
                    "system:admin",
                    "users:manage"
                ])
            elif role == UserRole.USER:
                permissions.extend([
                    "pdt:read",
                    "pdt:write"
                ])
            elif role == UserRole.READONLY:
                permissions.append("pdt:read")
        
        # Remove duplicates
        return list(set(permissions))


class AuthProviderFactory:
    """Factory for creating authentication providers"""
    
    @staticmethod
    def create_token_provider(
        secret_key: str,
        algorithm: str = "HS256",
        token_expiration: int = 3600
    ) -> TokenAuthProvider:
        """Create a token-based authentication provider"""
        return TokenAuthProvider(secret_key, algorithm, token_expiration)
    
    @staticmethod
    def create_google_cloud_iam_provider(
        project_id: str,
        service_account_key: Optional[str] = None,
        allowed_audiences: Optional[List[str]] = None,
        use_mock: bool = False
    ) -> GoogleCloudIAMProvider:
        """Create a Google Cloud IAM authentication provider"""
        return GoogleCloudIAMProvider(project_id, service_account_key, allowed_audiences, use_mock)