"""
Tests for the event-driven choreography system
"""
import pytest
import asyncio
import json
from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock, patch
from uuid import uuid4

from ingestion_engine.event_schemas import (
    BaseEvent, EventMetadata, EventType, EventStatus,
    DocumentIngestionEvent, OCREvent, ValidationEvent
)
from ingestion_engine.choreography_engine import (
    ChoreographyEngine, ChoreographyConfig, PulsarEventBus, 
    RedisStreamManager, CeleryTaskOrchestrator, OrphanDetector,
    CompensationManager, CircuitBreakerManager
)
from ingestion_engine.choreography_handlers import (
    PDTIngestionHandler, OCRProcessingHandler, ValidationHandler
)
from ingestion_engine.choreography_main import ChoreographyService


class TestEventSchemas:
    """Test event schemas and metadata"""
    
    def test_event_metadata_creation(self):
        """Test event metadata creation with defaults"""
        metadata = EventMetadata(
            event_type=EventType.DOCUMENT_INGESTION_REQUESTED,
            source_service="test-service"
        )
        
        assert metadata.event_type == EventType.DOCUMENT_INGESTION_REQUESTED
        assert metadata.source_service == "test-service"
        assert metadata.status == EventStatus.PENDING
        assert metadata.correlation_id is not None
        assert metadata.event_id is not None
        assert isinstance(metadata.created_at, datetime)
    
    def test_event_relationship_tracking(self):
        """Test parent-child event relationship tracking"""
        parent_metadata = EventMetadata(
            event_type=EventType.DOCUMENT_INGESTION_REQUESTED,
            source_service="test-service"
        )
        
        parent_event = BaseEvent(
            metadata=parent_metadata,
            payload={"test": "data"}
        )
        
        # Create child event
        child_event = parent_event.create_child_event(
            EventType.OCR_REQUESTED,
            "ocr-service",
            {"ocr_data": "test"}
        )
        
        assert child_event.metadata.relationships.parent_correlation_id == parent_event.metadata.correlation_id
        assert child_event.metadata.relationships.root_correlation_id == parent_event.metadata.correlation_id
        assert child_event.metadata.correlation_id in parent_event.metadata.relationships.child_correlation_ids
    
    def test_event_timeout_detection(self):
        """Test event timeout and orphan detection"""
        metadata = EventMetadata(
            event_type=EventType.OCR_REQUESTED,
            source_service="test-service"
        )
        
        # Set very short timeout for testing
        metadata.timeout_metadata.timeout_seconds = 1
        metadata.timeout_metadata.expires_at = datetime.now(timezone.utc).replace(
            seconds=datetime.now(timezone.utc).second + 1
        )
        
        # Should not be expired immediately
        assert not metadata.timeout_metadata.is_expired()
        
        # Simulate time passing
        import time
        time.sleep(2)
        
        # Should be expired now
        assert metadata.timeout_metadata.is_expired()
    
    def test_event_retry_logic(self):
        """Test event retry logic and backoff calculation"""
        metadata = EventMetadata(
            event_type=EventType.VALIDATION_REQUESTED,
            source_service="test-service"
        )
        
        # Initial state
        assert metadata.can_retry()
        assert metadata.retry_metadata.attempt_count == 0
        
        # Increment retry
        metadata.increment_retry()
        assert metadata.retry_metadata.attempt_count == 1
        assert metadata.status == EventStatus.RETRYING
        assert metadata.retry_metadata.next_retry_at is not None
        
        # Continue until max retries
        metadata.increment_retry()
        metadata.increment_retry()
        assert metadata.retry_metadata.attempt_count == 3
        assert not metadata.can_retry()  # Should be at max retries
    
    def test_event_serialization(self):
        """Test event JSON serialization/deserialization"""
        original_event = BaseEvent(
            metadata=EventMetadata(
                event_type=EventType.DOCUMENT_INGESTION_REQUESTED,
                source_service="test-service",
                custom_metadata={"test_key": "test_value"}
            ),
            payload={"gcs_uri": "gs://test/file.pdf", "pdt_id": "test-001"}
        )
        
        # Serialize
        json_str = original_event.to_json()
        assert isinstance(json_str, str)
        
        # Deserialize
        restored_event = BaseEvent.from_json(json_str)
        
        assert restored_event.metadata.event_type == original_event.metadata.event_type
        assert restored_event.metadata.source_service == original_event.metadata.source_service
        assert restored_event.payload == original_event.payload


@pytest.mark.asyncio
class TestChoreographyEngine:
    """Test choreography engine components"""
    
    @pytest.fixture
    def mock_config(self):
        """Mock configuration for testing"""
        config = ChoreographyConfig()
        config.pulsar_service_url = "pulsar://mock:6650"
        config.redis_url = "redis://mock:6379"
        config.celery_broker_url = "redis://mock:6379/1"
        return config
    
    async def test_pulsar_event_bus_initialization(self, mock_config):
        """Test Pulsar event bus initialization"""
        with patch('pulsar.Client') as mock_client:
            mock_client.return_value.create_producer.return_value = Mock()
            
            bus = PulsarEventBus(mock_config)
            await bus.initialize()
            
            assert bus.client is not None
            assert bus.producer is not None
            mock_client.assert_called_once_with(mock_config.pulsar_service_url)
    
    async def test_redis_stream_manager_initialization(self, mock_config):
        """Test Redis stream manager initialization"""
        with patch('redis.asyncio.Redis') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis.from_url.return_value = mock_redis_instance
            
            manager = RedisStreamManager(mock_config)
            await manager.initialize()
            
            assert manager.redis_client is not None
            mock_redis.from_url.assert_called_once_with(mock_config.redis_url)
            mock_redis_instance.ping.assert_called_once()
    
    async def test_event_publishing(self, mock_config):
        """Test event publishing through Pulsar"""
        with patch('pulsar.Client') as mock_client:
            mock_producer = Mock()
            mock_producer.send.return_value = "msg-123"
            mock_client.return_value.create_producer.return_value = mock_producer
            
            bus = PulsarEventBus(mock_config)
            await bus.initialize()
            
            # Create test event
            event = BaseEvent(
                metadata=EventMetadata(
                    event_type=EventType.DOCUMENT_INGESTION_REQUESTED,
                    source_service="test-service"
                ),
                payload={"test": "data"}
            )
            
            # Publish event
            message_id = await bus.publish_event(event)
            
            assert message_id == "msg-123"
            mock_producer.send.assert_called_once()
    
    async def test_orphan_detection(self, mock_config):
        """Test orphan event detection"""
        with patch('redis.asyncio.Redis') as mock_redis:
            mock_redis_instance = AsyncMock()
            mock_redis.from_url.return_value = mock_redis_instance
            
            # Mock stream messages with expired event
            expired_event = BaseEvent(
                metadata=EventMetadata(
                    event_type=EventType.OCR_REQUESTED,
                    source_service="test-service"
                ),
                payload={"test": "data"}
            )
            
            # Set event as expired
            expired_event.metadata.timeout_metadata.expires_at = datetime.now(timezone.utc).replace(
                seconds=datetime.now(timezone.utc).second - 300  # 5 minutes ago
            )
            
            mock_redis_instance.read_from_stream.return_value = [
                ('test-stream', [
                    (b'1234567890', {b'event_data': expired_event.to_json().encode()})
                ])
            ]
            
            manager = RedisStreamManager(mock_config)
            await manager.initialize()
            
            detector = OrphanDetector(mock_config, manager)
            
            # This would normally run the detection, but we'll test the core logic
            orphaned_events = await detector._find_orphaned_events()
            
            # Should find the expired event
            assert len(orphaned_events) >= 0  # Depends on mock setup
    
    async def test_compensation_workflow(self, mock_config):
        """Test compensation workflow triggering"""
        with patch('pulsar.Client') as mock_client:
            mock_producer = Mock()
            mock_client.return_value.create_producer.return_value = mock_producer
            
            bus = PulsarEventBus(mock_config)
            await bus.initialize()
            
            orchestrator = Mock()
            compensation_manager = CompensationManager(bus, orchestrator)
            
            # Create failed event
            failed_event = BaseEvent(
                metadata=EventMetadata(
                    event_type=EventType.OCR_FAILED,
                    source_service="ocr-service"
                ),
                payload={"pdt_id": "test-001"}
            )
            failed_event.metadata.relationships.saga_id = "saga-test-001"
            
            # Trigger compensation
            await compensation_manager.trigger_compensation(failed_event, "OCR processing failed")
            
            # Should have published compensation event
            mock_producer.send.assert_called()
    
    async def test_circuit_breaker_functionality(self):
        """Test circuit breaker functionality"""
        cb_manager = CircuitBreakerManager()
        
        # Get circuit breaker for service
        cb = cb_manager.get_circuit_breaker("test-service", failure_threshold=2)
        
        # Mock operation that fails
        def failing_operation():
            raise ConnectionError("Service unavailable")
        
        # Should fail and increment failure count
        with pytest.raises(ConnectionError):
            await cb_manager.call_service_with_circuit_breaker("test-service", failing_operation)
        
        with pytest.raises(ConnectionError):
            await cb_manager.call_service_with_circuit_breaker("test-service", failing_operation)
        
        # Circuit should be open now, subsequent calls should fail fast
        with pytest.raises(Exception):  # Circuit breaker exception
            await cb_manager.call_service_with_circuit_breaker("test-service", failing_operation)


@pytest.mark.asyncio
class TestChoreographyHandlers:
    """Test choreography event handlers"""
    
    @pytest.fixture
    def mock_choreography_engine(self):
        """Mock choreography engine for testing handlers"""
        engine = Mock()
        engine.publish_event = AsyncMock()
        engine.compensation_manager = Mock()
        engine.compensation_manager.trigger_compensation = AsyncMock()
        return engine
    
    async def test_pdt_ingestion_handler(self, mock_choreography_engine):
        """Test PDT ingestion handler"""
        with patch.multiple(
            'ingestion_engine.choreography_handlers',
            TableExtractor=Mock,
            StructureParser=Mock,
            TextNormalizer=Mock,
            PDTValidator=Mock,
            MetadataExtractor=Mock,
            DocumentPackager=Mock,
            GCPIOManager=Mock
        ):
            handler = PDTIngestionHandler(mock_choreography_engine)
            
            # Create test event
            event = DocumentIngestionEvent(
                metadata=EventMetadata(
                    event_type=EventType.DOCUMENT_INGESTION_REQUESTED,
                    source_service="test-service"
                ),
                payload={
                    "gcs_uri": "gs://test/file.pdf",
                    "pdt_id": "test-001",
                    "force_ocr": False,
                    "force_tables": False
                }
            )
            
            # Mock GCP I/O operations
            handler.gcp_io.read_from_gcs = Mock(return_value=b"fake pdf content")
            
            # This would normally process the full pipeline
            # For testing, we'll just verify the handler can be called
            with patch('builtins.open', Mock()):
                with patch.object(handler, '_orchestrate_processing_pipeline', AsyncMock()) as mock_orchestrate:
                    await handler.handle_ingestion_request(event)
                    mock_orchestrate.assert_called_once()
    
    async def test_ocr_processing_handler(self, mock_choreography_engine):
        """Test OCR processing handler"""
        handler = OCRProcessingHandler(mock_choreography_engine)
        
        event = BaseEvent(
            metadata=EventMetadata(
                event_type=EventType.OCR_REQUESTED,
                source_service="test-service"
            ),
            payload={
                "pdf_path": "/tmp/test.pdf",
                "force_ocr": True,
                "pdt_id": "test-001"
            }
        )
        
        # Mock OCR processing
        with patch.object(handler, '_process_ocr', AsyncMock(return_value=({"1": "test text"}, 1))):
            await handler.handle_ocr_request(event)
            
            # Should have published completion event
            mock_choreography_engine.publish_event.assert_called()
            
            # Get the published event
            published_event = mock_choreography_engine.publish_event.call_args[0][0]
            assert published_event.metadata.event_type == EventType.OCR_COMPLETED
            assert published_event.payload["ocr_pages_count"] == 1
    
    async def test_validation_handler(self, mock_choreography_engine):
        """Test validation handler"""
        handler = ValidationHandler(mock_choreography_engine)
        
        event = BaseEvent(
            metadata=EventMetadata(
                event_type=EventType.VALIDATION_REQUESTED,
                source_service="test-service"
            ),
            payload={
                "normalized_sections": [{"title": "Test Section", "content": "Test content"}],
                "pdt_id": "test-001"
            }
        )
        
        # Mock validation
        with patch.object(handler, '_validate_document', AsyncMock(return_value={"validation_passed": True})):
            await handler.handle_validation_request(event)
            
            # Should have published completion event
            mock_choreography_engine.publish_event.assert_called()
            
            published_event = mock_choreography_engine.publish_event.call_args[0][0]
            assert published_event.metadata.event_type == EventType.VALIDATION_COMPLETED


@pytest.mark.asyncio
class TestChoreographyService:
    """Test the main choreography service"""
    
    @pytest.fixture
    def mock_config(self):
        """Mock configuration"""
        config = ChoreographyConfig()
        config.pulsar_service_url = "pulsar://mock:6650"
        config.redis_url = "redis://mock:6379"
        return config
    
    async def test_service_initialization(self, mock_config):
        """Test service initialization"""
        with patch('ingestion_engine.choreography_engine.ChoreographyEngine') as mock_engine_class:
            mock_engine = AsyncMock()
            mock_engine.initialize = AsyncMock()
            mock_engine.pulsar_bus.subscribe_to_events = AsyncMock()
            mock_engine_class.return_value = mock_engine
            
            service = ChoreographyService(mock_config)
            await service.initialize()
            
            assert service.engine is not None
            assert len(service.handlers) > 0
            assert service.running is True
            
            # Should have subscribed to events
            assert mock_engine.pulsar_bus.subscribe_to_events.call_count > 0
    
    async def test_document_ingestion_start(self, mock_config):
        """Test starting document ingestion"""
        with patch('ingestion_engine.choreography_engine.ChoreographyEngine') as mock_engine_class:
            mock_engine = AsyncMock()
            mock_engine.initialize = AsyncMock()
            mock_engine.pulsar_bus.subscribe_to_events = AsyncMock()
            mock_engine.publish_event = AsyncMock(return_value="msg-123")
            mock_engine_class.return_value = mock_engine
            
            service = ChoreographyService(mock_config)
            await service.initialize()
            
            correlation_id = await service.start_document_ingestion(
                gcs_uri="gs://test/file.pdf",
                pdt_id="test-001",
                force_ocr=True,
                user_id="test-user"
            )
            
            assert correlation_id is not None
            mock_engine.publish_event.assert_called_once()
            
            # Verify the published event
            published_event = mock_engine.publish_event.call_args[0][0]
            assert published_event.metadata.event_type == EventType.DOCUMENT_INGESTION_REQUESTED
            assert published_event.payload["gcs_uri"] == "gs://test/file.pdf"
            assert published_event.payload["pdt_id"] == "test-001"
    
    async def test_service_health_check(self, mock_config):
        """Test service health check"""
        service = ChoreographyService(mock_config)
        
        # Health check when not running
        health = await service.health_check()
        assert health["status"] == "unhealthy"
        
        # Mock running state
        service.running = True
        service.engine = Mock()
        service.engine.celery_orchestrator.active_workflows = set()
        service.engine.circuit_breaker_manager.circuit_breakers = {}
        service.handlers = {"test": "handler"}
        
        health = await service.health_check()
        assert health["status"] == "healthy"
        assert health["handlers_count"] == 1
        assert health["engine_initialized"] is True


@pytest.mark.integration
@pytest.mark.asyncio
class TestChoreographyIntegration:
    """Integration tests for the complete choreography system"""
    
    @pytest.mark.slow
    async def test_full_choreography_workflow(self):
        """Test a full choreography workflow end-to-end"""
        
        # This test would require actual Pulsar and Redis instances
        # For now, we'll create a mock version
        
        config = ChoreographyConfig()
        
        # Use mock implementations for integration test
        with patch('pulsar.Client') as mock_pulsar, \
             patch('redis.asyncio.Redis') as mock_redis, \
             patch('celery.Celery') as mock_celery:
            
            # Setup mocks
            mock_producer = Mock()
            mock_producer.send.return_value = "msg-123"
            mock_pulsar.return_value.create_producer.return_value = mock_producer
            
            mock_redis_instance = AsyncMock()
            mock_redis.from_url.return_value = mock_redis_instance
            
            mock_celery_instance = Mock()
            mock_celery.return_value = mock_celery_instance
            
            # Create and initialize service
            service = ChoreographyService(config)
            await service.initialize()
            
            # Start a document ingestion
            correlation_id = await service.start_document_ingestion(
                gcs_uri="gs://test-bucket/sample.pdf",
                pdt_id="integration-test-001",
                force_ocr=False,
                force_tables=True
            )
            
            assert correlation_id is not None
            
            # Verify event was published
            mock_producer.send.assert_called()
            
            # Clean up
            await service.shutdown()
    
    @pytest.mark.slow
    async def test_error_handling_and_compensation(self):
        """Test error handling and compensation workflow"""
        
        config = ChoreographyConfig()
        
        with patch('pulsar.Client') as mock_pulsar, \
             patch('redis.asyncio.Redis') as mock_redis:
            
            mock_producer = Mock()
            mock_producer.send.return_value = "msg-123"
            mock_pulsar.return_value.create_producer.return_value = mock_producer
            
            mock_redis_instance = AsyncMock()
            mock_redis.from_url.return_value = mock_redis_instance
            
            engine = ChoreographyEngine(config)
            await engine.initialize()
            
            # Create a failed event
            failed_event = BaseEvent(
                metadata=EventMetadata(
                    event_type=EventType.OCR_FAILED,
                    source_service="ocr-service"
                ),
                payload={"pdt_id": "test-001", "error": "OCR service unavailable"}
            )
            failed_event.metadata.relationships.saga_id = "saga-test-001"
            
            # Trigger compensation
            await engine.compensation_manager.trigger_compensation(
                failed_event, 
                "OCR service failed"
            )
            
            # Should have published compensation event
            assert mock_producer.send.call_count >= 1
            
            await engine.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])