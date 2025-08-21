"""
Performance tests for API endpoints
"""
import asyncio
import time
import statistics
import json
from typing import Dict, List, Any
import pytest
import httpx
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

from fastapi.testclient import TestClient
from main import app
from tests.performance.monitoring import PerformanceMonitor


@pytest.fixture
def client():
    """Test client for API endpoints"""
    return TestClient(app)


@pytest.fixture
def performance_monitor():
    """Fixture for performance monitoring"""
    return PerformanceMonitor()


@pytest.fixture
def sample_requests():
    """Sample API requests for testing"""
    return {
        'small': {
            "gcs_uri": "gs://test-bucket/small.pdf",
            "ocr_config": {"force_ocr": False},
            "table_config": {"force_tables": False},
            "municipal_context": {"municipality": "Test City"},
            "evaluation_questions": [
                {"question": "What is the budget?", "category": "budget"}
            ]
        },
        'large': {
            "gcs_uri": "gs://test-bucket/large.pdf",
            "ocr_config": {"force_ocr": True},
            "table_config": {"force_tables": True},
            "municipal_context": {"municipality": "Large City", "population": 1000000},
            "evaluation_questions": [
                {"question": f"Question {i}", "category": "category"} for i in range(50)
            ]
        }
    }


class APIEndpointPerformanceTest:
    """Performance test suite for API endpoints"""
    
    @pytest.mark.performance
    async def test_ingest_endpoint_performance(self, client, performance_monitor, sample_requests):
        """Test /ingest endpoint performance"""
        results = {}
        
        for size, request_data in sample_requests.items():
            with performance_monitor.measure() as metrics:
                # Mock the PDT processor to avoid actual processing
                with patch('main.processor.process_pdt') as mock_process:
                    mock_response = {
                        "pdt_id": f"pdt_123_{size}",
                        "package_uri": f"gs://test/{size}/package.jsonl",
                        "metadata_row_id": f"pdt_123_{size}",
                        "processing_timestamp": datetime.now().isoformat(),
                        "quality_metrics": {
                            "completeness_index": 0.95,
                            "coherence_score": 0.90,
                            "readability_score": 0.85,
                            "structure_quality": 0.92,
                            "tables_found": 3,
                            "figures_found": 2,
                            "ocr_pages_ratio": 0.1,
                            "section_coverage_ratio": 0.95
                        },
                        "processing_metrics": {
                            "processing_time_seconds": 2.5,
                            "pages_processed": 25
                        },
                        "output_artifacts": {
                            "package": f"gs://test/{size}/package.jsonl"
                        }
                    }
                    mock_process.return_value = Mock(**mock_response)
                    
                    start_time = time.time()
                    response = client.post("/ingest", json=request_data)
                    response_time = time.time() - start_time
            
            results[size] = {
                'response_time': response_time,
                'status_code': response.status_code,
                'memory_peak': metrics.memory_peak,
                'cpu_usage': metrics.cpu_usage_avg
            }
        
        # Assert API performance SLOs
        for size, result in results.items():
            # SLO: API response should be under 5 seconds for any request
            assert result['response_time'] < 5.0, f"API too slow for {size}: {result['response_time']:.3f}s"
            
            # SLO: API should return 200 for valid requests
            assert result['status_code'] == 200, f"API returned {result['status_code']} for {size}"
            
            # SLO: Memory usage should not exceed 100MB per request
            memory_mb = result['memory_peak'] / 1024 / 1024
            assert memory_mb < 100, f"API memory usage too high for {size}: {memory_mb:.1f}MB"
    
    @pytest.mark.performance
    async def test_concurrent_api_requests(self, performance_monitor, sample_requests):
        """Test API performance under concurrent load"""
        concurrent_requests = 20
        
        async def make_request(session: httpx.AsyncClient, request_data: Dict):
            """Make a single API request"""
            try:
                response = await session.post("/ingest", json=request_data)
                return {
                    'status_code': response.status_code,
                    'response_time': response.elapsed.total_seconds(),
                    'success': response.status_code == 200
                }
            except Exception as e:
                return {'status_code': 500, 'response_time': 0, 'success': False, 'error': str(e)}
        
        with performance_monitor.measure() as metrics:
            # Mock the processor for all concurrent requests
            with patch('main.processor.process_pdt') as mock_process:
                mock_process.return_value = Mock(
                    pdt_id="test_pdt",
                    package_uri="gs://test/package.jsonl",
                    metadata_row_id="test_pdt",
                    processing_timestamp=datetime.now(),
                    quality_metrics=Mock(),
                    processing_metrics=Mock(),
                    output_artifacts={}
                )
                
                start_time = time.time()
                
                async with httpx.AsyncClient(app=app, base_url="http://test") as client:
                    tasks = [
                        make_request(client, sample_requests['small']) 
                        for _ in range(concurrent_requests)
                    ]
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                
                total_time = time.time() - start_time
        
        # Analyze results
        successful_requests = sum(1 for r in results if isinstance(r, dict) and r.get('success'))
        avg_response_time = statistics.mean(r['response_time'] for r in results if isinstance(r, dict) and 'response_time' in r)
        
        # Assert concurrent performance SLOs
        # SLO: At least 95% of concurrent requests should succeed
        success_rate = successful_requests / concurrent_requests
        assert success_rate >= 0.95, f"Success rate too low: {success_rate:.2%}"
        
        # SLO: Average response time should remain under 3 seconds under concurrent load
        assert avg_response_time < 3.0, f"Average response time too high: {avg_response_time:.3f}s"
        
        # SLO: Total time should be significantly less than sequential processing
        sequential_time = concurrent_requests * 2.0  # Assume 2s per request
        assert total_time < sequential_time * 0.3, "Concurrent processing not providing expected speedup"
    
    @pytest.mark.performance
    async def test_health_endpoint_performance(self, client, performance_monitor):
        """Test /health endpoint performance"""
        iterations = 100
        response_times = []
        
        with performance_monitor.measure() as metrics:
            for i in range(iterations):
                start_time = time.time()
                response = client.get("/health")
                response_time = time.time() - start_time
                response_times.append(response_time)
                
                assert response.status_code == 200, f"Health check failed on iteration {i}"
        
        # Calculate statistics
        avg_time = statistics.mean(response_times)
        p95_time = sorted(response_times)[int(0.95 * len(response_times))]
        p99_time = sorted(response_times)[int(0.99 * len(response_times))]
        
        # Assert health endpoint SLOs
        # SLO: Health check should average under 10ms
        assert avg_time < 0.01, f"Health check too slow (avg): {avg_time*1000:.1f}ms"
        
        # SLO: 95th percentile should be under 50ms
        assert p95_time < 0.05, f"Health check p95 too slow: {p95_time*1000:.1f}ms"
        
        # SLO: 99th percentile should be under 100ms
        assert p99_time < 0.1, f"Health check p99 too slow: {p99_time*1000:.1f}ms"
    
    @pytest.mark.performance
    async def test_status_endpoint_performance(self, client, performance_monitor):
        """Test /status endpoint performance"""
        with performance_monitor.measure() as metrics:
            start_time = time.time()
            response = client.get("/status")
            response_time = time.time() - start_time
        
        # Assert status endpoint SLOs
        assert response.status_code == 200, "Status endpoint should return 200"
        assert response_time < 1.0, f"Status endpoint too slow: {response_time:.3f}s"
        
        # Verify response structure
        data = response.json()
        assert 'status' in data, "Status endpoint should return status field"
        assert 'timestamp' in data, "Status endpoint should return timestamp"
    
    @pytest.mark.performance
    async def test_api_throughput(self, performance_monitor, sample_requests):
        """Test API throughput under sustained load"""
        duration_seconds = 30  # Test for 30 seconds
        request_interval = 0.1  # 10 requests per second target
        
        requests_made = 0
        successful_requests = 0
        response_times = []
        
        with performance_monitor.measure() as metrics:
            start_time = time.time()
            end_time = start_time + duration_seconds
            
            # Mock processor for throughput test
            with patch('main.processor.process_pdt') as mock_process:
                mock_process.return_value = Mock(
                    pdt_id="throughput_test",
                    package_uri="gs://test/package.jsonl",
                    metadata_row_id="throughput_test",
                    processing_timestamp=datetime.now(),
                    quality_metrics=Mock(),
                    processing_metrics=Mock(),
                    output_artifacts={}
                )
                
                async with httpx.AsyncClient(app=app, base_url="http://test") as client:
                    while time.time() < end_time:
                        request_start = time.time()
                        
                        try:
                            response = await client.post("/ingest", json=sample_requests['small'])
                            requests_made += 1
                            
                            if response.status_code == 200:
                                successful_requests += 1
                            
                            response_times.append(time.time() - request_start)
                            
                        except Exception as e:
                            requests_made += 1
                            response_times.append(time.time() - request_start)
                        
                        # Maintain request interval
                        elapsed = time.time() - request_start
                        if elapsed < request_interval:
                            await asyncio.sleep(request_interval - elapsed)
        
        # Calculate throughput metrics
        actual_duration = time.time() - start_time
        throughput = successful_requests / actual_duration
        success_rate = successful_requests / requests_made if requests_made > 0 else 0
        avg_response_time = statistics.mean(response_times) if response_times else 0
        
        # Assert throughput SLOs
        # SLO: Should maintain at least 8 requests per second throughput
        assert throughput >= 8.0, f"Throughput too low: {throughput:.1f} req/s"
        
        # SLO: Success rate should remain above 98% under sustained load
        assert success_rate >= 0.98, f"Success rate degraded under load: {success_rate:.2%}"
        
        # SLO: Average response time should remain under 2 seconds under sustained load
        assert avg_response_time < 2.0, f"Response time degraded under sustained load: {avg_response_time:.3f}s"


@pytest.mark.performance
class TestAPIEndpointStress:
    """Stress tests for API endpoints under extreme conditions"""
    
    @pytest.mark.stress
    async def test_large_request_payload(self, client, performance_monitor):
        """Test API performance with very large request payloads"""
        # Create large request payload
        large_request = {
            "gcs_uri": "gs://test-bucket/large.pdf",
            "ocr_config": {"force_ocr": True},
            "table_config": {"force_tables": True},
            "municipal_context": {
                "municipality": "Large City" * 100,  # Large text field
                "description": "A" * 10000,  # 10KB description
                "metadata": {f"key_{i}": f"value_{i}" for i in range(1000)}  # Large dict
            },
            "evaluation_questions": [
                {
                    "question": f"Very long question with lots of text " * 20 + f" number {i}",
                    "category": f"category_{i}",
                    "context": "Context text " * 50
                }
                for i in range(500)  # 500 questions
            ]
        }
        
        with performance_monitor.measure() as metrics:
            with patch('main.processor.process_pdt') as mock_process:
                mock_process.return_value = Mock(
                    pdt_id="large_request_test",
                    package_uri="gs://test/package.jsonl",
                    metadata_row_id="large_request_test",
                    processing_timestamp=datetime.now(),
                    quality_metrics=Mock(),
                    processing_metrics=Mock(),
                    output_artifacts={}
                )
                
                start_time = time.time()
                response = client.post("/ingest", json=large_request)
                response_time = time.time() - start_time
        
        # Assert large payload SLOs
        assert response.status_code == 200, "API should handle large payloads"
        assert response_time < 10.0, f"Large payload processing too slow: {response_time:.3f}s"
        
        # Memory usage should still be reasonable
        memory_mb = metrics.memory_peak / 1024 / 1024
        assert memory_mb < 500, f"Memory usage too high for large payload: {memory_mb:.1f}MB"
    
    @pytest.mark.stress
    async def test_api_error_handling_performance(self, client, performance_monitor):
        """Test API performance when handling various error conditions"""
        error_requests = [
            # Invalid JSON structure
            {"invalid": "request"},
            # Missing required fields
            {"gcs_uri": "gs://test/file.pdf"},
            # Invalid GCS URI
            {"gcs_uri": "invalid-uri", "ocr_config": {"force_ocr": False}},
            # Empty request
            {}
        ]
        
        with performance_monitor.measure() as metrics:
            start_time = time.time()
            
            for error_request in error_requests * 10:  # Test each error 10 times
                request_start = time.time()
                response = client.post("/ingest", json=error_request)
                request_time = time.time() - request_start
                
                # Error responses should still be fast
                assert request_time < 1.0, f"Error handling too slow: {request_time:.3f}s"
                
                # Should return appropriate error codes
                assert response.status_code in [400, 422, 500], f"Unexpected status code: {response.status_code}"
            
            total_time = time.time() - start_time
        
        # Assert error handling SLOs
        assert total_time < 20.0, f"Total error handling too slow: {total_time:.3f}s"
        
        # Memory should remain stable during error handling
        memory_mb = metrics.memory_peak / 1024 / 1024
        assert memory_mb < 200, f"Memory usage too high during error handling: {memory_mb:.1f}MB"