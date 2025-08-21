"""
Event-driven choreography engine using Apache Pulsar and Redis Streams
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Callable, Set, Union
import json
import hashlib

import pulsar
import redis.asyncio as redis
from celery import Celery
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from circuit_breaker import CircuitBreaker
from prometheus_client import Counter, Histogram, Gauge, start_http_server

from .event_schemas import (
    BaseEvent, EventMetadata, EventStatus, EventType, 
    DocumentIngestionEvent, OCREvent, TableExtractionEvent, 
    ValidationEvent, PackagingEvent, CompensationEvent, SystemEvent
)

# Metrics
event_published_counter = Counter('choreography_events_published_total', 'Total events published', ['event_type'])
event_processed_counter = Counter('choreography_events_processed_total', 'Total events processed', ['event_type', 'status'])
event_processing_time = Histogram('choreography_event_processing_seconds', 'Event processing time', ['event_type'])
active_workflows_gauge = Gauge('choreography_active_workflows', 'Number of active workflows')
queue_depth_gauge = Gauge('choreography_queue_depth', 'Queue depth', ['queue_name'])
circuit_breaker_state_gauge = Gauge('choreography_circuit_breaker_state', 'Circuit breaker state', ['service'])


class ChoreographyConfig:
    """Configuration for choreography engine"""
    
    def __init__(self):
        # Pulsar configuration
        self.pulsar_service_url = "pulsar://localhost:6650"
        self.pulsar_topic_prefix = "pdt-ingestion"
        self.pulsar_subscription_name = "choreography-engine"
        
        # Redis configuration  
        self.redis_url = "redis://localhost:6379"
        self.redis_stream_prefix = "pdt-stream"
        self.redis_consumer_group = "choreography-consumers"
        
        # Celery configuration
        self.celery_broker_url = "redis://localhost:6379/1"
        self.celery_result_backend = "redis://localhost:6379/2"
        
        # Backpressure and scaling
        self.max_queue_depth = 10000
        self.consumer_group_size = 5
        self.scale_up_threshold = 0.8  # Scale up when queue is 80% full
        self.scale_down_threshold = 0.2  # Scale down when queue is 20% full
        
        # Circuit breaker configuration
        self.circuit_breaker_failure_threshold = 5
        self.circuit_breaker_recovery_timeout = 60
        self.circuit_breaker_expected_exception = Exception
        
        # Orphan detection
        self.orphan_detection_interval = 300  # 5 minutes
        self.orphan_timeout_multiplier = 3  # 3x normal timeout


class PulsarEventBus:
    """Apache Pulsar event bus implementation"""
    
    def __init__(self, config: ChoreographyConfig):
        self.config = config
        self.client = None
        self.producer = None
        self.consumers: Dict[str, pulsar.Consumer] = {}
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self):
        """Initialize Pulsar client and producer"""
        try:
            self.client = pulsar.Client(self.config.pulsar_service_url)
            self.producer = self.client.create_producer(
                topic=f"{self.config.pulsar_topic_prefix}-events",
                compression_type=pulsar.CompressionType.LZ4,
                batching_enabled=True,
                batching_max_messages=100,
                batching_max_publish_delay_ms=100
            )
            self.logger.info("Pulsar event bus initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize Pulsar event bus: {e}")
            raise
    
    async def publish_event(self, event: BaseEvent) -> str:
        """Publish event to Pulsar topic"""
        try:
            event_data = event.to_json().encode('utf-8')
            message_id = self.producer.send(
                event_data,
                properties={
                    'event_type': event.metadata.event_type.value,
                    'correlation_id': event.metadata.correlation_id,
                    'source_service': event.metadata.source_service
                }
            )
            
            event_published_counter.labels(event_type=event.metadata.event_type.value).inc()
            self.logger.info(f"Published event {event.metadata.event_id} with message_id {message_id}")
            return str(message_id)
            
        except Exception as e:
            self.logger.error(f"Failed to publish event {event.metadata.event_id}: {e}")
            raise
    
    async def subscribe_to_events(
        self, 
        event_types: List[EventType], 
        handler: Callable[[BaseEvent], Any],
        consumer_name: str = None
    ) -> str:
        """Subscribe to specific event types"""
        try:
            subscription_name = consumer_name or f"{self.config.pulsar_subscription_name}-{hash(str(event_types))}"
            
            consumer = self.client.subscribe(
                topic=f"{self.config.pulsar_topic_prefix}-events",
                subscription_name=subscription_name,
                consumer_type=pulsar.ConsumerType.Shared,
                message_listener=lambda consumer, message: self._handle_pulsar_message(message, handler, event_types)
            )
            
            self.consumers[subscription_name] = consumer
            self.logger.info(f"Subscribed to events {event_types} with subscription {subscription_name}")
            return subscription_name
            
        except Exception as e:
            self.logger.error(f"Failed to subscribe to events {event_types}: {e}")
            raise
    
    def _handle_pulsar_message(self, message, handler: Callable, event_types: List[EventType]):
        """Handle incoming Pulsar message"""
        try:
            event_data = json.loads(message.data().decode('utf-8'))
            event = BaseEvent(**event_data)
            
            if event.metadata.event_type in event_types:
                asyncio.create_task(self._process_event_with_metrics(event, handler))
            
            message.acknowledge()
            
        except Exception as e:
            self.logger.error(f"Failed to handle Pulsar message: {e}")
            message.negative_acknowledge()
    
    async def _process_event_with_metrics(self, event: BaseEvent, handler: Callable):
        """Process event with metrics tracking"""
        start_time = datetime.now()
        status = 'success'
        
        try:
            await handler(event)
            event_processed_counter.labels(
                event_type=event.metadata.event_type.value, 
                status='success'
            ).inc()
        except Exception as e:
            status = 'error'
            event_processed_counter.labels(
                event_type=event.metadata.event_type.value, 
                status='error'
            ).inc()
            self.logger.error(f"Event processing failed: {e}")
            raise
        finally:
            processing_time = (datetime.now() - start_time).total_seconds()
            event_processing_time.labels(event_type=event.metadata.event_type.value).observe(processing_time)
    
    async def close(self):
        """Close Pulsar connections"""
        for consumer in self.consumers.values():
            consumer.close()
        
        if self.producer:
            self.producer.close()
        
        if self.client:
            self.client.close()


class RedisStreamManager:
    """Redis Streams manager for queue depth monitoring and backpressure"""
    
    def __init__(self, config: ChoreographyConfig):
        self.config = config
        self.redis_client = None
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self):
        """Initialize Redis connection"""
        try:
            self.redis_client = redis.Redis.from_url(self.config.redis_url)
            await self.redis_client.ping()
            self.logger.info("Redis stream manager initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize Redis stream manager: {e}")
            raise
    
    async def add_to_stream(self, stream_name: str, data: Dict[str, Any]) -> str:
        """Add event to Redis stream"""
        try:
            stream_id = await self.redis_client.xadd(
                f"{self.config.redis_stream_prefix}-{stream_name}",
                data
            )
            return stream_id.decode('utf-8')
        except Exception as e:
            self.logger.error(f"Failed to add to stream {stream_name}: {e}")
            raise
    
    async def get_stream_length(self, stream_name: str) -> int:
        """Get current stream length for backpressure monitoring"""
        try:
            length = await self.redis_client.xlen(f"{self.config.redis_stream_prefix}-{stream_name}")
            queue_depth_gauge.labels(queue_name=stream_name).set(length)
            return length
        except Exception as e:
            self.logger.error(f"Failed to get stream length for {stream_name}: {e}")
            return 0
    
    async def create_consumer_group(self, stream_name: str, group_name: str = None):
        """Create consumer group for stream"""
        try:
            group = group_name or self.config.redis_consumer_group
            await self.redis_client.xgroup_create(
                f"{self.config.redis_stream_prefix}-{stream_name}",
                group,
                id='0',
                mkstream=True
            )
        except redis.ResponseError as e:
            if "BUSYGROUP" not in str(e):
                raise
    
    async def read_from_stream(
        self, 
        stream_name: str, 
        consumer_name: str,
        count: int = 1,
        block: int = 1000
    ) -> List[Dict[str, Any]]:
        """Read from Redis stream as consumer"""
        try:
            messages = await self.redis_client.xreadgroup(
                self.config.redis_consumer_group,
                consumer_name,
                {f"{self.config.redis_stream_prefix}-{stream_name}": '>'},
                count=count,
                block=block
            )
            
            return messages
        except Exception as e:
            self.logger.error(f"Failed to read from stream {stream_name}: {e}")
            return []
    
    async def close(self):
        """Close Redis connection"""
        if self.redis_client:
            await self.redis_client.close()


class CeleryTaskOrchestrator:
    """Celery-based task orchestrator with dead letter queue management"""
    
    def __init__(self, config: ChoreographyConfig):
        self.config = config
        self.celery_app = None
        self.logger = logging.getLogger(__name__)
        self.active_workflows: Set[str] = set()
    
    def initialize(self):
        """Initialize Celery application"""
        self.celery_app = Celery(
            'pdt-choreography',
            broker=self.config.celery_broker_url,
            backend=self.config.celery_result_backend
        )
        
        # Configure Celery
        self.celery_app.conf.update(
            task_serializer='json',
            accept_content=['json'],
            result_serializer='json',
            timezone='UTC',
            enable_utc=True,
            task_routes={
                'pdt.orchestrator.*': {'queue': 'orchestrator'},
                'pdt.processing.*': {'queue': 'processing'},
                'pdt.compensation.*': {'queue': 'compensation'}
            },
            task_annotations={
                '*': {'rate_limit': '10/s'}
            },
            worker_prefetch_multiplier=1,
            task_acks_late=True,
            worker_disable_rate_limits=False
        )
        
        self.logger.info("Celery task orchestrator initialized successfully")
    
    def create_workflow_task(self, workflow_id: str, event: BaseEvent):
        """Create workflow task"""
        @self.celery_app.task(bind=True, max_retries=3)
        def workflow_task(self, event_data):
            try:
                event = BaseEvent.from_json(event_data)
                return self._execute_workflow_step(workflow_id, event)
            except Exception as exc:
                self.retry(countdown=60, exc=exc)
        
        self.active_workflows.add(workflow_id)
        active_workflows_gauge.set(len(self.active_workflows))
        
        return workflow_task.delay(event.to_json())
    
    def _execute_workflow_step(self, workflow_id: str, event: BaseEvent):
        """Execute a workflow step"""
        # Implementation would depend on specific workflow logic
        self.logger.info(f"Executing workflow step for {workflow_id}: {event.metadata.event_type}")
        return {"status": "completed", "workflow_id": workflow_id}
    
    def create_dead_letter_handler(self):
        """Create dead letter queue handler"""
        @self.celery_app.task
        def dead_letter_handler(event_data, error_info):
            try:
                event = BaseEvent.from_json(event_data)
                event.metadata.update_status(EventStatus.DEAD_LETTER)
                
                # Log to dead letter store
                self.logger.error(f"Event {event.metadata.event_id} moved to dead letter queue: {error_info}")
                
                # Could implement notification, cleanup, etc.
                return {"status": "dead_letter", "event_id": event.metadata.event_id}
                
            except Exception as e:
                self.logger.error(f"Failed to handle dead letter: {e}")
                raise
        
        return dead_letter_handler


class OrphanDetector:
    """Orphan event detection and cleanup"""
    
    def __init__(self, config: ChoreographyConfig, redis_manager: RedisStreamManager):
        self.config = config
        self.redis_manager = redis_manager
        self.logger = logging.getLogger(__name__)
    
    async def start_orphan_detection(self):
        """Start periodic orphan detection"""
        while True:
            try:
                await self.detect_and_cleanup_orphans()
                await asyncio.sleep(self.config.orphan_detection_interval)
            except Exception as e:
                self.logger.error(f"Orphan detection failed: {e}")
                await asyncio.sleep(60)  # Wait before retry
    
    async def detect_and_cleanup_orphans(self):
        """Detect and clean up orphaned events"""
        try:
            # Query for events that might be orphaned
            orphaned_events = await self._find_orphaned_events()
            
            for event in orphaned_events:
                await self._handle_orphaned_event(event)
                
        except Exception as e:
            self.logger.error(f"Failed to detect orphans: {e}")
            raise
    
    async def _find_orphaned_events(self) -> List[BaseEvent]:
        """Find events that appear to be orphaned"""
        # Implementation would query Redis streams or database for stale events
        # This is a simplified version
        orphaned_events = []
        
        # Check for events with expired timeouts
        streams = ['ingestion', 'ocr', 'validation', 'packaging']
        for stream in streams:
            messages = await self.redis_manager.read_from_stream(
                stream, 
                'orphan-detector',
                count=100
            )
            
            for stream_name, stream_messages in messages:
                for message_id, fields in stream_messages:
                    try:
                        event_data = json.loads(fields[b'event_data'].decode('utf-8'))
                        event = BaseEvent(**event_data)
                        
                        if event.metadata.timeout_metadata.is_expired():
                            orphaned_events.append(event)
                            
                    except Exception as e:
                        self.logger.warning(f"Failed to parse message {message_id}: {e}")
        
        return orphaned_events
    
    async def _handle_orphaned_event(self, event: BaseEvent):
        """Handle an orphaned event"""
        self.logger.warning(f"Detected orphaned event: {event.metadata.event_id}")
        
        # Mark as failed and trigger compensation if needed
        event.metadata.update_status(EventStatus.FAILED)
        event.metadata.retry_metadata.last_failure_reason = "Event orphaned - timeout exceeded"
        
        # If part of a saga, trigger compensation
        if event.metadata.relationships.saga_id:
            await self._trigger_compensation(event)


class CompensationManager:
    """Manages compensation workflows for failed operations"""
    
    def __init__(self, pulsar_bus: PulsarEventBus, celery_orchestrator: CeleryTaskOrchestrator):
        self.pulsar_bus = pulsar_bus
        self.celery_orchestrator = celery_orchestrator
        self.logger = logging.getLogger(__name__)
        self.compensation_registry: Dict[str, Callable] = {}
    
    def register_compensation_handler(self, operation_type: str, handler: Callable):
        """Register compensation handler for an operation type"""
        self.compensation_registry[operation_type] = handler
        self.logger.info(f"Registered compensation handler for {operation_type}")
    
    async def trigger_compensation(self, failed_event: BaseEvent, reason: str = None):
        """Trigger compensation workflow for failed event"""
        try:
            compensation_event = CompensationEvent(
                metadata=EventMetadata(
                    event_type=EventType.COMPENSATION_REQUESTED,
                    source_service="compensation-manager",
                    relationships=failed_event.metadata.relationships,
                    custom_metadata={
                        'failed_event_id': failed_event.metadata.event_id,
                        'failed_event_type': failed_event.metadata.event_type.value,
                        'failure_reason': reason or 'Operation failed'
                    }
                ),
                payload={
                    'original_event': failed_event.model_dump(),
                    'compensation_steps': await self._determine_compensation_steps(failed_event)
                }
            )
            
            await self.pulsar_bus.publish_event(compensation_event)
            self.logger.info(f"Triggered compensation for failed event {failed_event.metadata.event_id}")
            
        except Exception as e:
            self.logger.error(f"Failed to trigger compensation: {e}")
            raise
    
    async def _determine_compensation_steps(self, failed_event: BaseEvent) -> List[Dict[str, Any]]:
        """Determine what compensation steps are needed"""
        steps = []
        
        # Based on the event type and what was completed, determine rollback steps
        if failed_event.metadata.event_type == EventType.DOCUMENT_INGESTION_FAILED:
            steps.append({
                'action': 'cleanup_temporary_files',
                'params': {'pdt_id': failed_event.payload.get('pdt_id')}
            })
            steps.append({
                'action': 'remove_partial_bigquery_entries',
                'params': {'pdt_id': failed_event.payload.get('pdt_id')}
            })
        
        return steps


class CircuitBreakerManager:
    """Circuit breaker management for downstream services"""
    
    def __init__(self):
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.logger = logging.getLogger(__name__)
    
    def get_circuit_breaker(self, service_name: str, failure_threshold: int = 5, recovery_timeout: int = 60):
        """Get or create circuit breaker for service"""
        if service_name not in self.circuit_breakers:
            self.circuit_breakers[service_name] = CircuitBreaker(
                failure_threshold=failure_threshold,
                recovery_timeout=recovery_timeout,
                expected_exception=Exception
            )
        
        return self.circuit_breakers[service_name]
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type(ConnectionError)
    )
    async def call_service_with_circuit_breaker(
        self, 
        service_name: str, 
        operation: Callable,
        *args,
        **kwargs
    ):
        """Call downstream service with circuit breaker protection"""
        cb = self.get_circuit_breaker(service_name)
        
        try:
            result = cb.call(operation, *args, **kwargs)
            circuit_breaker_state_gauge.labels(service=service_name).set(0)  # Closed
            return result
            
        except Exception as e:
            state = 1 if cb.current_state == 'open' else 2  # Open=1, Half-Open=2
            circuit_breaker_state_gauge.labels(service=service_name).set(state)
            self.logger.error(f"Circuit breaker {service_name} failed: {e}")
            raise


class ChoreographyEngine:
    """Main choreography engine coordinating all components"""
    
    def __init__(self, config: ChoreographyConfig = None):
        self.config = config or ChoreographyConfig()
        self.pulsar_bus = PulsarEventBus(self.config)
        self.redis_manager = RedisStreamManager(self.config)
        self.celery_orchestrator = CeleryTaskOrchestrator(self.config)
        self.orphan_detector = OrphanDetector(self.config, self.redis_manager)
        self.compensation_manager = CompensationManager(self.pulsar_bus, self.celery_orchestrator)
        self.circuit_breaker_manager = CircuitBreakerManager()
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self):
        """Initialize all components"""
        await self.pulsar_bus.initialize()
        await self.redis_manager.initialize()
        self.celery_orchestrator.initialize()
        
        # Start Prometheus metrics server
        start_http_server(8000)
        
        # Start orphan detection
        asyncio.create_task(self.orphan_detector.start_orphan_detection())
        
        # Setup event handlers
        await self._setup_event_handlers()
        
        self.logger.info("Choreography engine initialized successfully")
    
    async def _setup_event_handlers(self):
        """Setup event handlers for different event types"""
        
        # Document ingestion events
        await self.pulsar_bus.subscribe_to_events(
            [EventType.DOCUMENT_INGESTION_REQUESTED],
            self._handle_ingestion_requested,
            "ingestion-handler"
        )
        
        # OCR events
        await self.pulsar_bus.subscribe_to_events(
            [EventType.OCR_REQUESTED],
            self._handle_ocr_requested,
            "ocr-handler"
        )
        
        # Validation events
        await self.pulsar_bus.subscribe_to_events(
            [EventType.VALIDATION_REQUESTED],
            self._handle_validation_requested,
            "validation-handler"
        )
        
        # Packaging events
        await self.pulsar_bus.subscribe_to_events(
            [EventType.PACKAGE_REQUESTED],
            self._handle_packaging_requested,
            "packaging-handler"
        )
        
        # Compensation events
        await self.pulsar_bus.subscribe_to_events(
            [EventType.COMPENSATION_REQUESTED],
            self._handle_compensation_requested,
            "compensation-handler"
        )
    
    async def _handle_ingestion_requested(self, event: BaseEvent):
        """Handle document ingestion request"""
        try:
            # Start ingestion workflow
            started_event = event.create_child_event(
                EventType.DOCUMENT_INGESTION_STARTED,
                "ingestion-service"
            )
            await self.pulsar_bus.publish_event(started_event)
            
            # Create workflow task
            workflow_id = f"ingestion-{event.metadata.correlation_id}"
            self.celery_orchestrator.create_workflow_task(workflow_id, event)
            
        except Exception as e:
            await self._handle_event_failure(event, str(e))
    
    async def _handle_ocr_requested(self, event: BaseEvent):
        """Handle OCR request"""
        try:
            # Process OCR with circuit breaker protection
            await self.circuit_breaker_manager.call_service_with_circuit_breaker(
                "ocr-service",
                self._process_ocr,
                event
            )
            
        except Exception as e:
            await self._handle_event_failure(event, str(e))
    
    async def _handle_validation_requested(self, event: BaseEvent):
        """Handle validation request"""
        try:
            # Process validation
            completed_event = event.create_child_event(
                EventType.VALIDATION_COMPLETED,
                "validation-service"
            )
            await self.pulsar_bus.publish_event(completed_event)
            
        except Exception as e:
            await self._handle_event_failure(event, str(e))
    
    async def _handle_packaging_requested(self, event: BaseEvent):
        """Handle packaging request"""
        try:
            # Process packaging
            completed_event = event.create_child_event(
                EventType.PACKAGE_COMPLETED,
                "packaging-service"
            )
            await self.pulsar_bus.publish_event(completed_event)
            
        except Exception as e:
            await self._handle_event_failure(event, str(e))
    
    async def _handle_compensation_requested(self, event: BaseEvent):
        """Handle compensation request"""
        try:
            compensation_steps = event.payload.get('compensation_steps', [])
            
            for step in compensation_steps:
                await self._execute_compensation_step(step)
            
            completed_event = event.create_child_event(
                EventType.COMPENSATION_COMPLETED,
                "compensation-service"
            )
            await self.pulsar_bus.publish_event(completed_event)
            
        except Exception as e:
            self.logger.error(f"Compensation failed: {e}")
            failed_event = event.create_child_event(
                EventType.COMPENSATION_FAILED,
                "compensation-service"
            )
            await self.pulsar_bus.publish_event(failed_event)
    
    async def _process_ocr(self, event: BaseEvent):
        """Process OCR request (placeholder implementation)"""
        # This would contain actual OCR processing logic
        await asyncio.sleep(0.1)  # Simulate processing
        
        completed_event = event.create_child_event(
            EventType.OCR_COMPLETED,
            "ocr-service"
        )
        await self.pulsar_bus.publish_event(completed_event)
    
    async def _execute_compensation_step(self, step: Dict[str, Any]):
        """Execute a compensation step"""
        action = step.get('action')
        params = step.get('params', {})
        
        self.logger.info(f"Executing compensation step: {action} with params: {params}")
        
        # Implementation would depend on the specific action
        if action == 'cleanup_temporary_files':
            # Clean up temporary files
            pass
        elif action == 'remove_partial_bigquery_entries':
            # Remove partial BigQuery entries
            pass
    
    async def _handle_event_failure(self, event: BaseEvent, error_message: str):
        """Handle event processing failure"""
        event.metadata.retry_metadata.last_failure_reason = error_message
        
        if event.metadata.can_retry():
            # Increment retry and republish
            event.metadata.increment_retry()
            await asyncio.sleep(1)  # Brief delay before retry
            await self.pulsar_bus.publish_event(event)
        else:
            # Max retries exceeded, trigger compensation
            await self.compensation_manager.trigger_compensation(event, error_message)
    
    async def monitor_backpressure(self):
        """Monitor and manage backpressure"""
        while True:
            try:
                for stream in ['ingestion', 'ocr', 'validation', 'packaging']:
                    depth = await self.redis_manager.get_stream_length(stream)
                    utilization = depth / self.config.max_queue_depth
                    
                    if utilization > self.config.scale_up_threshold:
                        await self._scale_up_consumers(stream)
                    elif utilization < self.config.scale_down_threshold:
                        await self._scale_down_consumers(stream)
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Backpressure monitoring failed: {e}")
                await asyncio.sleep(60)
    
    async def _scale_up_consumers(self, stream_name: str):
        """Scale up consumers for a stream"""
        self.logger.info(f"Scaling up consumers for stream: {stream_name}")
        # Implementation would spawn additional consumer processes/tasks
    
    async def _scale_down_consumers(self, stream_name: str):
        """Scale down consumers for a stream"""
        self.logger.info(f"Scaling down consumers for stream: {stream_name}")
        # Implementation would terminate excess consumer processes/tasks
    
    async def publish_event(self, event: BaseEvent) -> str:
        """Public method to publish events"""
        return await self.pulsar_bus.publish_event(event)
    
    async def close(self):
        """Shutdown choreography engine"""
        await self.pulsar_bus.close()
        await self.redis_manager.close()
        self.logger.info("Choreography engine shutdown complete")


# Context manager for choreography engine
@asynccontextmanager
async def choreography_engine(config: ChoreographyConfig = None):
    """Context manager for choreography engine lifecycle"""
    engine = ChoreographyEngine(config)
    try:
        await engine.initialize()
        # Start background tasks
        backpressure_task = asyncio.create_task(engine.monitor_backpressure())
        
        yield engine
        
    finally:
        backpressure_task.cancel()
        await engine.close()