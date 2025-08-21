"""
Main PDT client implementation.
"""

import asyncio
import time
from typing import Dict, List, Optional, Any, Union
from urllib.parse import urljoin
import json
import logging

import httpx
from pydantic import ValidationError

# Import response models from the existing schemas
from farfan.schemas.api_models import (
    PDTProcessingRequest,
    PDTProcessingResponse,
    ModelTrainingRequest,
    ModelTrainingResponse,
    SystemStatusResponse,
    ErrorResponse,
    BatchProcessingRequest,
    BatchProcessingStatus,
    ProcessingStatus
)

from .auth import AuthProvider, NoAuth, TokenAuth, GoogleCloudAuth, AuthConfig
from .exceptions import (
    PDTClientError,
    PDTAPIError, 
    PDTValidationError,
    PDTTimeoutError,
    PDTAuthenticationError,
    PDTNetworkError
)


logger = logging.getLogger(__name__)


class PDTClient:
    """
    Python client for the PDT Ingestion Engine API.
    
    Provides type-safe methods for document processing, model training,
    and system monitoring with comprehensive error handling.
    """
    
    def __init__(
        self,
        base_url: str,
        auth: Optional[Union[AuthProvider, AuthConfig]] = None,
        timeout: float = 300.0,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        debug: bool = False
    ):
        """
        Initialize the PDT client.
        
        Args:
            base_url: Base URL of the PDT API
            auth: Authentication provider or config
            timeout: Request timeout in seconds
            max_retries: Maximum number of retries for failed requests
            retry_delay: Initial delay between retries
            debug: Enable debug logging
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        # Setup authentication
        self.auth = self._setup_auth(auth)
        
        # Setup HTTP client
        self._client = httpx.Client(
            timeout=timeout,
            follow_redirects=True
        )
        
        # Setup async client
        self._async_client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True
        )
        
        # Configure logging
        if debug:
            logging.basicConfig(level=logging.DEBUG)
            logger.setLevel(logging.DEBUG)
    
    def _setup_auth(self, auth: Optional[Union[AuthProvider, AuthConfig]]) -> AuthProvider:
        """Setup authentication provider."""
        if auth is None:
            return NoAuth()
        
        if isinstance(auth, AuthProvider):
            return auth
        
        if isinstance(auth, AuthConfig):
            if auth.auth_type == "token":
                if not auth.token:
                    raise ValueError("Token required for token authentication")
                return TokenAuth(auth.token)
            elif auth.auth_type == "google_cloud":
                return GoogleCloudAuth(
                    service_account_path=auth.service_account_path,
                    project_id=auth.project_id,
                    scopes=auth.scopes
                )
            else:
                raise ValueError(f"Unknown auth type: {auth.auth_type}")
        
        raise ValueError("auth must be AuthProvider or AuthConfig instance")
    
    def _get_headers(self) -> Dict[str, str]:
        """Get request headers with authentication."""
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "PDT-Python-Client/1.0.0"
        }
        
        # Add auth headers
        auth_headers = self.auth.get_headers()
        headers.update(auth_headers)
        
        return headers
    
    def _handle_response(self, response: httpx.Response) -> Dict[str, Any]:
        """Handle and validate API responses."""
        try:
            # Check for HTTP errors
            if response.status_code >= 400:
                error_data = response.json() if response.content else {}
                
                if response.status_code == 401:
                    raise PDTAuthenticationError(
                        "Authentication failed", 
                        details=error_data
                    )
                elif response.status_code == 422:
                    # Validation error
                    validation_errors = error_data.get('validation_errors', [])
                    raise PDTValidationError(
                        error_data.get('message', 'Validation failed'),
                        validation_errors=validation_errors,
                        details=error_data
                    )
                else:
                    raise PDTAPIError(
                        error_data.get('message', f'HTTP {response.status_code} error'),
                        status_code=response.status_code,
                        error_code=error_data.get('error_code'),
                        details=error_data
                    )
            
            return response.json()
            
        except json.JSONDecodeError as e:
            raise PDTClientError(f"Invalid JSON response: {e}")
    
    def _request_with_retry(
        self, 
        method: str, 
        url: str, 
        **kwargs
    ) -> httpx.Response:
        """Make HTTP request with retry logic."""
        full_url = urljoin(self.base_url, url.lstrip('/'))
        
        for attempt in range(self.max_retries + 1):
            try:
                # Refresh auth if needed
                self.auth.refresh_if_needed()
                
                # Make request
                response = self._client.request(
                    method,
                    full_url,
                    headers=self._get_headers(),
                    **kwargs
                )
                
                return response
                
            except httpx.TimeoutException:
                if attempt == self.max_retries:
                    raise PDTTimeoutError(f"Request timed out after {self.timeout}s")
                time.sleep(self.retry_delay * (2 ** attempt))
                
            except httpx.NetworkError as e:
                if attempt == self.max_retries:
                    raise PDTNetworkError(f"Network error: {e}")
                time.sleep(self.retry_delay * (2 ** attempt))
                
            except Exception as e:
                if attempt == self.max_retries:
                    raise PDTClientError(f"Unexpected error: {e}")
                time.sleep(self.retry_delay * (2 ** attempt))
        
        raise PDTClientError("Max retries exceeded")
    
    async def _async_request_with_retry(
        self, 
        method: str, 
        url: str, 
        **kwargs
    ) -> httpx.Response:
        """Make async HTTP request with retry logic."""
        full_url = urljoin(self.base_url, url.lstrip('/'))
        
        for attempt in range(self.max_retries + 1):
            try:
                # Refresh auth if needed
                self.auth.refresh_if_needed()
                
                # Make async request
                response = await self._async_client.request(
                    method,
                    full_url,
                    headers=self._get_headers(),
                    **kwargs
                )
                
                return response
                
            except httpx.TimeoutException:
                if attempt == self.max_retries:
                    raise PDTTimeoutError(f"Request timed out after {self.timeout}s")
                await asyncio.sleep(self.retry_delay * (2 ** attempt))
                
            except httpx.NetworkError as e:
                if attempt == self.max_retries:
                    raise PDTNetworkError(f"Network error: {e}")
                await asyncio.sleep(self.retry_delay * (2 ** attempt))
                
            except Exception as e:
                if attempt == self.max_retries:
                    raise PDTClientError(f"Unexpected error: {e}")
                await asyncio.sleep(self.retry_delay * (2 ** attempt))
        
        raise PDTClientError("Max retries exceeded")
    
    # Document Processing Methods
    
    def ingest_document(self, request: PDTProcessingRequest) -> PDTProcessingResponse:
        """
        Process a PDT document.
        
        Args:
            request: Processing request with document URI and configuration
            
        Returns:
            Processing response with results and metrics
            
        Raises:
            PDTValidationError: If request validation fails
            PDTAPIError: If API returns an error
            PDTClientError: For other client errors
        """
        try:
            # Validate request
            if isinstance(request, dict):
                request = PDTProcessingRequest(**request)
            
            response = self._request_with_retry(
                "POST",
                "/ingest",
                json=request.model_dump()
            )
            
            response_data = self._handle_response(response)
            return PDTProcessingResponse(**response_data)
            
        except ValidationError as e:
            raise PDTValidationError(f"Request validation failed: {e}")
    
    async def ingest_document_async(self, request: PDTProcessingRequest) -> PDTProcessingResponse:
        """Async version of document ingestion."""
        try:
            if isinstance(request, dict):
                request = PDTProcessingRequest(**request)
            
            response = await self._async_request_with_retry(
                "POST",
                "/ingest", 
                json=request.model_dump()
            )
            
            response_data = self._handle_response(response)
            return PDTProcessingResponse(**response_data)
            
        except ValidationError as e:
            raise PDTValidationError(f"Request validation failed: {e}")
    
    def reprocess_document(self, request: PDTProcessingRequest) -> PDTProcessingResponse:
        """
        Reprocess a PDT document with updated configuration.
        
        Args:
            request: Reprocessing request
            
        Returns:
            Processing response with updated results
        """
        try:
            if isinstance(request, dict):
                request = PDTProcessingRequest(**request)
            
            response = self._request_with_retry(
                "POST",
                "/reprocess",
                json=request.model_dump()
            )
            
            response_data = self._handle_response(response)
            return PDTProcessingResponse(**response_data)
            
        except ValidationError as e:
            raise PDTValidationError(f"Request validation failed: {e}")
    
    def get_processing_status(self, pdt_id: str) -> ProcessingStatus:
        """
        Get processing status for a document.
        
        Args:
            pdt_id: Document processing ID
            
        Returns:
            Current processing status
        """
        response = self._request_with_retry("GET", f"/status/{pdt_id}")
        response_data = self._handle_response(response)
        return ProcessingStatus(**response_data)
    
    # Batch Processing Methods
    
    def create_batch_job(self, request: BatchProcessingRequest) -> Dict[str, Any]:
        """
        Create a batch processing job.
        
        Args:
            request: Batch processing request
            
        Returns:
            Batch job information
        """
        try:
            if isinstance(request, dict):
                request = BatchProcessingRequest(**request)
            
            response = self._request_with_retry(
                "POST",
                "/batch",
                json=request.model_dump()
            )
            
            return self._handle_response(response)
            
        except ValidationError as e:
            raise PDTValidationError(f"Request validation failed: {e}")
    
    def get_batch_status(self, batch_id: str) -> BatchProcessingStatus:
        """
        Get batch processing status.
        
        Args:
            batch_id: Batch job ID
            
        Returns:
            Batch processing status
        """
        response = self._request_with_retry("GET", f"/batch/{batch_id}/status")
        response_data = self._handle_response(response)
        return BatchProcessingStatus(**response_data)
    
    def cancel_batch_job(self, batch_id: str) -> Dict[str, Any]:
        """
        Cancel a batch processing job.
        
        Args:
            batch_id: Batch job ID
            
        Returns:
            Cancellation confirmation
        """
        response = self._request_with_retry("POST", f"/batch/{batch_id}/cancel")
        return self._handle_response(response)
    
    # Model Training Methods
    
    def train_models(self, request: ModelTrainingRequest) -> ModelTrainingResponse:
        """
        Train adaptive scoring models.
        
        Args:
            request: Model training request
            
        Returns:
            Training response with model information
        """
        try:
            if isinstance(request, dict):
                request = ModelTrainingRequest(**request)
            
            response = self._request_with_retry(
                "POST",
                "/models/train",
                json=request.model_dump()
            )
            
            response_data = self._handle_response(response)
            return ModelTrainingResponse(**response_data)
            
        except ValidationError as e:
            raise PDTValidationError(f"Request validation failed: {e}")
    
    def get_model_status(self, model_id: str) -> Dict[str, Any]:
        """
        Get training status for a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            Model training status
        """
        response = self._request_with_retry("GET", f"/models/{model_id}/status")
        return self._handle_response(response)
    
    # System Monitoring Methods
    
    def get_system_status(self) -> SystemStatusResponse:
        """
        Get overall system status.
        
        Returns:
            System status information
        """
        response = self._request_with_retry("GET", "/system/status")
        response_data = self._handle_response(response)
        return SystemStatusResponse(**response_data)
    
    def get_health_check(self) -> Dict[str, Any]:
        """
        Perform health check.
        
        Returns:
            Health status
        """
        response = self._request_with_retry("GET", "/health")
        return self._handle_response(response)
    
    def get_metrics(self, start_time: Optional[str] = None, end_time: Optional[str] = None) -> Dict[str, Any]:
        """
        Get system metrics.
        
        Args:
            start_time: Start time for metrics (ISO format)
            end_time: End time for metrics (ISO format)
            
        Returns:
            System metrics
        """
        params = {}
        if start_time:
            params['start_time'] = start_time
        if end_time:
            params['end_time'] = end_time
        
        response = self._request_with_retry("GET", "/system/metrics", params=params)
        return self._handle_response(response)
    
    # Context Management
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.aclose()
    
    def close(self):
        """Close the HTTP client."""
        self._client.close()
    
    async def aclose(self):
        """Close the async HTTP client."""
        await self._async_client.aclose()
    
    # Convenience Methods
    
    @classmethod
    def from_config(cls, config_path: str) -> 'PDTClient':
        """
        Create client from configuration file.
        
        Args:
            config_path: Path to JSON configuration file
            
        Returns:
            Configured PDT client
        """
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        auth_config = None
        if 'auth' in config:
            auth_config = AuthConfig(**config['auth'])
        
        return cls(
            base_url=config['base_url'],
            auth=auth_config,
            timeout=config.get('timeout', 300.0),
            max_retries=config.get('max_retries', 3),
            retry_delay=config.get('retry_delay', 1.0),
            debug=config.get('debug', False)
        )