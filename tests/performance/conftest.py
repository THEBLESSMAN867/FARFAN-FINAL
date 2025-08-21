"""
Pytest configuration and fixtures for performance tests
"""
import pytest
import asyncio
import psutil
import time
from typing import Dict, Any
from pathlib import Path

from tests.performance.monitoring import PerformanceMonitor, PerformanceReporter


def pytest_configure(config):
    """Configure pytest for performance testing"""
    # Register custom markers
    config.addinivalue_line("markers", "performance: standard performance tests")
    config.addinivalue_line("markers", "load: load testing scenarios")  
    config.addinivalue_line("markers", "stress: stress testing under extreme conditions")
    config.addinivalue_line("markers", "endurance: long-running endurance tests")
    config.addinivalue_line("markers", "slow: tests that take a long time to run")


def pytest_collection_modifyitems(config, items):
    """Modify test collection for performance tests"""
    # Skip slow tests by default unless specifically requested
    if not config.getoption("--runslow"):
        skip_slow = pytest.mark.skip(reason="need --runslow option to run")
        for item in items:
            if "slow" in item.keywords:
                item.add_marker(skip_slow)


def pytest_addoption(parser):
    """Add command line options for performance tests"""
    parser.addoption(
        "--runslow", 
        action="store_true", 
        default=False, 
        help="run slow tests"
    )
    parser.addoption(
        "--performance-report",
        action="store_true",
        default=False,
        help="generate performance report after tests"
    )
    parser.addoption(
        "--load-test-duration",
        action="store",
        default=30,
        type=int,
        help="duration for load tests in seconds"
    )


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def performance_config():
    """Configuration for performance tests"""
    return {
        'max_response_time': 5.0,
        'max_memory_mb': 500,
        'max_cpu_percent': 80.0,
        'min_success_rate': 0.95,
        'load_test_users': 25,
        'load_test_duration': 60
    }


@pytest.fixture
def system_baseline():
    """Capture system baseline before tests"""
    baseline = {
        'cpu_count': psutil.cpu_count(),
        'memory_total': psutil.virtual_memory().total,
        'memory_available': psutil.virtual_memory().available,
        'disk_usage': psutil.disk_usage('/').percent,
        'timestamp': time.time()
    }
    return baseline


@pytest.fixture
def temp_performance_dir(tmp_path):
    """Create temporary directory for performance test artifacts"""
    perf_dir = tmp_path / "performance"
    perf_dir.mkdir()
    return perf_dir


@pytest.fixture(scope="session")
def performance_results():
    """Collect performance results across tests"""
    results = {}
    yield results
    return results


@pytest.fixture(autouse=True)
def collect_performance_metrics(request, performance_results):
    """Auto-collect performance metrics for each test"""
    test_name = request.node.name
    
    # Skip collection for non-performance tests
    if not any(mark.name in ['performance', 'load', 'stress', 'endurance'] 
               for mark in request.node.iter_markers()):
        yield
        return
    
    monitor = PerformanceMonitor()
    
    with monitor.measure() as metrics:
        start_time = time.time()
        yield
        end_time = time.time()
    
    # Store results
    performance_results[test_name] = {
        'execution_time': end_time - start_time,
        'memory_peak_mb': metrics.memory_peak / 1024 / 1024,
        'cpu_usage_avg': metrics.cpu_usage_avg,
        'memory_growth_mb': (metrics.memory_final - metrics.memory_initial) / 1024 / 1024
    }


@pytest.fixture(scope="session", autouse=True)
def generate_performance_report(request, performance_results):
    """Generate performance report after all tests complete"""
    yield
    
    if request.config.getoption("--performance-report"):
        report_path = Path("performance_test_results")
        report_path.mkdir(exist_ok=True)
        
        # Generate JSON report
        PerformanceReporter.generate_json_report(
            performance_results, 
            str(report_path / "performance_results.json")
        )
        
        # Generate Markdown report  
        PerformanceReporter.generate_markdown_report(
            performance_results,
            str(report_path / "performance_results.md")
        )
        
        print(f"\nPerformance reports generated in {report_path}/")


@pytest.fixture
def mock_pdf_samples():
    """Mock PDF samples for testing"""
    return {
        'small_pdf': {
            'path': 'test_small.pdf',
            'pages': 5,
            'size_mb': 1.2,
            'has_images': False,
            'has_tables': True
        },
        'medium_pdf': {
            'path': 'test_medium.pdf', 
            'pages': 25,
            'size_mb': 8.5,
            'has_images': True,
            'has_tables': True
        },
        'large_pdf': {
            'path': 'test_large.pdf',
            'pages': 100,
            'size_mb': 45.0,
            'has_images': True,
            'has_tables': True
        }
    }


@pytest.fixture
def api_test_requests():
    """Standard API test requests"""
    return {
        'minimal': {
            "gcs_uri": "gs://test-bucket/minimal.pdf",
            "ocr_config": {"force_ocr": False},
            "table_config": {"force_tables": False}
        },
        'full': {
            "gcs_uri": "gs://test-bucket/full.pdf",
            "ocr_config": {"force_ocr": True, "language": "spa"},
            "table_config": {"force_tables": True, "extraction_method": "camelot"},
            "municipal_context": {
                "municipality": "Test City",
                "population": 100000,
                "region": "Test Region"
            },
            "evaluation_questions": [
                {
                    "question": "What is the total budget?",
                    "category": "budget",
                    "importance": "high"
                }
            ]
        }
    }