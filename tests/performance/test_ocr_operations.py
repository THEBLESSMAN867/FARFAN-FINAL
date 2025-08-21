"""
Performance tests for OCR operations
"""
import asyncio
import time
import statistics
import threading
from typing import Dict, List, Any, Tuple
import pytest
from unittest.mock import Mock, patch, MagicMock
from concurrent.futures import ThreadPoolExecutor, as_completed
import psutil
import gc

from ingestion_engine.ocr import needs_ocr, run_ocr
from tests.performance.monitoring import PerformanceMonitor


@pytest.fixture
def performance_monitor():
    """Fixture for performance monitoring"""
    return PerformanceMonitor()


@pytest.fixture
def mock_images():
    """Generate mock images of different sizes and complexities"""
    return {
        'small': Mock(width=400, height=300, format="RGB", size=(400, 300)),
        'medium': Mock(width=800, height=600, format="RGB", size=(800, 600)),
        'large': Mock(width=1600, height=1200, format="RGB", size=(1600, 1200)),
        'xlarge': Mock(width=3200, height=2400, format="RGB", size=(3200, 2400)),
        'text_heavy': Mock(width=800, height=600, format="RGB", size=(800, 600), text_density='high'),
        'image_heavy': Mock(width=800, height=600, format="RGB", size=(800, 600), text_density='low'),
        'mixed_content': Mock(width=800, height=600, format="RGB", size=(800, 600), text_density='medium')
    }


@pytest.fixture
def mock_text_samples():
    """Sample texts for OCR quality testing"""
    return {
        'clean': "This is clean, readable text with proper spacing and formatting.",
        'poor_quality': "Th1s 1s p00r qu4l1ty t3xt w1th sc4nn1ng 4rt1f4cts.",
        'sparse': "   Few    words   with   lots    of    spacing   ",
        'dense': "Verydensetext withoutspaces andpoorformatting thatishard toread",
        'empty': "",
        'mixed': "Clean text mixed with p00r qu4l1ty and   spacing issues."
    }


class OCRPerformanceTest:
    """Performance test suite for OCR operations"""
    
    @pytest.mark.performance
    async def test_single_ocr_performance(self, performance_monitor, mock_images, mock_text_samples):
        """Test OCR performance for single image processing"""
        results = {}
        
        for image_type, mock_image in mock_images.items():
            with performance_monitor.measure() as metrics:
                with patch('ingestion_engine.ocr.run_ocr') as mock_ocr:
                    # Simulate OCR processing time based on image size
                    def ocr_side_effect(image):
                        # Simulate processing delay based on image size
                        width = getattr(image, 'width', 800)
                        height = getattr(image, 'height', 600)
                        pixels = width * height
                        processing_time = min(pixels / 1000000, 3.0)  # Max 3 seconds
                        time.sleep(processing_time)
                        return mock_text_samples['clean']
                    
                    mock_ocr.side_effect = ocr_side_effect
                    
                    start_time = time.time()
                    result_text = run_ocr(mock_image)
                    processing_time = time.time() - start_time
            
            results[image_type] = {
                'processing_time': processing_time,
                'memory_peak': metrics.memory_peak,
                'cpu_usage': metrics.cpu_usage_avg,
                'result_length': len(result_text) if result_text else 0
            }
        
        # Assert single OCR performance SLOs
        for image_type, result in results.items():
            # SLO: Single OCR should complete within 5 seconds for any image
            assert result['processing_time'] < 5.0, f"OCR too slow for {image_type}: {result['processing_time']:.3f}s"
            
            # SLO: Memory usage should not exceed 200MB for single OCR operation
            memory_mb = result['memory_peak'] / 1024 / 1024
            assert memory_mb < 200, f"OCR memory usage too high for {image_type}: {memory_mb:.1f}MB"
            
            # SLO: CPU usage should not exceed 90% for single OCR
            assert result['cpu_usage'] < 90.0, f"OCR CPU usage too high for {image_type}: {result['cpu_usage']:.1f}%"
    
    @pytest.mark.performance
    async def test_batch_ocr_performance(self, performance_monitor, mock_images):
        """Test OCR performance for batch processing"""
        batch_sizes = [5, 10, 25, 50]
        results = {}
        
        for batch_size in batch_sizes:
            # Create batch of mixed image types
            image_batch = [mock_images['medium'] for _ in range(batch_size)]
            
            with performance_monitor.measure() as metrics:
                with patch('ingestion_engine.ocr.run_ocr') as mock_ocr:
                    def ocr_side_effect(image):
                        time.sleep(0.1)  # Simulate 100ms processing per image
                        return "OCR result text"
                    
                    mock_ocr.side_effect = ocr_side_effect
                    
                    start_time = time.time()
                    
                    # Process batch sequentially
                    sequential_results = []
                    for image in image_batch:
                        result = run_ocr(image)
                        sequential_results.append(result)
                    
                    sequential_time = time.time() - start_time
                    
                    # Process batch in parallel
                    start_time = time.time()
                    with ThreadPoolExecutor(max_workers=4) as executor:
                        parallel_results = list(executor.map(run_ocr, image_batch))
                    
                    parallel_time = time.time() - start_time
            
            results[batch_size] = {
                'sequential_time': sequential_time,
                'parallel_time': parallel_time,
                'speedup_ratio': sequential_time / parallel_time if parallel_time > 0 else 0,
                'memory_peak': metrics.memory_peak,
                'cpu_usage': metrics.cpu_usage_avg,
                'throughput': batch_size / parallel_time if parallel_time > 0 else 0
            }
        
        # Assert batch OCR performance SLOs
        for batch_size, result in results.items():
            # SLO: Parallel processing should provide at least 2x speedup
            assert result['speedup_ratio'] >= 2.0, f"Insufficient speedup for batch {batch_size}: {result['speedup_ratio']:.2f}x"
            
            # SLO: Throughput should increase with batch size (up to resource limits)
            if batch_size <= 25:  # Before hitting resource limits
                expected_min_throughput = batch_size / 5.0  # Should process at least 1 image per 5 seconds
                assert result['throughput'] >= expected_min_throughput, f"Low throughput for batch {batch_size}: {result['throughput']:.1f} img/s"
            
            # SLO: Memory usage should scale reasonably with batch size
            memory_mb = result['memory_peak'] / 1024 / 1024
            max_expected_memory = 50 + (batch_size * 10)  # Base + 10MB per image
            assert memory_mb < max_expected_memory, f"Memory scaling poor for batch {batch_size}: {memory_mb:.1f}MB"
    
    @pytest.mark.performance
    async def test_ocr_quality_vs_performance(self, performance_monitor, mock_images, mock_text_samples):
        """Test OCR performance vs quality trade-offs"""
        # Simulate different OCR quality settings
        quality_settings = {
            'fast': {'accuracy': 0.85, 'processing_time_factor': 0.5},
            'balanced': {'accuracy': 0.92, 'processing_time_factor': 1.0},
            'high_quality': {'accuracy': 0.98, 'processing_time_factor': 2.0}
        }
        
        results = {}
        
        for setting, params in quality_settings.items():
            with performance_monitor.measure() as metrics:
                with patch('ingestion_engine.ocr.run_ocr') as mock_ocr:
                    def quality_ocr_side_effect(image):
                        base_time = 0.5  # Base processing time
                        actual_time = base_time * params['processing_time_factor']
                        time.sleep(actual_time)
                        
                        # Simulate text quality based on setting
                        if params['accuracy'] > 0.95:
                            return mock_text_samples['clean']
                        elif params['accuracy'] > 0.90:
                            return mock_text_samples['mixed']
                        else:
                            return mock_text_samples['poor_quality']
                    
                    mock_ocr.side_effect = quality_ocr_side_effect
                    
                    # Process multiple images to get average performance
                    images = [mock_images['medium'] for _ in range(10)]
                    
                    start_time = time.time()
                    ocr_results = [run_ocr(img) for img in images]
                    total_time = time.time() - start_time
                    
                    avg_time_per_image = total_time / len(images)
            
            results[setting] = {
                'avg_processing_time': avg_time_per_image,
                'expected_accuracy': params['accuracy'],
                'memory_peak': metrics.memory_peak,
                'cpu_usage': metrics.cpu_usage_avg,
                'quality_score': len([r for r in ocr_results if len(r) > 10]) / len(ocr_results)  # Simple quality metric
            }
        
        # Assert quality vs performance SLOs
        # SLO: Fast setting should be under 0.5s per image
        assert results['fast']['avg_processing_time'] < 0.5, "Fast OCR setting too slow"
        
        # SLO: High quality should be under 2s per image
        assert results['high_quality']['avg_processing_time'] < 2.0, "High quality OCR too slow"
        
        # SLO: Performance should scale predictably with quality settings
        assert results['fast']['avg_processing_time'] < results['balanced']['avg_processing_time'], "Quality settings not scaling correctly"
        assert results['balanced']['avg_processing_time'] < results['high_quality']['avg_processing_time'], "Quality settings not scaling correctly"
    
    @pytest.mark.performance
    async def test_ocr_memory_management(self, performance_monitor, mock_images):
        """Test OCR memory management and cleanup"""
        initial_memory = psutil.Process().memory_info().rss
        peak_memory = initial_memory
        memory_measurements = []
        
        with performance_monitor.measure() as metrics:
            with patch('ingestion_engine.ocr.run_ocr') as mock_ocr:
                def memory_intensive_ocr(image):
                    # Simulate memory allocation during OCR
                    dummy_data = bytearray(10 * 1024 * 1024)  # 10MB allocation
                    time.sleep(0.1)
                    del dummy_data
                    gc.collect()
                    return "OCR result"
                
                mock_ocr.side_effect = memory_intensive_ocr
                
                # Process images and monitor memory
                for i in range(50):  # Process 50 images
                    current_memory = psutil.Process().memory_info().rss
                    memory_measurements.append(current_memory)
                    peak_memory = max(peak_memory, current_memory)
                    
                    # Process image
                    result = run_ocr(mock_images['medium'])
                    
                    # Force garbage collection periodically
                    if i % 10 == 0:
                        gc.collect()
                
                final_memory = psutil.Process().memory_info().rss
        
        # Calculate memory statistics
        max_memory_growth = (peak_memory - initial_memory) / 1024 / 1024  # MB
        final_memory_growth = (final_memory - initial_memory) / 1024 / 1024  # MB
        memory_variance = statistics.variance(memory_measurements) if len(memory_measurements) > 1 else 0
        
        # Assert memory management SLOs
        # SLO: Maximum memory growth should not exceed 100MB during OCR processing
        assert max_memory_growth < 100, f"Memory growth too high: {max_memory_growth:.1f}MB"
        
        # SLO: Final memory should return close to initial (max 20MB difference)
        assert final_memory_growth < 20, f"Memory leak detected: {final_memory_growth:.1f}MB not freed"
        
        # SLO: Memory usage should be relatively stable (low variance)
        normalized_variance = memory_variance / (initial_memory ** 2)
        assert normalized_variance < 0.01, "Memory usage too unstable during OCR processing"
    
    @pytest.mark.performance
    async def test_concurrent_ocr_limits(self, performance_monitor, mock_images):
        """Test OCR performance under maximum concurrent load"""
        max_concurrent_levels = [5, 10, 20, 50]
        results = {}
        
        for concurrent_level in max_concurrent_levels:
            with performance_monitor.measure() as metrics:
                with patch('ingestion_engine.ocr.run_ocr') as mock_ocr:
                    def concurrent_ocr_side_effect(image):
                        time.sleep(0.2)  # 200ms processing time
                        return f"OCR result for {image}"
                    
                    mock_ocr.side_effect = concurrent_ocr_side_effect
                    
                    # Create concurrent OCR tasks
                    images = [mock_images['medium'] for _ in range(concurrent_level)]
                    
                    start_time = time.time()
                    
                    with ThreadPoolExecutor(max_workers=concurrent_level) as executor:
                        futures = [executor.submit(run_ocr, img) for img in images]
                        completed_results = []
                        failed_results = []
                        
                        for future in as_completed(futures, timeout=10):
                            try:
                                result = future.result(timeout=5)
                                completed_results.append(result)
                            except Exception as e:
                                failed_results.append(str(e))
                    
                    total_time = time.time() - start_time
            
            success_rate = len(completed_results) / concurrent_level
            throughput = len(completed_results) / total_time if total_time > 0 else 0
            
            results[concurrent_level] = {
                'success_rate': success_rate,
                'total_time': total_time,
                'throughput': throughput,
                'memory_peak': metrics.memory_peak,
                'cpu_usage': metrics.cpu_usage_avg,
                'failed_count': len(failed_results)
            }
        
        # Assert concurrent OCR limits SLOs
        for concurrent_level, result in results.items():
            # SLO: Success rate should remain above 90% even at high concurrency
            assert result['success_rate'] >= 0.9, f"Success rate too low at {concurrent_level} concurrent: {result['success_rate']:.2%}"
            
            # SLO: System should handle at least 10 concurrent OCR operations efficiently
            if concurrent_level <= 10:
                assert result['success_rate'] >= 0.98, f"Success rate degraded at reasonable concurrency {concurrent_level}: {result['success_rate']:.2%}"
            
            # SLO: Memory usage should not grow exponentially with concurrency
            memory_mb = result['memory_peak'] / 1024 / 1024
            max_expected_memory = 100 + (concurrent_level * 20)  # Base + 20MB per concurrent operation
            assert memory_mb < max_expected_memory, f"Memory usage too high at {concurrent_level} concurrent: {memory_mb:.1f}MB"


@pytest.mark.performance 
class TestOCRStressConditions:
    """Stress tests for OCR under extreme conditions"""
    
    @pytest.mark.stress
    async def test_ocr_under_memory_pressure(self, performance_monitor, mock_images):
        """Test OCR performance when system memory is under pressure"""
        # Simulate memory pressure
        memory_hogs = []
        
        try:
            # Allocate large chunks of memory to create pressure
            for i in range(5):
                memory_hogs.append(bytearray(100 * 1024 * 1024))  # 100MB each
            
            with performance_monitor.measure() as metrics:
                with patch('ingestion_engine.ocr.run_ocr') as mock_ocr:
                    mock_ocr.return_value = "OCR result under memory pressure"
                    
                    # Perform OCR operations under memory pressure
                    start_time = time.time()
                    successful_operations = 0
                    
                    for i in range(20):
                        try:
                            result = run_ocr(mock_images['medium'])
                            if result:
                                successful_operations += 1
                        except Exception:
                            pass  # Expected under memory pressure
                    
                    total_time = time.time() - start_time
            
            success_rate = successful_operations / 20
            
            # Assert OCR behavior under memory pressure
            # SLO: At least 70% of operations should succeed even under memory pressure
            assert success_rate >= 0.7, f"OCR failed too often under memory pressure: {success_rate:.2%}"
            
            # SLO: Operations should not hang indefinitely (max 30 seconds total)
            assert total_time < 30.0, f"OCR operations took too long under memory pressure: {total_time:.1f}s"
        
        finally:
            # Clean up memory pressure
            del memory_hogs
            gc.collect()
    
    @pytest.mark.stress
    async def test_ocr_rapid_succession(self, performance_monitor, mock_images):
        """Test OCR performance with rapid successive calls"""
        call_count = 100
        min_interval = 0.01  # 10ms between calls
        
        with performance_monitor.measure() as metrics:
            with patch('ingestion_engine.ocr.run_ocr') as mock_ocr:
                mock_ocr.return_value = "Rapid OCR result"
                
                start_time = time.time()
                successful_calls = 0
                
                for i in range(call_count):
                    call_start = time.time()
                    try:
                        result = run_ocr(mock_images['small'])
                        if result:
                            successful_calls += 1
                    except Exception:
                        pass
                    
                    # Maintain minimum interval
                    elapsed = time.time() - call_start
                    if elapsed < min_interval:
                        await asyncio.sleep(min_interval - elapsed)
                
                total_time = time.time() - start_time
        
        success_rate = successful_calls / call_count
        call_rate = successful_calls / total_time
        
        # Assert rapid succession performance SLOs  
        # SLO: Should handle at least 90% of rapid calls successfully
        assert success_rate >= 0.9, f"Success rate too low for rapid calls: {success_rate:.2%}"
        
        # SLO: Should maintain reasonable call rate (at least 50 calls/second)
        assert call_rate >= 50.0, f"Call rate too low: {call_rate:.1f} calls/s"
        
        # SLO: Memory should remain stable during rapid calls
        memory_mb = metrics.memory_peak / 1024 / 1024
        assert memory_mb < 300, f"Memory usage too high during rapid calls: {memory_mb:.1f}MB"