# Performance Documentation

This directory contains comprehensive performance documentation for the PDT ingestion engine, including testing methodologies, service level objectives, and optimization guidelines.

## Documentation Structure

### 📊 [Testing Guide](testing-guide.md)
Comprehensive guide for running performance tests, including:
- Test categories (performance, load, stress, endurance)
- Execution instructions and configuration
- Results interpretation and analysis
- Troubleshooting performance issues
- Continuous performance monitoring

### 🎯 [SLO Definitions](slo-definitions.md) 
Formal Service Level Objectives defining performance targets:
- API response time SLOs
- System throughput requirements
- Resource utilization limits
- Data quality metrics
- Availability targets
- Error budgets and alerting thresholds

### ⚡ [Tuning Recommendations](tuning-recommendations.md)
Detailed optimization guidance covering:
- System architecture optimization
- Component-specific tuning
- Infrastructure configuration
- Performance monitoring setup
- Environment-specific settings

## Quick Start

### Running Performance Tests

```bash
# Install dependencies
pip install -r requirements.txt
pip install pytest-benchmark psutil

# Run basic performance tests
pytest tests/performance/ -m performance

# Run load tests with reporting
pytest tests/performance/ -m load --performance-report

# Run comprehensive test suite
pytest tests/performance/ --runslow --performance-report
```

### Key Performance Metrics

| Component | SLO Target | Current Performance |
|-----------|------------|-------------------|
| API Response Time | < 2s (95th percentile) | ~1.2s average |
| Document Processing | 20+ docs/hour | ~35 docs/hour |
| OCR Processing | 2+ images/second | ~3.1 images/second |
| Memory Usage | < 500MB single doc | ~280MB average |
| Success Rate | > 95% | ~97.8% |

### Performance Test Categories

- **Performance Tests** (`@pytest.mark.performance`): Standard performance validation
- **Load Tests** (`@pytest.mark.load`): Concurrent user simulation  
- **Stress Tests** (`@pytest.mark.stress`): System limit identification
- **Endurance Tests** (`@pytest.mark.endurance`): Long-running stability validation

## Performance Testing Architecture

```
tests/performance/
├── __init__.py                 # Package initialization
├── conftest.py                 # Pytest configuration and fixtures
├── monitoring.py               # Performance monitoring utilities
├── test_pdf_pipeline.py        # PDF processing performance tests
├── test_api_endpoints.py       # API endpoint performance tests
├── test_ocr_operations.py      # OCR performance and stress tests
└── load_tests.py               # Load testing scenarios
```

### Key Components

1. **PerformanceMonitor**: Real-time metrics collection during tests
2. **LoadTestRunner**: Concurrent load simulation framework  
3. **BenchmarkRunner**: Comparative performance testing
4. **PerformanceReporter**: JSON and Markdown report generation

## Service Level Objectives Summary

### API Performance SLOs

| Load Level | Response Time (95th) | Success Rate | Throughput |
|------------|---------------------|--------------|------------|
| Light (≤10) | ≤ 2.0s | ≥ 99% | ≥ 50 ops/s |
| Moderate (≤50) | ≤ 3.0s | ≥ 95% | ≥ 100 ops/s |
| Heavy (≤100) | ≤ 5.0s | ≥ 90% | ≥ 50 ops/s |

### Resource Utilization SLOs

| Resource | Normal Operation | Peak Load | Emergency Limit |
|----------|------------------|-----------|-----------------|
| Memory | ≤ 500MB | ≤ 2GB | ≤ 4GB |
| CPU | ≤ 60% | ≤ 80% | ≤ 95% |
| Disk I/O | ≤ 100 IOPS | ≤ 500 IOPS | ≤ 1000 IOPS |

## Optimization Quick Wins

### 1. Concurrent Processing
```python
# Optimize parallel processing based on system resources
max_workers = min(multiprocessing.cpu_count() * 2, 16)
```

### 2. Memory Management  
```python
# Force garbage collection after heavy operations
import gc
gc.collect()
```

### 3. OCR Optimization
```python
# Batch OCR operations for better throughput
batch_size = max(1, len(images) // max_workers)
```

### 4. Caching Strategy
```python
# Cache frequently accessed data
@lru_cache(maxsize=128)
def expensive_operation(input_data):
    return process_data(input_data)
```

## Monitoring and Alerting

### Key Metrics Dashboard

Monitor these critical performance indicators:

- **API Response Time**: Real-time response time percentiles
- **Throughput**: Requests/documents processed per unit time
- **Error Rate**: Failed operations as percentage of total
- **Resource Usage**: CPU, memory, disk, and network utilization
- **Queue Depths**: Backlog of pending operations

### Alert Thresholds

| Priority | Condition | Action |
|----------|-----------|---------|
| P1 (Critical) | Response time > 10s | Immediate escalation |
| P1 (Critical) | Success rate < 90% | Immediate escalation |
| P2 (Warning) | Response time > SLO | Investigation required |
| P3 (Info) | Resource usage > 75% | Capacity planning |

## Performance Testing Best Practices

### Test Design Principles

1. **Realistic Load Patterns**: Use production-like data and request patterns
2. **Environment Consistency**: Test in production-equivalent environments
3. **Baseline Establishment**: Maintain performance baselines for comparison
4. **Automated Validation**: Include performance tests in CI/CD pipeline
5. **Comprehensive Coverage**: Test all critical paths and edge cases

### Test Data Management

```bash
# Create test data sets
tests/data/
├── small_documents/     # 1-10 pages, minimal complexity
├── medium_documents/    # 10-50 pages, mixed content
├── large_documents/     # 50+ pages, complex layouts
└── edge_cases/         # Unusual formats, corrupted files
```

### Continuous Performance Testing

```yaml
# .github/workflows/performance.yml
name: Performance Testing
on:
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM
  pull_request:
    paths: ['ingestion_engine/**']

jobs:
  performance:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run Performance Tests
        run: |
          pytest tests/performance/ -m "performance and not slow"
          pytest tests/performance/ -m "load" --load-test-duration 60
      - name: Upload Results
        uses: actions/upload-artifact@v3
        with:
          name: performance-results
          path: performance_test_results/
```

## Capacity Planning

### Resource Scaling Guidelines

| Load Multiplier | CPU Scaling | Memory Scaling | Instance Count |
|-----------------|-------------|----------------|----------------|
| 2x | +50% | +100% | 2 instances |
| 5x | +100% | +200% | 3-4 instances |
| 10x | +150% | +300% | 5-8 instances |

### Performance Forecasting

Based on current performance data:
- **Linear scaling**: Up to 50 concurrent users
- **Sublinear scaling**: 50-100 concurrent users  
- **Resource constraints**: Beyond 100 concurrent users

## Getting Help

### Performance Issues

1. **Check SLO Dashboard**: Review current performance metrics
2. **Run Diagnostic Tests**: Execute relevant performance test suite
3. **Analyze System Resources**: Monitor CPU, memory, disk usage
4. **Review Recent Changes**: Identify potential performance regressions
5. **Consult Tuning Guide**: Apply relevant optimization recommendations

### Support Escalation

| Issue Severity | Response Time | Escalation Path |
|----------------|---------------|-----------------|
| P1 (Critical) | 15 minutes | On-call engineer |
| P2 (High) | 2 hours | Engineering team |
| P3 (Medium) | 24 hours | Product team |
| P4 (Low) | Best effort | Documentation update |

---

For detailed information on any performance topic, refer to the specific documentation files in this directory. All performance standards and testing procedures are designed to ensure reliable, scalable operation of the PDT ingestion engine.