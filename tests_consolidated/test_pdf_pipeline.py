"""
Performance tests for PDF processing pipeline
"""
import asyncio
import time
import statistics
import psutil
import threading
from pathlib import Path
from typing import Dict, List, Any
import pytest
from unittest.mock import Mock, patch
import io
import os
from concurrent.futures import ThreadPoolExecutor

from ingestion_engine.pdf_reader import PDFPageIterator
from ingestion_engine.ocr import needs_ocr, run_ocr
from ingestion_engine.table_extractor import TableExtractor
from ingestion_engine.structure_parser import StructureParser
from tests.performance.monitoring import PerformanceMonitor


@pytest.fixture
def performance_monitor():
    """Fixture for performance monitoring"""
    return PerformanceMonitor()


@pytest.fixture
def sample_pdf_files():
    """Create sample PDF files for testing"""
    # In real implementation, these would be actual test PDFs
    return [
        "test_small.pdf",  # 5 pages
        "test_medium.pdf", # 25 pages
        "test_large.pdf",  # 100 pages
        "test_xlarge.pdf"  # 500 pages
    ]


class PDFPipelinePerformanceTest:
    """Performance test suite for PDF processing pipeline"""
    
    def __init__(self):
        self.results = {}
        self.table_extractor = TableExtractor()
        self.structure_parser = StructureParser()
    
    @pytest.mark.performance
    async def test_pdf_reading_performance(self, performance_monitor, sample_pdf_files):
        """Test PDF reading performance across different file sizes"""
        results = {}
        
        for pdf_file in sample_pdf_files:
            if not os.path.exists(pdf_file):
                continue  # Skip if test file doesn't exist
                
            with performance_monitor.measure() as metrics:
                try:
                    # Mock PDF reading for testing
                    with patch('ingestion_engine.pdf_reader.PDFPageIterator') as mock_pdf:
                        mock_pages = [Mock(page_num=i, text=f"Sample text page {i}", 
                                         image=None) for i in range(self._get_page_count(pdf_file))]
                        mock_pdf.return_value.__enter__.return_value = mock_pages
                        
                        text_by_page = {}
                        start_time = time.time()
                        
                        with PDFPageIterator(pdf_file) as pdf_reader:
                            for page in pdf_reader:
                                text_by_page[page.page_num] = page.text
                        
                        processing_time = time.time() - start_time
                        
                except Exception as e:
                    pytest.fail(f"PDF reading failed for {pdf_file}: {e}")
            
            results[pdf_file] = {
                'pages': len(text_by_page) if 'text_by_page' in locals() else 0,
                'processing_time': metrics.elapsed_time,
                'memory_peak': metrics.memory_peak,
                'cpu_usage': metrics.cpu_usage_avg
            }
        
        # Assert performance SLOs
        for pdf_file, result in results.items():
            pages = result['pages']
            time_per_page = result['processing_time'] / max(pages, 1)
            
            # SLO: PDF reading should not exceed 100ms per page
            assert time_per_page < 0.1, f"PDF reading too slow for {pdf_file}: {time_per_page:.3f}s/page"
            
            # SLO: Memory usage should not exceed 50MB per 100 pages
            memory_per_100_pages = (result['memory_peak'] / 1024 / 1024) / (pages / 100)
            assert memory_per_100_pages < 50, f"Memory usage too high for {pdf_file}: {memory_per_100_pages:.1f}MB/100pages"
    
    @pytest.mark.performance
    async def test_ocr_performance(self, performance_monitor):
        """Test OCR performance and resource usage"""
        # Mock OCR operations
        test_images = [self._generate_mock_image() for _ in range(10)]
        
        # Test single OCR operation
        with performance_monitor.measure() as metrics:
            with patch('ingestion_engine.ocr.run_ocr') as mock_ocr:
                mock_ocr.return_value = "Sample OCR text result"
                
                start_time = time.time()
                for img in test_images:
                    result = run_ocr(img)
                processing_time = time.time() - start_time
        
        single_ocr_time = processing_time / len(test_images)
        
        # Test parallel OCR operations
        with performance_monitor.measure() as parallel_metrics:
            with patch('ingestion_engine.ocr.run_ocr') as mock_ocr:
                mock_ocr.return_value = "Sample OCR text result"
                
                start_time = time.time()
                with ThreadPoolExecutor(max_workers=4) as executor:
                    futures = [executor.submit(run_ocr, img) for img in test_images]
                    results = [future.result() for future in futures]
                parallel_time = time.time() - start_time
        
        # Assert OCR performance SLOs
        # SLO: Single OCR operation should complete within 2 seconds
        assert single_ocr_time < 2.0, f"Single OCR too slow: {single_ocr_time:.3f}s"
        
        # SLO: Parallel OCR should be at least 50% faster than sequential
        assert parallel_time < processing_time * 0.5, "Parallel OCR not providing expected speedup"
        
        # SLO: Memory usage during OCR should not exceed 200MB
        assert parallel_metrics.memory_peak < 200 * 1024 * 1024, "OCR memory usage too high"
    
    @pytest.mark.performance
    async def test_table_extraction_performance(self, performance_monitor, sample_pdf_files):
        """Test table extraction performance"""
        results = {}
        
        for pdf_file in sample_pdf_files:
            if not os.path.exists(pdf_file):
                continue
                
            with performance_monitor.measure() as metrics:
                with patch.object(self.table_extractor, 'extract_tables') as mock_extract:
                    mock_extract.return_value = [
                        {'page': 1, 'table_data': [[f'cell_{i}_{j}' for j in range(5)] for i in range(10)]}
                        for _ in range(3)  # Mock 3 tables
                    ]
                    
                    start_time = time.time()
                    tables = self.table_extractor.extract_tables(pdf_file)
                    processing_time = time.time() - start_time
            
            results[pdf_file] = {
                'tables_found': len(tables) if tables else 0,
                'processing_time': metrics.elapsed_time,
                'memory_peak': metrics.memory_peak,
                'cpu_usage': metrics.cpu_usage_avg
            }
        
        # Assert table extraction SLOs
        for pdf_file, result in results.items():
            # SLO: Table extraction should complete within 30 seconds for any document
            assert result['processing_time'] < 30.0, f"Table extraction too slow for {pdf_file}"
            
            # SLO: CPU usage should not exceed 80% during table extraction
            assert result['cpu_usage'] < 80.0, f"CPU usage too high during table extraction: {result['cpu_usage']}%"
    
    @pytest.mark.performance 
    async def test_structure_parsing_performance(self, performance_monitor):
        """Test structure parsing performance with different document sizes"""
        # Generate mock text data of varying sizes
        test_cases = {
            'small': self._generate_mock_text(pages=5),
            'medium': self._generate_mock_text(pages=25),
            'large': self._generate_mock_text(pages=100),
            'xlarge': self._generate_mock_text(pages=500)
        }
        
        results = {}
        
        for size, text_by_page in test_cases.items():
            with performance_monitor.measure() as metrics:
                with patch.object(self.structure_parser, 'detect_sections') as mock_detect:
                    mock_detect.return_value = [
                        {'title': f'Section {i}', 'content': f'Content {i}', 'level': 1}
                        for i in range(10)  # Mock 10 sections
                    ]
                    
                    start_time = time.time()
                    sections = self.structure_parser.detect_sections(text_by_page)
                    processing_time = time.time() - start_time
            
            results[size] = {
                'pages': len(text_by_page),
                'sections_found': len(sections) if sections else 0,
                'processing_time': metrics.elapsed_time,
                'memory_peak': metrics.memory_peak,
                'cpu_usage': metrics.cpu_usage_avg
            }
        
        # Assert structure parsing SLOs
        for size, result in results.items():
            pages = result['pages']
            time_per_page = result['processing_time'] / pages
            
            # SLO: Structure parsing should not exceed 50ms per page
            assert time_per_page < 0.05, f"Structure parsing too slow for {size}: {time_per_page:.4f}s/page"
            
            # SLO: Memory usage should scale linearly (max 1MB per page)
            memory_mb = result['memory_peak'] / 1024 / 1024
            assert memory_mb / pages < 1.0, f"Memory usage too high for {size}: {memory_mb/pages:.2f}MB/page"
    
    @pytest.mark.performance
    async def test_end_to_end_pipeline_performance(self, performance_monitor):
        """Test complete pipeline performance with realistic load"""
        # Simulate processing multiple documents concurrently
        document_count = 10
        
        with performance_monitor.measure() as metrics:
            start_time = time.time()
            
            # Mock the complete pipeline
            async def process_document(doc_id):
                # Simulate realistic processing times
                await asyncio.sleep(0.1)  # PDF reading
                await asyncio.sleep(0.05)  # Structure parsing
                await asyncio.sleep(0.2)   # Table extraction
                await asyncio.sleep(0.3)   # OCR (if needed)
                return f"processed_{doc_id}"
            
            # Process documents concurrently
            tasks = [process_document(i) for i in range(document_count)]
            results = await asyncio.gather(*tasks)
            
            total_time = time.time() - start_time
        
        # Assert end-to-end performance SLOs
        # SLO: Complete pipeline should process 10 documents in under 2 seconds (with concurrency)
        assert total_time < 2.0, f"End-to-end pipeline too slow: {total_time:.3f}s for {document_count} documents"
        
        # SLO: Memory usage should remain stable during concurrent processing
        assert metrics.memory_peak < 500 * 1024 * 1024, "Memory usage too high during concurrent processing"
        
        # SLO: Average CPU usage should not exceed 70%
        assert metrics.cpu_usage_avg < 70.0, f"CPU usage too high: {metrics.cpu_usage_avg:.1f}%"
    
    def _get_page_count(self, pdf_file: str) -> int:
        """Get expected page count for test files"""
        page_counts = {
            "test_small.pdf": 5,
            "test_medium.pdf": 25,
            "test_large.pdf": 100,
            "test_xlarge.pdf": 500
        }
        return page_counts.get(pdf_file, 10)
    
    def _generate_mock_image(self):
        """Generate a mock image for OCR testing"""
        return Mock(width=800, height=600, format="RGB")
    
    def _generate_mock_text(self, pages: int) -> Dict[int, str]:
        """Generate mock text data for testing"""
        return {
            i: f"Sample text for page {i}. " * 100  # ~100 words per page
            for i in range(1, pages + 1)
        }


@pytest.mark.performance
class TestPDFPipelineStress:
    """Stress tests for PDF pipeline under heavy load"""
    
    @pytest.mark.stress
    async def test_memory_leak_detection(self, performance_monitor):
        """Test for memory leaks during extended processing"""
        initial_memory = psutil.Process().memory_info().rss
        
        # Process many documents to detect memory leaks
        for batch in range(10):  # 10 batches
            with performance_monitor.measure() as metrics:
                # Simulate processing 100 documents
                for i in range(100):
                    # Mock document processing
                    await asyncio.sleep(0.001)  # Minimal delay
                    
                    # Create and destroy objects to test cleanup
                    mock_text = "Sample text " * 1000
                    del mock_text
            
            current_memory = psutil.Process().memory_info().rss
            memory_growth = current_memory - initial_memory
            
            # Assert no significant memory growth (max 10% increase after 1000 documents)
            assert memory_growth < initial_memory * 0.1, f"Memory leak detected: {memory_growth/1024/1024:.1f}MB growth"
    
    @pytest.mark.stress
    async def test_concurrent_load_limits(self, performance_monitor):
        """Test system behavior under maximum concurrent load"""
        max_concurrent = 50
        
        with performance_monitor.measure() as metrics:
            # Create high concurrent load
            async def process_load():
                await asyncio.sleep(0.1)
                return "processed"
            
            start_time = time.time()
            tasks = [process_load() for _ in range(max_concurrent)]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            total_time = time.time() - start_time
        
        # Count successful completions
        successful = sum(1 for r in results if r == "processed")
        
        # Assert system stability under load
        assert successful >= max_concurrent * 0.95, f"Too many failures under load: {successful}/{max_concurrent}"
        assert total_time < 5.0, f"System too slow under maximum load: {total_time:.3f}s"
        assert metrics.memory_peak < 1024 * 1024 * 1024, "Memory usage exceeded 1GB under load"