# Event-Driven Orchestration Engine for PDT Analysis System

## Overview

This orchestration engine provides event-driven workflow management with automatic failure recovery, compensation patterns, and seamless integration with the existing PDT analysis system components including AdaptiveScoringEngine and IntelligentRecommendationEngine.

## Key Features

### 🎯 Event-Driven Architecture
- **Automatic Workflow Triggering**: Workflows automatically trigger based on system events (document uploads, processing completion, etc.)
- **Asynchronous Processing**: Non-blocking event processing with configurable worker pools
- **Event Persistence**: Events are stored and can be replayed for debugging and recovery

### 🛡️ Failure Recovery & Compensation
- **Automatic Failure Detection**: Monitors workflow execution and detects failures automatically
- **Compensation Patterns**: Implements SAGA pattern for distributed transaction rollback
- **Resume Capabilities**: Workflows can be paused and resumed without manual intervention
- **Retry Logic**: Configurable retry attempts with exponential backoff

### 🔗 System Integration
- **AdaptiveScoringEngine Integration**: Seamless integration with predictive scoring system
- **IntelligentRecommendationEngine Integration**: Automatic recommendation generation
- **Ray Compatibility**: Works with existing Ray-based microservices
- **Document Store Integration**: Handles document storage and retrieval

## Architecture Components

```
┌─────────────────────────────────────────────────────────────────┐
│                Event-Driven Orchestrator                       │
├─────────────────────┬───────────────────┬───────────────────────┤
│    Event Bus        │  Workflow Engine  │  Compensation Engine  │
│                     │                   │                       │
│ • Event Publishing  │ • Step Execution  │ • Failure Recovery    │
│ • Handler Registry  │ • Dependency Mgmt │ • Rollback Logic      │
│ • Async Processing  │ • Timeout Handling│ • Compensation Plans  │
└─────────────────────┴───────────────────┴───────────────────────┘
                               │
┌──────────────────────────────┼──────────────────────────────────┐
│           System Integrations                                   │
├──────────────────┬───────────────────┬──────────────────────────┤
│ AdaptiveScoring  │ RecommendationEng │    Ray Microservices     │
│ Engine           │ ine               │                          │
│                  │                   │ • Document Processing    │
│ • Predictive     │ • Smart           │ • Parallel Analysis      │
│   Analysis       │   Recommendations │ • Distributed Computing  │
│ • Model Training │ • Quality Gaps    │                          │
└──────────────────┴───────────────────┴──────────────────────────┘
```

## Workflow Definitions

### 1. Document Upload Workflow
Triggered when a document is uploaded to the system.

**Steps:**
1. Document Validation
2. Content Extraction
3. Initial Scoring
4. Adaptive Scoring (AdaptiveScoringEngine)
5. Generate Recommendations (IntelligentRecommendationEngine)
6. Finalize Processing

### 2. PDT Analysis Workflow
Comprehensive analysis workflow for detailed processing.

**Steps:**
1. Prepare Analysis Context
2. Structural Analysis (parallel)
3. Content Analysis (parallel)
4. Municipal Context Analysis (parallel)
5. Dimension Evaluation
6. Decalogo Evaluation
7. Adaptive Scoring Refinement
8. Intelligent Recommendations
9. Quality Assessment
10. Generate Report

### 3. System Monitoring Workflow
Continuous health monitoring and alerting.

**Steps:**
1. System Health Check
2. Queue Health Check
3. Service Health Check
4. Performance Metrics Collection
5. Alert Generation (if needed)

### 4. Failure Recovery Workflow
Automatic failure detection and recovery.

**Steps:**
1. Analyze Failure
2. Attempt Recovery
3. Verify Recovery
4. Notify Status

## Installation and Setup

### Prerequisites
```bash
# Core dependencies
pip install asyncio pydantic python-dotenv

# System monitoring
pip install psutil

# Optional: Ray for distributed processing
pip install ray[default]
```

### Basic Setup
```python
from orchestration import EventDrivenOrchestrator
from orchestration.models import ProcessingContext

# Initialize orchestrator
config = {
    'event_workers': 10,
    'event_retention_hours': 24,
    'max_concurrent_workflows': 15
}

orchestrator = EventDrivenOrchestrator(config)

# Start the system
await orchestrator.start()
```

## Usage Examples

### Document Processing
```python
# Create processing context
processing_context = ProcessingContext(
    document_id="doc_001",
    document_uri="gs://bucket/document.pdf",
    document_type="pdt",
    municipal_context={
        'municipality_name': 'Medellín',
        'municipality_code': '05001'
    },
    priority='high'
)

# Trigger processing
correlation_id = await orchestrator.process_document(
    "gs://bucket/document.pdf",
    processing_context
)

# Monitor progress
status = orchestrator.get_workflow_status(correlation_id)
```

### Batch Processing
```python
# Process multiple documents
document_contexts = [
    ProcessingContext(document_id=f"doc_{i}", ...)
    for i in range(10)
]

batch_id = await orchestrator.batch_process_documents(document_contexts)
```

### Manual Workflow Triggering
```python
# Trigger specific workflow
execution_id = await orchestrator.trigger_workflow(
    "pdt_analysis",
    {"document_uri": "gs://bucket/analysis.pdf"}
)

# Pause/Resume workflow
await orchestrator.pause_workflow(execution_id)
await orchestrator.resume_workflow(execution_id)
```

## Integration with Existing Systems

### AdaptiveScoringEngine Integration
```python
# The orchestrator automatically calls AdaptiveScoringEngine
# during the adaptive_scoring workflow step

# Custom integration
from orchestration.integration_adapter import PDTSystemIntegrationAdapter

adapter = PDTSystemIntegrationAdapter(orchestrator)
await adapter.initialize_integrations()

# Process with adaptive scoring
result = await adapter.process_document_with_adaptive_scoring(
    document_package, pdt_context
)
```

### Ray Microservices Integration
```python
# Register Ray services
orchestrator.register_ray_integration('scoring_service', ray_actor_handle)

# Call Ray service
result = await orchestrator.call_ray_service(
    'scoring_service', 
    'process_document', 
    document_data
)
```

## Monitoring and Health Checks

### System Health
```python
# Get system health status
health = orchestrator.get_system_health()
print(f"Status: {health['status']}")
print(f"Active Workflows: {health['active_workflows']}")
print(f"Pending Events: {health['pending_events']}")
```

### Workflow Monitoring
```python
# List active workflows
active = orchestrator.list_active_workflows()

# Get detailed workflow status
for workflow in active:
    status = orchestrator.get_workflow_status(workflow['execution_id'])
    print(f"Workflow {workflow['workflow_id']}: {status['status']}")
```

## Compensation and Error Handling

### Automatic Compensation
The system automatically handles failures through compensation patterns:

1. **Detection**: Failed steps are automatically detected
2. **Planning**: Compensation plan created in reverse order (LIFO)
3. **Execution**: Compensation handlers execute cleanup/rollback
4. **Verification**: System verifies compensation success

### Custom Compensation Handlers
```python
async def custom_cleanup_handler(parameters):
    """Custom compensation handler"""
    # Cleanup logic here
    files_to_remove = parameters.get('files_created', [])
    for file_path in files_to_remove:
        os.remove(file_path)

# Register handler
orchestrator.compensation_engine.register_compensation_handler(
    'custom_cleanup', custom_cleanup_handler
)
```

## Configuration Options

```python
config = {
    # Event processing
    'event_workers': 10,                    # Number of event worker threads
    'event_retention_hours': 24,            # How long to keep events
    'max_concurrent_workflows': 15,         # Max parallel workflows
    
    # Timeouts
    'default_step_timeout': 300,            # Default step timeout (seconds)
    'workflow_timeout': 1800,               # Default workflow timeout
    
    # Retry settings
    'default_retry_attempts': 3,            # Default retry attempts
    'retry_delay_seconds': 5,               # Base retry delay
    
    # Health monitoring
    'health_check_interval': 60,            # Health check frequency
    'failure_threshold': 5,                 # Failures before alert
}

orchestrator = EventDrivenOrchestrator(config)
```

## Testing

### Run Basic Tests
```bash
python3 test_orchestration.py
```

### Run Demo
```bash
python3 orchestration_demo.py
```

The demo showcases:
- Automatic workflow triggering
- Failure detection and compensation
- System health monitoring
- Batch processing
- Ray integration

## Performance Considerations

### Scalability
- **Horizontal Scaling**: Event bus supports multiple worker processes
- **Vertical Scaling**: Configurable worker pools and timeouts
- **Resource Management**: Automatic resource cleanup and memory management

### Optimization Tips
1. **Event Workers**: Set based on CPU cores and I/O characteristics
2. **Batch Sizes**: Optimize for memory usage vs processing speed
3. **Timeouts**: Set appropriate timeouts for different operation types
4. **Retention**: Balance debugging needs vs storage costs

## Security Considerations

- **Input Validation**: All workflow inputs are validated
- **Access Control**: Integration points should implement proper authentication
- **Error Handling**: Sensitive information is not logged in error messages
- **Resource Limits**: Built-in protection against resource exhaustion

## Troubleshooting

### Common Issues

1. **Workflows Not Triggering**
   - Check event subscriptions
   - Verify event data format
   - Review handler registration

2. **Compensation Failures**
   - Verify compensation handlers are registered
   - Check handler permissions and access
   - Review compensation parameters

3. **Performance Issues**
   - Monitor event queue depth
   - Adjust worker pool sizes
   - Check for long-running handlers

### Debugging
```python
# Enable debug logging
import logging
logging.getLogger('orchestration').setLevel(logging.DEBUG)

# Check event bus statistics
stats = orchestrator.event_bus.get_stats()
print(f"Failed events: {stats['failed_events']}")

# Review failed events
failed = orchestrator.event_bus.get_failed_events()
```

## API Reference

See individual module documentation:
- `orchestration.core_orchestrator`: Main orchestrator class
- `orchestration.workflow_engine`: Workflow execution engine
- `orchestration.event_bus`: Event processing system
- `orchestration.compensation_engine`: Failure recovery system
- `orchestration.models`: Data models and types

## Contributing

When adding new workflow definitions:
1. Define workflow steps with proper dependencies
2. Implement step handlers with error handling
3. Add compensation handlers for cleanup
4. Test with failure scenarios
5. Update documentation

## 2025-08-19 – Orchestration Documentation Consolidation

- Consolidation completed. See docs_audit_report.md for a full report and paths retained as the canonical sources.
- To re-run the analysis:
  - Dry‑run: `python3 docs_audit.py`
  - Apply: `python3 docs_audit.py --apply`
- Primary orchestration references:
  - README_COMPREHENSIVE_ORCHESTRATOR.md – end-to-end orchestration + choreography blueprint
  - README_CHOREOGRAPHY.md – event choreography contracts and patterns
  - orchestration/INTEGRATION_STRATEGY.md – integration strategy with control-plane, data-plane, and adaptive subsystems

## Orchestration Stack Blueprint (Advanced)

- Control-Plane
  - Policy-driven workflow selection and dynamic DAG generation
  - Global SLO guardrails: p95 latency, concurrency caps, failure budgets
  - Backpressure governance and admission control by priority tiers
- Data-Plane
  - Event bus with durable storage and replay
  - Idempotent handlers, exactly-once semantics via dedup keys and transactional outbox pattern
  - Parallel fan-out with bounded parallelism; merge via barrier synchronization
- Reliability
  - SAGA compensation catalog with typed undo steps and temporal guarantees
  - Exponential backoff with jitter; circuit breakers and bulkheads for isolation
  - Heartbeats and liveness probes for every critical stage; automatic quarantine of unhealthy handlers
- Observability
  - Trace correlation IDs across workflows and microservices
  - Cardinality‑aware metrics: queue depth, handler latency histograms, retry exhaustions, compensation rates
  - Structured logs with causal links between event ids, execution ids, and resource ids

## Operational Playbooks

- Burst Ingestion
  - Raise event_workers temporarily; enforce per-tenant quotas; pre‑warm handler pools
  - Enable streaming compaction of high‑volume events; throttle non‑urgent workflows
- Backpressure & Queue Growth
  - Activate adaptive rate limiting; increase shard count on the bus; reduce batch sizes to keep tail latencies in check
  - Escalate slow handlers to a separate pool; enable snapshotting for long‑running steps
- Hot Path Degradation
  - Switch to reduced feature mode for heavy steps (e.g., skip optional enrichers)
  - Divert to cached results when staleness SLA allows; flip to pre‑computed embeddings
- Failure Storms
  - Trip circuit breakers on failing upstreams; engage coarse‑grained fallbacks
  - Increase retry delays with jitter; prioritize compensation to restore invariants first
- Disaster Recovery
  - Replay from durable event store using correlation windows
  - Rehydrate orchestrator state from checkpoints; verify idempotency markers before resubmission

## Cross‑References

- Comprehensive view: README_COMPREHENSIVE_ORCHESTRATOR.md
- Choreography details: README_CHOREOGRAPHY.md
- Integration strategy: orchestration/INTEGRATION_STRATEGY.md
- System‑wide documentation/index: README.md (Documentation Ecosystem section)

---

## Summary

This event-driven orchestration engine provides:

✅ **Automatic workflow triggering** based on document uploads and system events  
✅ **Failure recovery with compensation patterns** for reliable distributed processing  
✅ **Resumption capabilities** without manual intervention  
✅ **Seamless integration** with AdaptiveScoringEngine and IntelligentRecommendationEngine  
✅ **Ray microservice compatibility** for distributed processing  
✅ **Production-ready monitoring** and health checks  

The system is designed to handle the complex, multi-step PDT analysis pipeline with robust error handling and automatic recovery, ensuring reliable document processing at scale.