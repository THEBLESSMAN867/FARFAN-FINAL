"""
Tests for intelligent OCR decision system and cloud caching
"""

import pytest
import tempfile
import json
import hashlib
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from PIL import Image
import numpy as np

from ingestion_engine.ocr import (
    IntelligentOCRDecisionSystem,
    CloudOCRCache,
    IntelligentOCRProcessor,
    DocumentCharacteristics,
    OCRDecision,
    OCRCacheEntry
)
from config_consolidated.settings import get_settings


@pytest.fixture
def settings():
    """Test settings fixture."""
    settings = get_settings()
    # Override with test values
    settings.ocr.max_file_size_mb = 10.0
    settings.ocr.max_page_count = 50
    settings.ocr.cost_per_page = 0.001
    settings.ocr.max_cost_threshold = 1.0
    settings.ocr.enable_cache = True
    settings.ocr.cache_bucket = 'test-ocr-cache'
    return settings


@pytest.fixture
def sample_image():
    """Create sample PIL image for testing."""
    # Create a simple test image
    img_array = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
    return Image.fromarray(img_array)


@pytest.fixture
def sample_document_characteristics():
    """Sample document characteristics for testing."""
    return DocumentCharacteristics(
        file_size_mb=5.0,
        page_count=20,
        avg_text_density=0.3,
        image_complexity_score=0.5,
        has_tables=True,
        has_images=False,
        estimated_processing_time=10.0
    )


class TestIntelligentOCRDecisionSystem:
    """Test intelligent OCR decision system."""
    
    def test_initialization(self, settings):
        """Test decision system initialization."""
        system = IntelligentOCRDecisionSystem(settings)
        assert system.settings == settings
        assert system.ocr_settings == settings.ocr
    
    def test_calculate_text_density(self, settings, sample_image):
        """Test text density calculation."""
        system = IntelligentOCRDecisionSystem(settings)
        density = system._calculate_text_density(sample_image)
        
        assert isinstance(density, float)
        assert 0.0 <= density <= 1.0
    
    def test_calculate_image_complexity(self, settings, sample_image):
        """Test image complexity calculation."""
        system = IntelligentOCRDecisionSystem(settings)
        complexity = system._calculate_image_complexity(sample_image)
        
        assert isinstance(complexity, float)
        assert 0.0 <= complexity <= 1.0
    
    @patch('ingestion_engine.ocr.Path')
    def test_evaluate_document(self, mock_path, settings, sample_image):
        """Test document evaluation."""
        # Mock file size
        mock_stat = Mock()
        mock_stat.st_size = 5 * 1024 * 1024  # 5MB
        mock_path.return_value.stat.return_value = mock_stat
        
        system = IntelligentOCRDecisionSystem(settings)
        page_images = [sample_image, sample_image]
        
        characteristics = system.evaluate_document('test.pdf', page_images)
        
        assert isinstance(characteristics, DocumentCharacteristics)
        assert characteristics.file_size_mb == 5.0
        assert characteristics.page_count == 2
        assert 0.0 <= characteristics.avg_text_density <= 1.0
        assert 0.0 <= characteristics.image_complexity_score <= 1.0
    
    def test_make_ocr_decision_should_process(self, settings, sample_document_characteristics):
        """Test OCR decision when document should be processed."""
        system = IntelligentOCRDecisionSystem(settings)
        decision = system.make_ocr_decision(sample_document_characteristics)
        
        assert isinstance(decision, OCRDecision)
        assert decision.should_process == True
        assert decision.estimated_cost == 0.02  # 20 pages * 0.001
        assert decision.confidence > 0.0
        assert len(decision.decision_reasons) > 0
    
    def test_make_ocr_decision_file_too_large(self, settings):
        """Test OCR decision when file is too large."""
        large_doc = DocumentCharacteristics(
            file_size_mb=15.0,  # Exceeds 10MB limit
            page_count=20,
            avg_text_density=0.3,
            image_complexity_score=0.5,
            has_tables=True,
            has_images=False,
            estimated_processing_time=10.0
        )
        
        system = IntelligentOCRDecisionSystem(settings)
        decision = system.make_ocr_decision(large_doc)
        
        assert decision.should_process == False
        assert "File size" in decision.decision_reasons[0]
        assert "splitting" in decision.alternative_suggestions[0].lower()
    
    def test_make_ocr_decision_too_many_pages(self, settings):
        """Test OCR decision when document has too many pages."""
        large_doc = DocumentCharacteristics(
            file_size_mb=5.0,
            page_count=60,  # Exceeds 50 page limit
            avg_text_density=0.3,
            image_complexity_score=0.5,
            has_tables=True,
            has_images=False,
            estimated_processing_time=10.0
        )
        
        system = IntelligentOCRDecisionSystem(settings)
        decision = system.make_ocr_decision(large_doc)
        
        assert decision.should_process == False
        assert "Page count" in decision.decision_reasons[0]
        assert "batches" in decision.alternative_suggestions[0].lower()
    
    def test_make_ocr_decision_high_cost(self, settings):
        """Test OCR decision when cost is too high."""
        expensive_doc = DocumentCharacteristics(
            file_size_mb=5.0,
            page_count=2000,  # High page count
            avg_text_density=0.3,
            image_complexity_score=0.5,
            has_tables=True,
            has_images=False,
            estimated_processing_time=10.0
        )
        
        system = IntelligentOCRDecisionSystem(settings)
        decision = system.make_ocr_decision(expensive_doc)
        
        assert decision.should_process == False
        assert "cost" in decision.decision_reasons[0].lower()
        assert "local" in decision.alternative_suggestions[0].lower()
    
    def test_make_ocr_decision_high_text_density(self, settings):
        """Test OCR decision when text density is already high."""
        high_density_doc = DocumentCharacteristics(
            file_size_mb=5.0,
            page_count=20,
            avg_text_density=0.9,  # Very high text density
            image_complexity_score=0.5,
            has_tables=True,
            has_images=False,
            estimated_processing_time=10.0
        )
        
        system = IntelligentOCRDecisionSystem(settings)
        decision = system.make_ocr_decision(high_density_doc)
        
        assert decision.should_process == False
        assert "text density" in decision.decision_reasons[0].lower()
        assert "direct" in decision.alternative_suggestions[0].lower()


class TestCloudOCRCache:
    """Test cloud OCR cache functionality."""
    
    @patch('ingestion_engine.ocr.storage.Client')
    def test_initialization(self, mock_storage_client, settings):
        """Test cache initialization."""
        cache = CloudOCRCache(settings)
        assert cache.settings == settings
        assert cache.ocr_settings == settings.ocr
        mock_storage_client.assert_called_once()
    
    def test_generate_document_hash(self, settings):
        """Test document hash generation."""
        cache = CloudOCRCache(settings)
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write("test content")
            temp_file = f.name
        
        try:
            hash1 = cache.generate_document_hash(temp_file)
            hash2 = cache.generate_document_hash(temp_file)
            
            assert hash1 == hash2  # Same file should generate same hash
            assert len(hash1) == 64  # SHA256 hex length
            
            # Test with additional context
            context = {'test': 'value'}
            hash3 = cache.generate_document_hash(temp_file, context)
            assert hash3 != hash1  # Different context should give different hash
            
        finally:
            import os
            os.unlink(temp_file)
    
    def test_get_cache_key(self, settings):
        """Test cache key generation."""
        cache = CloudOCRCache(settings)
        document_hash = "abcdef123456"
        
        key = cache.get_cache_key(document_hash)
        expected = f"{settings.ocr.cache_key_prefix}{document_hash}"
        
        assert key == expected
    
    @patch('ingestion_engine.ocr.storage.Client')
    def test_cache_entry_serialization(self, mock_storage_client, settings):
        """Test OCR cache entry serialization."""
        now = datetime.utcnow()
        expiration = now + timedelta(days=90)
        
        entry = OCRCacheEntry(
            document_hash="test_hash",
            ocr_results={"1": "page 1 text", "2": "page 2 text"},
            processing_metadata={"provider": "google_vision"},
            timestamp=now,
            expiration_date=expiration
        )
        
        # Test serialization
        entry_dict = entry.to_dict()
        assert entry_dict['document_hash'] == "test_hash"
        assert entry_dict['ocr_results']['1'] == "page 1 text"
        
        # Test deserialization
        restored_entry = OCRCacheEntry.from_dict(entry_dict)
        assert restored_entry.document_hash == "test_hash"
        assert restored_entry.ocr_results["1"] == "page 1 text"
        assert restored_entry.timestamp == now
        assert restored_entry.expiration_date == expiration
    
    def test_cache_entry_expiration(self, settings):
        """Test cache entry expiration checking."""
        now = datetime.utcnow()
        
        # Create expired entry
        expired_entry = OCRCacheEntry(
            document_hash="test",
            ocr_results={},
            processing_metadata={},
            timestamp=now - timedelta(days=100),
            expiration_date=now - timedelta(days=1)
        )
        
        # Create valid entry
        valid_entry = OCRCacheEntry(
            document_hash="test",
            ocr_results={},
            processing_metadata={},
            timestamp=now,
            expiration_date=now + timedelta(days=90)
        )
        
        assert expired_entry.is_expired() == True
        assert valid_entry.is_expired() == False


class TestIntelligentOCRProcessor:
    """Test main intelligent OCR processor."""
    
    @patch('ingestion_engine.ocr.CloudOCRCache')
    @patch('ingestion_engine.ocr.IntelligentOCRDecisionSystem')
    def test_initialization(self, mock_decision_system, mock_cache, settings):
        """Test processor initialization."""
        processor = IntelligentOCRProcessor(settings)
        
        assert processor.settings == settings
        mock_decision_system.assert_called_once_with(settings)
        mock_cache.assert_called_once_with(settings)
    
    @patch('ingestion_engine.ocr.CloudOCRCache')
    @patch('ingestion_engine.ocr.IntelligentOCRDecisionSystem')
    def test_process_document_with_cache_hit(self, mock_decision_system, mock_cache, settings, sample_image):
        """Test document processing with cache hit."""
        # Mock cache hit
        cached_entry = OCRCacheEntry(
            document_hash="test_hash",
            ocr_results={"1": "cached text"},
            processing_metadata={"provider": "google_vision"},
            timestamp=datetime.utcnow(),
            expiration_date=datetime.utcnow() + timedelta(days=90)
        )
        
        mock_cache_instance = Mock()
        mock_cache_instance.get_cached_results.return_value = cached_entry
        mock_cache_instance.generate_document_hash.return_value = "test_hash"
        mock_cache.return_value = mock_cache_instance
        
        processor = IntelligentOCRProcessor(settings)
        
        with tempfile.NamedTemporaryFile(suffix='.pdf') as temp_file:
            result = processor.process_document(temp_file.name, [sample_image])
        
        assert result['success'] == True
        assert result['cached'] == True
        assert result['ocr_results'] == {"1": "cached text"}
        assert result['document_hash'] == "test_hash"
    
    @patch('ingestion_engine.ocr.run_cloud_ocr')
    @patch('ingestion_engine.ocr.CloudOCRCache')
    @patch('ingestion_engine.ocr.IntelligentOCRDecisionSystem')
    def test_process_document_decision_skip(self, mock_decision_system, mock_cache, mock_cloud_ocr, settings, sample_image):
        """Test document processing when decision is to skip OCR."""
        # Mock no cache hit
        mock_cache_instance = Mock()
        mock_cache_instance.get_cached_results.return_value = None
        mock_cache_instance.generate_document_hash.return_value = "test_hash"
        mock_cache.return_value = mock_cache_instance
        
        # Mock decision to skip
        decision = OCRDecision(
            should_process=False,
            estimated_cost=10.0,
            decision_reasons=["File too large"],
            confidence=0.9,
            alternative_suggestions=["Split document"]
        )
        
        characteristics = DocumentCharacteristics(
            file_size_mb=15.0,
            page_count=20,
            avg_text_density=0.3,
            image_complexity_score=0.5,
            has_tables=True,
            has_images=False,
            estimated_processing_time=10.0
        )
        
        mock_decision_instance = Mock()
        mock_decision_instance.evaluate_document.return_value = characteristics
        mock_decision_instance.make_ocr_decision.return_value = decision
        mock_decision_system.return_value = mock_decision_instance
        
        processor = IntelligentOCRProcessor(settings)
        
        with tempfile.NamedTemporaryFile(suffix='.pdf') as temp_file:
            result = processor.process_document(temp_file.name, [sample_image])
        
        assert result['success'] == False
        assert result['cached'] == False
        assert "skipped" in result['message']
        assert result['decision']['should_process'] == False
    
    @patch('ingestion_engine.ocr.run_cloud_ocr')
    @patch('ingestion_engine.ocr.CloudOCRCache')
    @patch('ingestion_engine.ocr.IntelligentOCRDecisionSystem')
    def test_process_document_success(self, mock_decision_system, mock_cache, mock_cloud_ocr, settings, sample_image):
        """Test successful document processing."""
        # Mock no cache hit
        mock_cache_instance = Mock()
        mock_cache_instance.get_cached_results.return_value = None
        mock_cache_instance.generate_document_hash.return_value = "test_hash"
        mock_cache_instance.store_cache_entry.return_value = True
        mock_cache.return_value = mock_cache_instance
        
        # Mock decision to process
        decision = OCRDecision(
            should_process=True,
            estimated_cost=0.02,
            decision_reasons=["Low text density"],
            confidence=0.9,
            alternative_suggestions=[]
        )
        
        characteristics = DocumentCharacteristics(
            file_size_mb=5.0,
            page_count=2,
            avg_text_density=0.1,
            image_complexity_score=0.5,
            has_tables=True,
            has_images=False,
            estimated_processing_time=1.0
        )
        
        mock_decision_instance = Mock()
        mock_decision_instance.evaluate_document.return_value = characteristics
        mock_decision_instance.make_ocr_decision.return_value = decision
        mock_decision_system.return_value = mock_decision_instance
        
        # Mock cloud OCR response
        mock_cloud_ocr.return_value = {
            'text': 'OCR processed text',
            'confidence': 0.95,
            'provider': 'google_vision'
        }
        
        processor = IntelligentOCRProcessor(settings)
        
        with tempfile.NamedTemporaryFile(suffix='.pdf') as temp_file:
            result = processor.process_document(temp_file.name, [sample_image])
        
        assert result['success'] == True
        assert result['cached'] == False
        assert result['cache_stored'] == True
        assert '1' in result['ocr_results']
        assert result['processing_metadata']['actual_provider'] == 'google_vision'


@pytest.mark.integration
class TestOCRIntegration:
    """Integration tests for OCR system."""
    
    @pytest.mark.skip("Requires Google Cloud credentials")
    def test_google_vision_integration(self, sample_image):
        """Test Google Vision API integration."""
        from ingestion_engine.ocr import run_cloud_ocr
        
        result = run_cloud_ocr(sample_image, 'google_vision')
        
        assert 'text' in result
        assert 'confidence' in result
        assert 'provider' in result
        assert result['provider'] == 'google_vision'
    
    @pytest.mark.skip("Requires Google Cloud Storage setup")
    def test_cache_integration(self, settings):
        """Test cache integration with Google Cloud Storage."""
        cache = CloudOCRCache(settings)
        
        ocr_results = {"1": "test page 1", "2": "test page 2"}
        metadata = {"provider": "test", "processing_time": 1.0}
        
        # Store cache entry
        success = cache.store_cache_entry("test_hash", ocr_results, metadata)
        assert success == True
        
        # Retrieve cache entry
        retrieved = cache.get_cached_results("test_hash")
        assert retrieved is not None
        assert retrieved.ocr_results == ocr_results
        assert retrieved.processing_metadata == metadata


if __name__ == "__main__":
    pytest.main([__file__])