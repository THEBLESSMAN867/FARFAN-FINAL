"""
Performance testing suite for PDT ingestion engine

This package contains comprehensive performance tests for:
- PDF processing pipeline
- API endpoints  
- OCR operations
- Load testing scenarios
- Performance monitoring utilities

Test markers:
- @pytest.mark.performance: Standard performance tests
- @pytest.mark.load: Load testing scenarios  
- @pytest.mark.stress: Stress testing under extreme conditions
- @pytest.mark.endurance: Long-running endurance tests
"""

from .monitoring import PerformanceMonitor, LoadTestRunner, BenchmarkRunner, PerformanceReporter

__all__ = [
    'PerformanceMonitor',
    'LoadTestRunner', 
    'BenchmarkRunner',
    'PerformanceReporter'
]