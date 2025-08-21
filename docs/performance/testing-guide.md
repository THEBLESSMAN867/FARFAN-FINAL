# Performance Testing Guide

This guide covers the comprehensive performance testing suite for the PDT ingestion engine, including test execution, interpretation of results, and optimization recommendations.

## Overview

The performance testing suite validates system behavior under various load conditions and identifies performance bottlenecks. It includes:

- **PDF Processing Pipeline Tests**: Validate document processing performance
- **API Endpoint Tests**: Measure API response times and throughput
- **OCR Operation Tests**: Test OCR performance and resource utilization
- **Load Tests**: Simulate realistic user loads
- **Stress Tests**: Test system limits and failure modes

## Test Categories

### 1. Performance Tests (`@pytest.mark.performance`)
Standard performance tests that validate core functionality meets SLOs under normal conditions.

**Key Areas:**
- PDF reading and parsing performance
- OCR processing speed and accuracy
- Table extraction efficiency
- API response times
- Memory and CPU utilization

### 2. Load Tests (`@pytest.mark.load`) 
Tests that simulate realistic concurrent user loads to measure system throughput and identify scaling limits.

**Load Scenarios:**
- Light load: 10 concurrent users
- Moderate load: 50 concurrent users  
- Heavy load: 100+ concurrent users
- Mixed workload simulation

### 3. Stress Tests (`@pytest.mark.stress`)
Tests that push the system to its limits to identify failure modes and resource constraints.

**Stress Conditions:**
- Memory pressure scenarios
- Maximum concurrent operations
- Rapid successive requests
- Large payload processing

### 4. Endurance Tests (`@pytest.mark.endurance`)
Long-running tests that validate system stability over extended periods.

**Endurance Scenarios:**
- Sustained load for 5+ minutes
- Memory leak detection
- Gradual load increases
- System resource monitoring

## Running Performance Tests

### Basic Execution

```bash
# Run all performance tests
pytest tests/performance/ -m performance

# Run specific test categories
pytest tests/performance/ -m load
pytest tests/performance/ -m stress

# Run with detailed output
pytest tests/performance/ -v --tb=short

# Include slow tests
pytest tests/performance/ --runslow
```

### Generate Performance Reports

```bash
# Generate performance report after tests
pytest tests/performance/ --performance-report

# Customize load test duration
pytest tests/performance/ --load-test-duration 60
```

### Parallel Test Execution

```bash
# Run tests in parallel (be careful with resource tests)
pytest tests/performance/test_pdf_pipeline.py -n 4

# Run load tests sequentially to avoid resource conflicts
pytest tests/performance/test_load_tests.py -n 1
```

## Test Structure

### PDF Pipeline Performance Tests

Located in `tests/performance/test_pdf_pipeline.py`:

- `test_pdf_reading_performance()`: PDF parsing speed across file sizes
- `test_ocr_performance()`: OCR processing speed and parallelization
- `test_table_extraction_performance()`: Table extraction efficiency
- `test_structure_parsing_performance()`: Document structure analysis speed
- `test_end_to_end_pipeline_performance()`: Complete pipeline throughput

### API Endpoint Performance Tests

Located in `tests/performance/test_api_endpoints.py`:

- `test_ingest_endpoint_performance()`: API response times
- `test_concurrent_api_requests()`: Concurrent load handling
- `test_health_endpoint_performance()`: Health check responsiveness
- `test_api_throughput()`: Sustained throughput measurement

### OCR Operation Tests

Located in `tests/performance/test_ocr_operations.py`:

- `test_single_ocr_performance()`: Individual OCR operation speed
- `test_batch_ocr_performance()`: Batch processing efficiency
- `test_ocr_quality_vs_performance()`: Quality/speed trade-offs
- `test_ocr_memory_management()`: Memory usage and cleanup

### Load Tests

Located in `tests/performance/load_tests.py`:

- `test_api_under_light_load()`: 10 concurrent users
- `test_api_under_moderate_load()`: 50 concurrent users
- `test_api_under_heavy_load()`: 100 concurrent users
- `test_mixed_workload_simulation()`: Realistic mixed operations

## Performance Monitoring

The suite uses the `PerformanceMonitor` class to collect detailed metrics:

```python
from tests.performance.monitoring import PerformanceMonitor

with PerformanceMonitor().measure() as metrics:
    # Run test code
    pass

# Access metrics
print(f"Peak memory: {metrics.memory_peak / 1024 / 1024:.1f}MB")
print(f"Avg CPU: {metrics.cpu_usage_avg:.1f}%")
print(f"Execution time: {metrics.elapsed_time:.3f}s")
```

### Available Metrics

- **Memory Usage**: Peak, initial, final, and growth
- **CPU Utilization**: Average and peak usage
- **Execution Time**: Total elapsed time
- **Disk I/O**: Read/write operations
- **Network I/O**: Bytes sent/received
- **Garbage Collection**: GC events during execution

## Service Level Objectives (SLOs)

### API Performance SLOs

| Metric | Light Load | Moderate Load | Heavy Load |
|--------|------------|---------------|------------|
| Response Time | < 2s | < 3s | < 5s |
| Success Rate | ≥ 99% | ≥ 95% | ≥ 90% |
| Throughput | ≥ 50 ops/s | ≥ 100 ops/s | ≥ 50 ops/s |

### PDF Processing SLOs

| Operation | SLO | Measurement |
|-----------|-----|-------------|
| PDF Reading | < 100ms/page | Average processing time |
| OCR Processing | < 2s/image | Single operation time |
| Table Extraction | < 30s/document | Complete extraction |
| Structure Parsing | < 50ms/page | Text analysis time |

### Resource Utilization SLOs

| Resource | Limit | Context |
|----------|-------|---------|
| Memory | < 500MB | Single document processing |
| Memory | < 1GB | Concurrent processing |
| CPU | < 80% | Normal operations |
| CPU | < 95% | Peak load |

## Interpreting Results

### Performance Test Results

```json
{
  "test_pdf_reading_performance": {
    "execution_time": 2.45,
    "memory_peak_mb": 145.2,
    "cpu_usage_avg": 65.4,
    "memory_growth_mb": 12.1
  }
}
```

**Key Indicators:**
- **Execution Time**: Should meet SLO targets
- **Memory Peak**: Check against resource limits  
- **CPU Average**: Should remain under 80% for sustainability
- **Memory Growth**: Should be minimal (< 20MB) to avoid leaks

### Load Test Results

```json
{
  "success_rate": 0.98,
  "throughput": 85.3,
  "total_operations": 1250,
  "failed_operations": 25,
  "performance_metrics": {
    "memory_peak": 524288000,
    "cpu_usage_avg": 72.4
  }
}
```

**Analysis Points:**
- **Success Rate**: Must exceed SLO thresholds
- **Throughput**: Compare against capacity planning targets
- **Failed Operations**: Investigate failure patterns
- **Resource Usage**: Identify scaling constraints

## Troubleshooting Performance Issues

### Common Performance Problems

1. **High Memory Usage**
   - Check for memory leaks in long-running tests
   - Verify garbage collection is working properly
   - Look for large object accumulation

2. **Poor OCR Performance**
   - Verify OCR service is properly configured
   - Check for excessive concurrent OCR operations
   - Monitor image preprocessing overhead

3. **API Timeout Issues**
   - Increase timeout thresholds for load tests
   - Check database connection pooling
   - Verify async operation handling

4. **Inconsistent Test Results**
   - Run tests multiple times to identify flaky tests
   - Check for system resource contention
   - Verify test isolation and cleanup

### Performance Debugging

```bash
# Run with detailed profiling
pytest tests/performance/test_pdf_pipeline.py::test_pdf_reading_performance -v -s --tb=long

# Monitor system resources during tests
htop  # Monitor CPU and memory
iotop # Monitor disk I/O

# Generate detailed performance report
pytest tests/performance/ --performance-report -v
```

## Continuous Performance Monitoring

### Integration with CI/CD

```yaml
# .github/workflows/performance.yml
- name: Run Performance Tests
  run: |
    pytest tests/performance/ -m "performance and not slow" \
      --performance-report \
      --junit-xml=performance-results.xml

- name: Archive Performance Results
  uses: actions/upload-artifact@v3
  with:
    name: performance-results
    path: performance_test_results/
```

### Performance Regression Detection

Set up automated performance regression detection:

1. **Baseline Establishment**: Run tests on stable releases
2. **Threshold Monitoring**: Alert on SLO violations
3. **Trend Analysis**: Track performance metrics over time
4. **Automated Rollback**: Trigger on significant regressions

## Best Practices

### Writing Performance Tests

1. **Isolate Tests**: Each test should be independent
2. **Use Realistic Data**: Test with representative document sizes
3. **Mock External Services**: Avoid network dependencies
4. **Clean Up Resources**: Prevent resource leaks between tests
5. **Set Clear SLOs**: Define measurable performance targets

### Running Tests Effectively

1. **Dedicated Environment**: Use isolated test environment
2. **Consistent Hardware**: Run on similar hardware configurations
3. **Resource Monitoring**: Monitor system resources during tests
4. **Multiple Runs**: Average results across multiple runs
5. **Environment Variables**: Use consistent test configuration

### Performance Optimization Workflow

1. **Identify Bottlenecks**: Use profiling to find slow operations
2. **Set Baselines**: Establish current performance metrics
3. **Implement Improvements**: Make targeted optimizations
4. **Measure Impact**: Verify improvements with tests
5. **Repeat**: Continue iterative optimization

## Advanced Configuration

### Custom SLOs

```python
# tests/performance/conftest.py
@pytest.fixture(scope="session")
def performance_config():
    return {
        'max_response_time': 3.0,  # Custom API response time
        'max_memory_mb': 750,      # Custom memory limit
        'min_success_rate': 0.97,  # Custom success rate
        'load_test_duration': 90   # Custom load test duration
    }
```

### Environment-Specific Settings

```bash
# Development environment
export PERF_TEST_MODE=dev
export PERF_TEST_DURATION=30

# Production-like environment
export PERF_TEST_MODE=prod
export PERF_TEST_DURATION=300
export PERF_STRICT_SLOS=true
```

This comprehensive testing guide ensures thorough performance validation and provides clear guidance for maintaining system performance standards.