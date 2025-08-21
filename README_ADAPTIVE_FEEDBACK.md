# Adaptive Feedback Control System

## Overview

This document describes the **Adaptive Feedback Control System** implemented for the PDT (Planes de Desarrollo Territorial) ingestion engine. This system provides real-time performance monitoring and automatic scaling adjustments to optimize document processing throughput, reduce latency, and maintain system stability under varying workloads.

## Architecture

The adaptive feedback system consists of five main components:

### 1. Metrics Collector (`metrics_collector.py`)
- **Purpose**: Collects real-time system and processing metrics using Prometheus
- **Key Features**:
  - System metrics: CPU, memory, disk usage, network I/O
  - Processing metrics: throughput, latency percentiles, error rates
  - Workload metrics: document complexity, OCR requirements
  - Redis-based persistence with configurable retention
  - Prometheus integration for monitoring dashboards

### 2. Decision Engine (`decision_engine.py`)
- **Purpose**: Analyzes metrics using exponential moving averages and generates scaling decisions
- **Key Features**:
  - Exponential Moving Averages (EMA) for trend detection
  - Threshold-based triggers with configurable bounds
  - Confidence scoring for scaling decisions
  - Pattern recognition for workload drift detection
  - Multiple scaling strategies (scale up/down, emergency scaling)

### 3. Adaptive Controller (`adaptive_controller.py`)
- **Purpose**: Implements scaling decisions by managing Ray worker pools and processing windows
- **Key Features**:
  - Dynamic Ray worker pool management
  - Processing window size adjustment
  - Frequency modulation for processing cadence
  - Configurable scaling bounds and cooldown periods
  - Graceful worker lifecycle management

### 4. Stream Processor (`stream_processor.py`)
- **Purpose**: Provides real-time event streaming and backpressure detection using Kafka
- **Key Features**:
  - Kafka-based event streaming (with in-memory fallback)
  - Real-time backpressure detection and alerting
  - Event-driven architecture for immediate response
  - Configurable topic management and consumer groups

### 5. Feedback Loop (`feedback_loop.py`)
- **Purpose**: Orchestrates all components in a coordinated feedback control loop
- **Key Features**:
  - Configurable feedback intervals and thresholds
  - Safety mechanisms to prevent runaway scaling
  - Integration callbacks for external systems
  - Comprehensive health monitoring and status reporting

## Configuration

The system is configured through the main application settings with the following key parameters:

```python
# Enable/disable the adaptive system
ENABLE_ADAPTIVE_FEEDBACK=true

# Timing configuration
FEEDBACK_INTERVAL=10.0  # seconds
DECISION_COOLDOWN=30.0  # seconds between scaling actions

# Thresholds
CPU_HIGH_THRESHOLD=0.8
MEMORY_HIGH_THRESHOLD=0.85
LATENCY_P95_THRESHOLD=5000  # milliseconds
ERROR_RATE_THRESHOLD=5.0    # percentage

# Safety limits
MAX_SCALING_EVENTS_PER_HOUR=10
ENABLE_EMERGENCY_SCALING=true

# Infrastructure
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
PROMETHEUS_PORT=8000
```

## Key Features

### Real-Time Metrics Monitoring

The system continuously monitors:
- **System Resources**: CPU usage, memory consumption, disk I/O
- **Processing Performance**: Document throughput, latency percentiles, error rates
- **Workload Characteristics**: Document complexity, OCR requirements, language distribution

### Intelligent Decision Making

The decision engine uses sophisticated algorithms to:
- **Exponential Moving Averages**: Smooth out metric noise while maintaining responsiveness
- **Trend Detection**: Identify increasing, decreasing, stable, or volatile patterns
- **Multi-Factor Analysis**: Consider multiple metrics simultaneously for robust decisions
- **Confidence Scoring**: Only act on high-confidence recommendations

### Dynamic Scaling

The system can automatically adjust:
- **Worker Pool Size**: Scale Ray workers up or down based on demand
- **Processing Window Size**: Adjust batch sizes for optimal throughput
- **Processing Frequency**: Modify how often processing cycles occur

### Backpressure Management

Advanced backpressure detection monitors:
- **Queue Depth**: Prevent memory exhaustion from processing backlogs
- **Latency Trends**: Detect performance degradation early
- **Error Rate Spikes**: Identify system stress before failures cascade

### Safety Mechanisms

Multiple safety features prevent system instability:
- **Scaling Rate Limits**: Maximum number of scaling events per hour
- **Configurable Bounds**: Minimum and maximum worker counts
- **Cooldown Periods**: Prevent oscillating behavior
- **Emergency Scaling**: Rapid scale-down for critical resource conditions

## Integration with PDT Engine

The adaptive system integrates seamlessly with the main PDT processing pipeline:

### Processing Event Tracking
```python
# Automatic integration in main.py
await adaptive_feedback.record_document_processing_start(pdt_id, metadata)
await adaptive_feedback.record_document_processing_success(pdt_id, metrics)
await adaptive_feedback.record_document_processing_error(pdt_id, error)
```

### API Endpoints
- `GET /adaptive/status` - Current system status and recommendations
- `GET /adaptive/metrics` - Comprehensive metrics summary
- `POST /adaptive/adjust` - Manual scaling adjustments

### Health Monitoring
- Integrated into `/health` endpoint for monitoring systems
- Detailed component health reporting
- Automatic alerting for critical conditions

## Usage Examples

### Basic Setup
```python
from adaptive_feedback_integration import get_adaptive_feedback

# Initialize the adaptive system
adaptive_feedback = get_adaptive_feedback()
await adaptive_feedback.initialize()
await adaptive_feedback.start()
```

### Processing Integration
```python
# Record document processing events
await adaptive_feedback.record_document_processing_start(
    document_id="pdt_123",
    metadata={"size_mb": 2.5, "pages": 45}
)

# ... perform processing ...

await adaptive_feedback.record_document_processing_success(
    document_id="pdt_123", 
    processing_metrics={"processing_time": 12.5, "tables_found": 3}
)
```

### Getting Recommendations
```python
# Get current system recommendations
recommendations = await adaptive_feedback.get_current_processing_recommendations()

print(f"Current workers: {recommendations['current_workers']}")
print(f"Window size: {recommendations['current_window_size']}")

for rec in recommendations['recommendations']:
    print(f"- {rec['message']}: {rec['suggested_action']}")
```

### Manual Scaling
```python
# Manually adjust system parameters
result = await adaptive_feedback.trigger_manual_adjustment(
    workers=5,
    window_size=20
)
print(f"Scaling {'successful' if result['success'] else 'failed'}")
```

## Monitoring and Observability

### Prometheus Metrics

The system exports comprehensive metrics to Prometheus:

- `system_cpu_usage_percent` - Current CPU utilization
- `system_memory_usage_percent` - Current memory utilization  
- `processing_throughput_docs_per_sec` - Document processing rate
- `processing_latency_seconds` - Processing latency histogram
- `processing_errors_total` - Total processing errors by type
- `processing_active_workers` - Number of active Ray workers
- `processing_queue_depth` - Current processing queue depth

### Dashboard Integration

Recommended Grafana dashboard panels:
1. **Resource Utilization**: CPU, memory, disk usage over time
2. **Processing Performance**: Throughput, latency percentiles, error rates
3. **Scaling Events**: Worker count changes and reasons
4. **Backpressure Status**: Queue depth, backpressure severity
5. **Decision Confidence**: Confidence scores of scaling decisions

### Logging

Structured logging provides detailed insights:
```
2024-01-15T10:30:00 - AdaptiveController - INFO - Scaled up by 2 workers (reason: High CPU usage, High P95 latency)
2024-01-15T10:30:30 - DecisionEngine - INFO - Generated scaling decision: scale_up (workers: 5, confidence: 0.85)
2024-01-15T10:31:00 - BackpressureDetector - WARNING - Backpressure detected (severity: 0.7)
```

## Performance Characteristics

### Overhead
- **Memory**: ~50MB for full system (excluding metrics history)
- **CPU**: <2% additional overhead during normal operations
- **Network**: Minimal (metrics publishing and Kafka if enabled)

### Responsiveness
- **Detection Time**: 5-15 seconds for metric changes
- **Decision Time**: <1 second for scaling decisions
- **Implementation Time**: 10-30 seconds for worker scaling

### Scalability
- **Maximum Workers**: Configurable up to Ray cluster limits
- **Metrics Retention**: Configurable (default: 1000 samples per metric)
- **Event Throughput**: 1000+ events/second with Kafka

## Troubleshooting

### Common Issues

1. **Adaptive System Not Starting**
   - Check `ENABLE_ADAPTIVE_FEEDBACK` configuration
   - Verify Ray cluster connectivity
   - Check Redis/Kafka connectivity (if enabled)

2. **Scaling Not Occurring**
   - Verify decision confidence meets threshold (default: 0.5)
   - Check cooldown period hasn't been exceeded
   - Review scaling rate limits

3. **High Resource Usage**
   - Reduce metrics collection frequency
   - Adjust metrics retention limits
   - Disable Prometheus if not needed

4. **Oscillating Scaling**
   - Increase cooldown period
   - Adjust threshold values
   - Review trend detection parameters

### Debugging

Enable detailed logging:
```python
import logging
logging.getLogger('adaptive_feedback_system').setLevel(logging.DEBUG)
```

Use the health check endpoint:
```bash
curl http://localhost:8080/health | jq .adaptive_feedback
```

Monitor component status:
```bash
curl http://localhost:8080/adaptive/status | jq .
```

## Testing

### Unit Tests
```bash
python -m pytest test_adaptive_feedback_system.py -v
```

### Integration Tests
```bash
python test_adaptive_feedback_integration.py
```

### Demo Mode
```bash
python demo_adaptive_feedback.py
```

## Future Enhancements

### Planned Features
1. **Machine Learning Models**: Predictive scaling based on historical patterns
2. **Multi-Cluster Support**: Scale across multiple Ray clusters
3. **Cost Optimization**: Consider cloud resource costs in scaling decisions
4. **Advanced Scheduling**: Time-based scaling for predictable workloads
5. **Custom Metrics**: Plugin architecture for domain-specific metrics

### Performance Optimizations
1. **Metrics Aggregation**: Pre-computed metric summaries
2. **Decision Caching**: Cache recent decisions to reduce computation
3. **Async Health Checks**: Non-blocking component health monitoring
4. **Batch Processing**: Group scaling operations for efficiency

## Contributing

When contributing to the adaptive feedback system:

1. **Add Tests**: All new features must include comprehensive tests
2. **Update Documentation**: Keep README and docstrings current
3. **Performance Testing**: Benchmark changes for performance impact
4. **Configuration**: Make new features configurable with sensible defaults
5. **Backward Compatibility**: Maintain API compatibility when possible

### Code Style
- Follow existing patterns for async operations
- Use type hints for all public methods
- Include comprehensive error handling
- Add structured logging for important events

## License

This adaptive feedback system is part of the PDT ingestion engine and follows the same licensing terms as the main project.