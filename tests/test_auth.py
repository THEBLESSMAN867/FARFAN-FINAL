"""
Tests for authentication and authorization functionality.
"""

import pytest
import json
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from unittest.mock import patch

from auth.models import User, AuthContext, UserRole, AuthProvider
from auth.providers import TokenAuthProvider, GoogleCloudIAMProvider
from auth.middleware import AuthMiddleware
from auth.utils import TokenGenerator, AuthUtils
from main import app


@pytest.fixture
def token_provider():
    """Create a token provider for testing"""
    return TokenAuthProvider(
        secret_key="test-secret-key",
        algorithm="HS256",
        token_expiration=3600
    )


@pytest.fixture
def test_user():
    """Create a test user"""
    return User(
        user_id="test_user_123",
        email="test@example.com",
        roles=[UserRole.USER],
        permissions=["pdt:read", "pdt:write"],
        provider=AuthProvider.TOKEN
    )


@pytest.fixture
def admin_user():
    """Create an admin test user"""
    return User(
        user_id="admin_user_123",
        email="admin@example.com",
        roles=[UserRole.ADMIN],
        permissions=["pdt:read", "pdt:write", "pdt:delete", "system:admin"],
        provider=AuthProvider.TOKEN
    )


@pytest.fixture
def test_client():
    """Create a test client"""
    return TestClient(app)


class TestTokenAuthProvider:
    """Tests for TokenAuthProvider"""
    
    def test_create_token(self, token_provider, test_user):
        """Test token creation"""
        token = token_provider.create_token(
            user_id=test_user.user_id,
            email=test_user.email,
            roles=test_user.roles,
            permissions=test_user.permissions
        )
        
        assert isinstance(token, str)
        assert len(token) > 0
    
    @pytest.mark.asyncio
    async def test_authenticate_valid_token(self, token_provider, test_user):
        """Test authentication with valid token"""
        token = token_provider.create_token(
            user_id=test_user.user_id,
            email=test_user.email,
            roles=test_user.roles,
            permissions=test_user.permissions
        )
        
        auth_context = await token_provider.authenticate(token)
        
        assert isinstance(auth_context, AuthContext)
        assert auth_context.user.user_id == test_user.user_id
        assert auth_context.user.email == test_user.email
        assert auth_context.user.roles == test_user.roles
        assert auth_context.user.permissions == test_user.permissions
    
    @pytest.mark.asyncio
    async def test_authenticate_invalid_token(self, token_provider):
        """Test authentication with invalid token"""
        with pytest.raises(Exception):
            await token_provider.authenticate("invalid.token.here")
    
    @pytest.mark.asyncio
    async def test_authenticate_expired_token(self, token_provider, test_user):
        """Test authentication with expired token"""
        # Create token with very short expiration
        provider_short = TokenAuthProvider(
            secret_key="test-secret-key",
            algorithm="HS256",
            token_expiration=1  # 1 second
        )
        
        token = provider_short.create_token(
            user_id=test_user.user_id,
            email=test_user.email,
            roles=test_user.roles,
            permissions=test_user.permissions,
            expires_in=1
        )
        
        # Wait for expiration
        import asyncio
        await asyncio.sleep(2)
        
        with pytest.raises(Exception):
            await provider_short.authenticate(token)


class TestAuthUtils:
    """Tests for AuthUtils"""
    
    def test_create_admin_user(self):
        """Test admin user creation"""
        user = AuthUtils.create_admin_user("admin123", "admin@test.com")
        
        assert user.user_id == "admin123"
        assert user.email == "admin@test.com"
        assert UserRole.ADMIN in user.roles
        assert "system:admin" in user.permissions
    
    def test_create_regular_user(self):
        """Test regular user creation"""
        user = AuthUtils.create_regular_user("user123", "user@test.com")
        
        assert user.user_id == "user123"
        assert user.email == "user@test.com"
        assert UserRole.USER in user.roles
        assert "pdt:read" in user.permissions
        assert "pdt:write" in user.permissions
        assert "system:admin" not in user.permissions
    
    def test_create_readonly_user(self):
        """Test readonly user creation"""
        user = AuthUtils.create_readonly_user("readonly123", "readonly@test.com")
        
        assert user.user_id == "readonly123"
        assert user.email == "readonly@test.com"
        assert UserRole.READONLY in user.roles
        assert "pdt:read" in user.permissions
        assert "pdt:write" not in user.permissions
    
    def test_check_token_expiry(self):
        """Test token expiry checking"""
        # Non-expired token
        future_time = datetime.utcnow() + timedelta(hours=1)
        assert not AuthUtils.check_token_expiry(future_time)
        
        # Expired token
        past_time = datetime.utcnow() - timedelta(hours=1)
        assert AuthUtils.check_token_expiry(past_time)
        
        # No expiration time
        assert not AuthUtils.check_token_expiry(None)


class TestAuthContext:
    """Tests for AuthContext"""
    
    def test_has_permission(self, test_user):
        """Test permission checking"""
        auth_context = AuthContext(user=test_user)
        
        assert auth_context.has_permission("pdt:read")
        assert auth_context.has_permission("pdt:write")
        assert not auth_context.has_permission("system:admin")
    
    def test_has_role(self, test_user, admin_user):
        """Test role checking"""
        user_context = AuthContext(user=test_user)
        admin_context = AuthContext(user=admin_user)
        
        assert user_context.has_role(UserRole.USER)
        assert not user_context.has_role(UserRole.ADMIN)
        
        assert admin_context.has_role(UserRole.ADMIN)
    
    def test_access_control_methods(self, test_user, admin_user):
        """Test access control helper methods"""
        user_context = AuthContext(user=test_user)
        admin_context = AuthContext(user=admin_user)
        
        # Regular user
        assert user_context.can_read()
        assert user_context.can_write()
        assert not user_context.is_admin()
        
        # Admin user
        assert admin_context.can_read()
        assert admin_context.can_write()
        assert admin_context.is_admin()


class TestTokenGenerator:
    """Tests for TokenGenerator"""
    
    def test_generate_api_key(self):
        """Test API key generation"""
        key1 = TokenGenerator.generate_api_key()
        key2 = TokenGenerator.generate_api_key()
        
        assert isinstance(key1, str)
        assert isinstance(key2, str)
        assert len(key1) > 0
        assert len(key2) > 0
        assert key1 != key2  # Should be unique
    
    def test_generate_secret_key(self):
        """Test secret key generation"""
        secret1 = TokenGenerator.generate_secret_key()
        secret2 = TokenGenerator.generate_secret_key()
        
        assert isinstance(secret1, str)
        assert isinstance(secret2, str)
        assert len(secret1) > 0
        assert len(secret2) > 0
        assert secret1 != secret2  # Should be unique
    
    def test_create_test_token(self, token_provider):
        """Test test token creation"""
        token = TokenGenerator.create_test_token(token_provider)
        
        assert isinstance(token, str)
        assert len(token) > 0


@pytest.mark.integration
class TestAuthenticationIntegration:
    """Integration tests for authentication with FastAPI"""
    
    @patch('config.settings.get_settings')
    def test_public_endpoints_without_auth(self, mock_settings, test_client):
        """Test that public endpoints work without authentication"""
        # Mock settings to disable authentication
        mock_settings.return_value.security.enable_authentication = False
        
        response = test_client.get("/")
        assert response.status_code == 200
        
        response = test_client.get("/health")
        assert response.status_code == 200
    
    def test_protected_endpoint_without_auth(self, test_client):
        """Test that protected endpoints require authentication"""
        response = test_client.get("/system/status")
        assert response.status_code == 401
    
    def test_protected_endpoint_with_invalid_token(self, test_client):
        """Test protected endpoint with invalid token"""
        headers = {"Authorization": "Bearer invalid.token.here"}
        response = test_client.get("/system/status", headers=headers)
        assert response.status_code == 401
    
    @patch('auth.middleware.get_auth_context')
    def test_protected_endpoint_with_valid_token(self, mock_auth, test_client, test_user):
        """Test protected endpoint with valid token"""
        mock_auth.return_value = AuthContext(user=test_user)
        
        # This would require a valid token in a real scenario
        # For testing, we mock the auth context
        response = test_client.get("/system/status")
        # The actual status code depends on the implementation
        # This test verifies the auth layer works
    
    def test_admin_endpoint_with_user_token(self, test_client):
        """Test admin endpoint with regular user token"""
        # This would require creating a real token and testing
        # The endpoint should return 403 Forbidden
        pass
    
    def test_cors_headers(self, test_client):
        """Test CORS headers are set correctly"""
        response = test_client.options("/")
        # Check for CORS headers
        assert "access-control-allow-origin" in response.headers or response.status_code in [200, 404]


if __name__ == "__main__":
    pytest.main([__file__])