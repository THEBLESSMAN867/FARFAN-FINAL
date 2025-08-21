# Event-Driven Choreography System

This document describes the event-driven choreography system implemented for the PDT ingestion engine using Apache Pulsar, Redis Streams, Celery, and various resilience patterns.

## Architecture Overview

The choreography system implements a decentralized event-driven architecture where services coordinate through events rather than direct API calls. This provides better scalability, resilience, and loose coupling.

### Core Components

1. **Apache Pulsar** - Primary pub/sub backbone for event messaging
2. **Redis Streams** - Queue depth monitoring and backpressure management  
3. **Celery** - Task orchestration and dead letter queue management
4. **Circuit Breakers** - Protection against downstream service failures
5. **Compensation Workflows** - Saga pattern for handling partial failures

## Event Schema Design

### Event Metadata
All events include comprehensive metadata:

```python
class EventMetadata(BaseModel):
    correlation_id: str          # Unique correlation ID
    event_id: str               # Unique event ID  
    event_type: EventType       # Type of event
    relationships: EventRelationship  # Parent-child tracking
    timeout_metadata: TimeoutMetadata # Orphan detection
    retry_metadata: RetryMetadata     # Backoff and circuit breaker
    status: EventStatus         # Current status
    # ... additional fields
```

### Key Features

- **Correlation IDs** - Track related events across the system
- **Parent-Child Relationships** - Build event dependency trees  
- **Timeout Metadata** - Enable orphan detection and cleanup
- **Retry Logic** - Exponential backoff with circuit breaker integration
- **Saga Support** - Compensation workflow tracking

## Choreography Engine

### PulsarEventBus
Handles event publishing and subscription using Apache Pulsar:

```python
# Publish event
message_id = await pulsar_bus.publish_event(event)

# Subscribe to events
await pulsar_bus.subscribe_to_events(
    [EventType.DOCUMENT_INGESTION_REQUESTED],
    handler_function,
    "consumer-name"
)
```

### RedisStreamManager  
Manages queue depth monitoring and backpressure:

```python
# Monitor queue depth
depth = await redis_manager.get_stream_length("ingestion")
utilization = depth / max_queue_depth

if utilization > scale_up_threshold:
    await scale_up_consumers("ingestion")
```

### CeleryTaskOrchestrator
Orchestrates complex workflows with dead letter queue support:

```python
# Create workflow task
workflow_task = orchestrator.create_workflow_task(workflow_id, event)

# Dead letter handling  
dead_letter_handler = orchestrator.create_dead_letter_handler()
```

## Event Handlers

### PDT Ingestion Handler
Orchestrates the complete document processing pipeline:

1. **Document Download** - Fetch PDF from GCS
2. **OCR Processing** - Extract text (parallel) 
3. **Table Extraction** - Extract tables (parallel)
4. **Structure Parsing** - Detect document sections
5. **Text Normalization** - Clean and normalize text
6. **Validation** - Validate document completeness
7. **Packaging** - Create final document package

### Resilience Patterns

#### Circuit Breaker Protection
```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10)
)
async def call_service_with_circuit_breaker(service_name, operation):
    cb = get_circuit_breaker(service_name)
    return cb.call(operation)
```

#### Compensation Workflows
```python
# Trigger compensation for failed operations
await compensation_manager.trigger_compensation(
    failed_event, 
    "OCR processing failed"
)
```

#### Orphan Detection
```python
# Detect and cleanup orphaned events
async def detect_and_cleanup_orphans():
    orphaned_events = await find_orphaned_events()
    for event in orphaned_events:
        await handle_orphaned_event(event)
```

## Configuration

### ChoreographyConfig
```python
class ChoreographyConfig:
    # Pulsar settings
    pulsar_service_url = "pulsar://localhost:6650"
    pulsar_topic_prefix = "pdt-ingestion"
    
    # Redis settings
    redis_url = "redis://localhost:6379"
    redis_stream_prefix = "pdt-stream"
    
    # Backpressure settings
    max_queue_depth = 10000
    scale_up_threshold = 0.8
    scale_down_threshold = 0.2
    
    # Circuit breaker settings
    circuit_breaker_failure_threshold = 5
    circuit_breaker_recovery_timeout = 60
```

## Deployment

### Docker Compose
The system includes a complete Docker Compose setup:

```bash
# Start the choreography system
docker-compose -f docker-compose-choreography.yml up -d

# Services included:
# - Apache Pulsar (port 6650, 8080)
# - Redis (port 6379) 
# - Celery Workers
# - Choreography Service (port 8000)
# - Web API Service (port 8080)
# - Prometheus (port 9090)
# - Grafana (port 3000)
```

### Service Health Checks
All services include health checks and proper startup ordering.

## Monitoring & Observability

### Prometheus Metrics
- `choreography_events_published_total` - Total events published
- `choreography_events_processed_total` - Total events processed  
- `choreography_event_processing_seconds` - Event processing latency
- `choreography_active_workflows` - Number of active workflows
- `choreography_queue_depth` - Queue depth by queue name
- `choreography_circuit_breaker_state` - Circuit breaker states

### Grafana Dashboards
Pre-configured dashboards for:
- Event processing rates and latencies
- Queue depth and backpressure monitoring
- Circuit breaker status
- Error rates and retry patterns
- Active workflow tracking

### Alerting Rules
Configured alerts for:
- High queue depth (warning at 80%, critical at 95%)
- Circuit breaker failures
- High event processing latency
- Elevated error rates
- Orphaned workflows

## Usage Examples

### Starting Document Ingestion
```python
from ingestion_engine.choreography_main import ChoreographyService

async with choreography_service() as service:
    correlation_id = await service.start_document_ingestion(
        gcs_uri="gs://bucket/document.pdf",
        pdt_id="pdt-001", 
        force_ocr=False,
        force_tables=True,
        user_id="user-123"
    )
```

### FastAPI Integration
```python
from ingestion_engine.choreography_main import create_choreography_app

app = create_choreography_app()

# POST /ingest - Start document ingestion
# GET /health - Health check
```

### Custom Event Handler
```python
async def custom_event_handler(event: BaseEvent):
    """Handle custom events"""
    if event.metadata.event_type == EventType.DOCUMENT_INGESTION_COMPLETED:
        # Process completion
        package_uri = event.payload['package_uri']
        await notify_completion(package_uri)

# Subscribe to events
await choreography_engine.pulsar_bus.subscribe_to_events(
    [EventType.DOCUMENT_INGESTION_COMPLETED],
    custom_event_handler,
    "custom-handler"
)
```

## Testing

### Unit Tests
```bash
# Run choreography system tests
pytest tests/test_choreography_system.py -v

# Run with coverage
pytest tests/test_choreography_system.py --cov=ingestion_engine.choreography_engine
```

### Integration Tests
```bash
# Run integration tests (requires Docker services)
pytest tests/test_choreography_system.py::TestChoreographyIntegration -m integration

# Run slow tests
pytest tests/test_choreography_system.py -m slow
```

### Performance Testing
```bash
# Load test the choreography system
python -m ingestion_engine.choreography_main test
```

## Error Handling

The system implements comprehensive error handling:

1. **Retry Logic** - Exponential backoff with jitter
2. **Circuit Breakers** - Fast failure for downstream services
3. **Dead Letter Queues** - Failed events for manual inspection
4. **Compensation** - Saga pattern for partial failure recovery
5. **Orphan Detection** - Cleanup of stuck/abandoned events

## Security Considerations

- Events can include user/tenant context for multi-tenancy
- All service-to-service communication should be encrypted
- Event payloads should not contain sensitive data directly
- Use correlation IDs for audit trails

## Performance Tuning

### Pulsar Configuration
- Use batching for high-throughput scenarios
- Configure appropriate retention policies
- Tune consumer acknowledgment settings

### Redis Configuration  
- Configure appropriate memory limits
- Use Redis Cluster for high availability
- Monitor memory usage and eviction policies

### Celery Configuration
- Tune worker concurrency based on workload
- Use appropriate task routing and queues
- Configure result backend retention

## Troubleshooting

### Common Issues

1. **High Queue Depth**
   - Check consumer health and processing capacity
   - Verify no stuck messages in streams
   - Scale up consumer groups if needed

2. **Circuit Breaker Failures**
   - Check downstream service health
   - Review failure thresholds and timeouts
   - Monitor error rates and patterns

3. **Orphaned Events**
   - Review timeout configurations
   - Check for stuck workflows
   - Verify heartbeat mechanisms

4. **Processing Delays**  
   - Monitor event processing latencies
   - Check for resource constraints
   - Review parallelization settings

### Debug Commands

```bash
# Check Pulsar topic status
docker exec pdt-pulsar bin/pulsar-admin topics stats pdt-ingestion-events

# Monitor Redis streams
docker exec pdt-redis redis-cli XINFO STREAM pdt-stream-ingestion

# Check Celery worker status  
docker exec pdt-celery-worker celery -A ingestion_engine.choreography_engine.celery_app inspect active

# View metrics
curl http://localhost:8000/metrics
```