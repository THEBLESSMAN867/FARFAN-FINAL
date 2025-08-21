"""
Tests for mock GCS services functionality
"""

import pytest
import os
from datetime import datetime, timedelta
from config.settings import ApplicationSettings
from ingestion_engine.gcp_io import create_gcp_io_manager, GCPIOManager
from ingestion_engine.mock_services import get_mock_services
from auth.providers import AuthProviderFactory


@pytest.fixture
def mock_settings():
    """Create settings with mock services enabled"""
    return ApplicationSettings(
        environment='development',
        mock_gcs_service=True
    )


@pytest.fixture  
def real_settings():
    """Create settings with mock services disabled"""
    return ApplicationSettings(
        environment='production',
        mock_gcs_service=False
    )


class TestMockGCSService:
    """Test mock GCS service functionality"""
    
    def test_mock_gcs_manager_creation(self, mock_settings):
        """Test that mock GCS manager is created properly"""
        manager = create_gcp_io_manager(
            project_id="test-project",
            settings=mock_settings
        )
        
        assert isinstance(manager, GCPIOManager)
        assert manager.use_mock is True
        assert manager.project_id == "test-project"
    
    def test_mock_file_operations(self, mock_settings):
        """Test mock file upload/download operations"""
        manager = create_gcp_io_manager(
            project_id="test-project",
            settings=mock_settings
        )
        
        # Test upload
        test_content = b"Test file content"
        gcs_uri = "gs://test-bucket/test-file.txt"
        
        manager.write_to_gcs(test_content, gcs_uri, "text/plain")
        
        # Test download
        downloaded = manager.read_from_gcs(gcs_uri)
        assert downloaded == test_content
        
        # Test existence check
        assert manager.check_file_exists(gcs_uri) is True
        assert manager.check_file_exists("gs://test-bucket/nonexistent.txt") is False
    
    def test_mock_metadata_operations(self, mock_settings):
        """Test mock file metadata operations"""
        manager = create_gcp_io_manager(
            project_id="test-project", 
            settings=mock_settings
        )
        
        # Upload a file
        test_content = b"Test content for metadata"
        gcs_uri = "gs://test-bucket/metadata-test.txt"
        manager.write_to_gcs(test_content, gcs_uri, "text/plain")
        
        # Get metadata
        metadata = manager.get_file_metadata(gcs_uri)
        
        assert metadata['name'] == 'metadata-test.txt'
        assert metadata['size'] == len(test_content)
        assert 'created' in metadata
        assert 'md5_hash' in metadata
    
    def test_mock_signed_url(self, mock_settings):
        """Test mock signed URL generation"""
        manager = create_gcp_io_manager(
            project_id="test-project",
            settings=mock_settings
        )
        
        # Upload a file first
        gcs_uri = "gs://test-bucket/signed-test.txt"
        manager.write_to_gcs(b"test", gcs_uri)
        
        # Generate signed URL
        url = manager.create_signed_url(gcs_uri, expiration_hours=2)
        
        assert url.startswith("https://mock-signed-url.example.com/")
        assert "test-bucket/signed-test.txt" in url
        assert "expires=" in url
    
    def test_mock_pubsub_operations(self, mock_settings):
        """Test mock Pub/Sub operations"""
        manager = create_gcp_io_manager(
            project_id="test-project",
            settings=mock_settings
        )
        
        # Test publishing
        test_payload = {"event_type": "test", "data": "test data"}
        message_id = manager.publish_event("test-topic", test_payload)
        
        assert isinstance(message_id, str)
        assert len(message_id) > 0
    
    def test_mock_bigquery_operations(self, mock_settings):
        """Test mock BigQuery operations"""
        manager = create_gcp_io_manager(
            project_id="test-project",
            settings=mock_settings
        )
        
        # Test single row insert
        test_row = {
            "id": "test-123",
            "name": "Test Document",
            "processed_at": datetime.utcnow().isoformat()
        }
        
        manager.insert_bigquery_row("test_dataset", "test_table", test_row)
        
        # Test batch insert
        test_rows = [
            {"id": "batch-1", "name": "Batch Doc 1"},
            {"id": "batch-2", "name": "Batch Doc 2"}
        ]
        
        manager.batch_insert_bigquery("test_dataset", "batch_table", test_rows)


class TestMockAuthProvider:
    """Test mock authentication provider"""
    
    def test_mock_google_cloud_iam_auth(self, mock_settings):
        """Test mock Google Cloud IAM authentication"""
        provider = AuthProviderFactory.create_google_cloud_iam_provider(
            project_id="test-project",
            service_account_key=None,
            allowed_audiences=["test-audience"],
            use_mock=True
        )
        
        # Test authentication with mock token
        import asyncio
        
        async def test_auth():
            auth_context = await provider.authenticate("mock-token-123")
            
            assert auth_context is not None
            assert auth_context.user is not None
            assert auth_context.user.provider.value == "google_cloud_iam"
            assert "mock" in auth_context.user.metadata
            assert auth_context.user.metadata["mock"] is True
            
        asyncio.run(test_auth())
    
    def test_mock_auth_with_different_tokens(self, mock_settings):
        """Test mock auth generates different users for different tokens"""
        provider = AuthProviderFactory.create_google_cloud_iam_provider(
            project_id="test-project",
            use_mock=True
        )
        
        import asyncio
        
        async def test_different_users():
            auth1 = await provider.authenticate("token-1")
            auth2 = await provider.authenticate("token-2")
            
            assert auth1.user.user_id != auth2.user.user_id
            assert auth1.user.email != auth2.user.email
            
        asyncio.run(test_different_users())


class TestSettingsIntegration:
    """Test settings integration for mock services"""
    
    def test_auto_mock_enable_in_dev_without_credentials(self):
        """Test that mock services are auto-enabled in dev without GCP credentials"""
        # Clear any existing GCP credentials
        old_app_creds = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
        old_service_key = os.environ.get('GCP_SERVICE_ACCOUNT_KEY')
        
        if old_app_creds:
            del os.environ['GOOGLE_APPLICATION_CREDENTIALS']
        if old_service_key:
            del os.environ['GCP_SERVICE_ACCOUNT_KEY']
        
        try:
            settings = ApplicationSettings(
                environment='development',
                mock_gcs_service=False  # Explicitly disabled
            )
            
            # Should be auto-enabled due to missing credentials in dev
            assert settings.mock_gcs_service is True
            
        finally:
            # Restore environment
            if old_app_creds:
                os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = old_app_creds
            if old_service_key:
                os.environ['GCP_SERVICE_ACCOUNT_KEY'] = old_service_key
    
    def test_no_auto_mock_in_production(self):
        """Test that mock services are not auto-enabled in production"""
        # Clear any existing GCP credentials
        old_app_creds = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
        old_service_key = os.environ.get('GCP_SERVICE_ACCOUNT_KEY')
        
        if old_app_creds:
            del os.environ['GOOGLE_APPLICATION_CREDENTIALS'] 
        if old_service_key:
            del os.environ['GCP_SERVICE_ACCOUNT_KEY']
        
        try:
            settings = ApplicationSettings(
                environment='production',
                mock_gcs_service=False
            )
            
            # Should remain disabled in production
            assert settings.mock_gcs_service is False
            
        finally:
            # Restore environment
            if old_app_creds:
                os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = old_app_creds
            if old_service_key:
                os.environ['GCP_SERVICE_ACCOUNT_KEY'] = old_service_key
    
    def test_explicit_mock_override(self):
        """Test that explicit mock setting overrides auto-detection"""
        settings = ApplicationSettings(
            environment='development',
            mock_gcs_service=True  # Explicitly enabled
        )
        
        assert settings.mock_gcs_service is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])