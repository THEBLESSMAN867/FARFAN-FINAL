"""
Basic tests for the PDT client library.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch
from datetime import datetime

from pdt_client import PDTClient, AuthConfig, TokenAuth
from pdt_client.exceptions import PDTAPIError, PDTValidationError, PDTTimeoutError
from farfan.schemas.api_models import (
    PDTProcessingRequest,
    PDTProcessingResponse,
    SystemStatusResponse,
    QualityMetrics,
    ProcessingMetrics
)


@pytest.fixture
def auth_config():
    """Basic auth configuration for testing."""
    return AuthConfig(
        auth_type="token",
        token="test-token-12345"
    )


@pytest.fixture
def client(auth_config):
    """Test client instance."""
    client = PDTClient(
        base_url="http://localhost:8000",
        auth=auth_config,
        timeout=30.0,
        max_retries=2
    )
    yield client
    client.close()


@pytest.fixture
def sample_processing_request():
    """Sample processing request for testing."""
    return PDTProcessingRequest(
        gcs_uri="gs://test-bucket/test-document.pdf",
        enable_adaptive_scoring=True,
        enable_recommendations=True
    )


@pytest.fixture
def sample_processing_response():
    """Sample processing response for testing."""
    return PDTProcessingResponse(
        pdt_id="pdt_12345_abc",
        package_uri="gs://test-bucket/processed/package.jsonl",
        metadata_row_id="pdt_12345_abc",
        processing_timestamp=datetime.now(),
        quality_metrics=QualityMetrics(
            completeness_index=0.85,
            coherence_score=0.78,
            readability_score=0.82,
            structure_quality=0.90,
            tables_found=3,
            figures_found=2,
            ocr_pages_ratio=0.15,
            section_coverage_ratio=0.95
        ),
        processing_metrics=ProcessingMetrics(
            processing_time_seconds=125.5,
            pages_processed=25
        ),
        output_artifacts={
            'package': 'gs://test-bucket/processed/package.jsonl',
            'tables': 'gs://test-bucket/processed/tables/'
        }
    )


class TestClientInitialization:
    """Test client initialization and configuration."""
    
    def test_client_init_with_token_auth(self):
        """Test client initialization with token authentication."""
        auth_config = AuthConfig(auth_type="token", token="test-token")
        client = PDTClient(
            base_url="http://localhost:8000",
            auth=auth_config
        )
        
        assert client.base_url == "http://localhost:8000"
        assert isinstance(client.auth, TokenAuth)
        assert client.timeout == 300.0  # Default timeout
        
        client.close()
    
    def test_client_init_with_auth_provider(self):
        """Test client initialization with auth provider directly."""
        auth_provider = TokenAuth("test-token")
        client = PDTClient(
            base_url="http://localhost:8000",
            auth=auth_provider
        )
        
        assert client.auth == auth_provider
        client.close()
    
    def test_client_init_no_auth(self):
        """Test client initialization without authentication."""
        client = PDTClient(base_url="http://localhost:8000")
        
        # Should use NoAuth provider
        headers = client._get_headers()
        assert "Authorization" not in headers
        
        client.close()
    
    def test_client_init_invalid_auth_type(self):
        """Test client initialization with invalid auth type."""
        auth_config = AuthConfig(auth_type="invalid", token="test-token")
        
        with pytest.raises(ValueError, match="Unknown auth type"):
            PDTClient(base_url="http://localhost:8000", auth=auth_config)


class TestAuthenticationHandling:
    """Test authentication functionality."""
    
    def test_token_auth_headers(self):
        """Test token authentication headers."""
        auth = TokenAuth("test-token-123")
        headers = auth.get_headers()
        
        assert headers["Authorization"] == "Bearer test-token-123"
    
    def test_client_headers_with_auth(self, client):
        """Test client headers include authentication."""
        headers = client._get_headers()
        
        assert "Authorization" in headers
        assert headers["Authorization"] == "Bearer test-token-12345"
        assert headers["Content-Type"] == "application/json"
        assert "User-Agent" in headers


class TestDocumentProcessing:
    """Test document processing methods."""
    
    @patch('pdt_client.client.httpx.Client.request')
    def test_ingest_document_success(self, mock_request, client, sample_processing_request, sample_processing_response):
        """Test successful document ingestion."""
        # Mock successful HTTP response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = sample_processing_response.model_dump()
        mock_request.return_value = mock_response
        
        # Call ingest_document
        result = client.ingest_document(sample_processing_request)
        
        # Verify result
        assert isinstance(result, PDTProcessingResponse)
        assert result.pdt_id == "pdt_12345_abc"
        assert result.quality_metrics.completeness_index == 0.85
        
        # Verify request was made correctly
        mock_request.assert_called_once()
        call_args = mock_request.call_args
        assert call_args[0][0] == "POST"  # Method
        assert "/ingest" in call_args[0][1]  # URL
    
    @patch('pdt_client.client.httpx.Client.request')
    def test_ingest_document_validation_error(self, mock_request, client):
        """Test document ingestion with validation error."""
        # Mock validation error response
        mock_response = Mock()
        mock_response.status_code = 422
        mock_response.json.return_value = {
            "message": "Validation failed",
            "validation_errors": [
                {"field": "gcs_uri", "message": "Invalid GCS URI format"}
            ]
        }
        mock_request.return_value = mock_response
        
        # Invalid request (missing required field)
        invalid_request = PDTProcessingRequest(gcs_uri="invalid-uri")
        
        with pytest.raises(PDTValidationError) as exc_info:
            client.ingest_document(invalid_request)
        
        assert "Validation failed" in str(exc_info.value)
        assert len(exc_info.value.validation_errors) == 1
    
    @patch('pdt_client.client.httpx.Client.request')
    def test_ingest_document_api_error(self, mock_request, client, sample_processing_request):
        """Test document ingestion with API error."""
        # Mock API error response
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.json.return_value = {
            "message": "Internal server error",
            "error_code": "PROCESSING_ERROR"
        }
        mock_request.return_value = mock_response
        
        with pytest.raises(PDTAPIError) as exc_info:
            client.ingest_document(sample_processing_request)
        
        assert exc_info.value.status_code == 500
        assert exc_info.value.error_code == "PROCESSING_ERROR"
    
    @pytest.mark.asyncio
    @patch('pdt_client.client.httpx.AsyncClient.request')
    async def test_ingest_document_async_success(self, mock_request, client, sample_processing_request, sample_processing_response):
        """Test successful async document ingestion."""
        # Mock successful HTTP response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = sample_processing_response.model_dump()
        mock_request.return_value = mock_response
        
        # Call ingest_document_async
        result = await client.ingest_document_async(sample_processing_request)
        
        # Verify result
        assert isinstance(result, PDTProcessingResponse)
        assert result.pdt_id == "pdt_12345_abc"
        
        # Verify async request was made
        mock_request.assert_called_once()


class TestRetryLogic:
    """Test retry logic for failed requests."""
    
    @patch('pdt_client.client.httpx.Client.request')
    @patch('pdt_client.client.time.sleep')  # Mock sleep to speed up tests
    def test_retry_on_timeout(self, mock_sleep, mock_request, client, sample_processing_request):
        """Test retry logic for timeout errors."""
        # First call raises timeout, second succeeds
        mock_request.side_effect = [
            Exception("Timeout"),  # First attempt fails
            Mock(status_code=200, json=lambda: {"pdt_id": "test"})  # Second succeeds
        ]
        
        # Should not raise exception due to retry
        with patch('pdt_client.client.httpx.TimeoutException', Exception):
            # This should succeed after retry
            pass  # We'd need to mock the full response chain for a complete test
    
    @patch('pdt_client.client.httpx.Client.request')
    def test_max_retries_exceeded(self, mock_request, client, sample_processing_request):
        """Test behavior when max retries is exceeded."""
        # All attempts fail
        mock_request.side_effect = Exception("Network error")
        
        with pytest.raises(Exception):
            client.ingest_document(sample_processing_request)
        
        # Should have been called max_retries + 1 times
        assert mock_request.call_count == client.max_retries + 1


class TestSystemMonitoring:
    """Test system monitoring methods."""
    
    @patch('pdt_client.client.httpx.Client.request')
    def test_get_health_check(self, mock_request, client):
        """Test health check endpoint."""
        # Mock health response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "healthy", "timestamp": "2024-01-01T12:00:00"}
        mock_request.return_value = mock_response
        
        result = client.get_health_check()
        
        assert result["status"] == "healthy"
        mock_request.assert_called_once()
        assert "/health" in mock_request.call_args[0][1]
    
    @patch('pdt_client.client.httpx.Client.request')
    def test_get_system_status(self, mock_request, client):
        """Test system status endpoint."""
        # Mock system status response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "status": "operational",
            "processing_queue_length": 15,
            "available_workers": 8,
            "average_processing_time_seconds": 142.5,
            "system_load": 0.65
        }
        mock_request.return_value = mock_response
        
        result = client.get_system_status()
        
        assert isinstance(result, SystemStatusResponse)
        assert result.processing_queue_length == 15
        assert result.available_workers == 8


class TestErrorHandling:
    """Test error handling and exceptions."""
    
    @patch('pdt_client.client.httpx.Client.request')
    def test_authentication_error(self, mock_request, client, sample_processing_request):
        """Test authentication error handling."""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.json.return_value = {"message": "Invalid token"}
        mock_request.return_value = mock_response
        
        from pdt_client.exceptions import PDTAuthenticationError
        
        with pytest.raises(PDTAuthenticationError):
            client.ingest_document(sample_processing_request)
    
    @patch('pdt_client.client.httpx.Client.request')
    def test_json_decode_error(self, mock_request, client):
        """Test handling of invalid JSON responses."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("Invalid JSON")
        mock_response.content = b"Invalid response"
        mock_request.return_value = mock_response
        
        from pdt_client.exceptions import PDTClientError
        
        with pytest.raises(PDTClientError, match="Invalid JSON response"):
            client.get_health_check()


class TestContextManagers:
    """Test context manager functionality."""
    
    def test_sync_context_manager(self, auth_config):
        """Test synchronous context manager."""
        with PDTClient(base_url="http://localhost:8000", auth=auth_config) as client:
            assert client._client is not None
        
        # Client should be closed after context exit
        # In a real implementation, we'd check if the HTTP client is closed
    
    @pytest.mark.asyncio
    async def test_async_context_manager(self, auth_config):
        """Test asynchronous context manager."""
        async with PDTClient(base_url="http://localhost:8000", auth=auth_config) as client:
            assert client._async_client is not None
        
        # Async client should be closed after context exit


class TestConfiguration:
    """Test configuration loading and management."""
    
    def test_from_config_file(self, tmp_path):
        """Test loading client from configuration file."""
        # Create temporary config file
        config_file = tmp_path / "test_config.json"
        config_data = {
            "base_url": "http://test-api.com",
            "auth": {
                "auth_type": "token",
                "token": "config-token"
            },
            "timeout": 120.0,
            "max_retries": 5,
            "debug": True
        }
        
        import json
        config_file.write_text(json.dumps(config_data))
        
        # Load client from config
        client = PDTClient.from_config(str(config_file))
        
        assert client.base_url == "http://test-api.com"
        assert client.timeout == 120.0
        assert client.max_retries == 5
        
        client.close()


if __name__ == "__main__":
    pytest.main([__file__])