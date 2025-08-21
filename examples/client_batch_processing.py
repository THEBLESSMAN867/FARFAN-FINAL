#!/usr/bin/env python3
"""
Batch processing example for the PDT Client Library.

This example demonstrates:
- Large-scale document processing
- Progress monitoring
- Resource management
- Results aggregation
"""

import asyncio
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging
from dataclasses import dataclass, asdict

from pdt_client import PDTClient, AuthConfig
from pdt_client.exceptions import PDTClientError, PDTAPIError
from farfan.schemas.api_models import (
    PDTProcessingRequest,
    BatchProcessingRequest,
    MunicipalContext,
    Priority
)


@dataclass
class BatchJobConfig:
    """Configuration for batch processing jobs."""
    name: str
    description: str
    document_uris: List[str]
    municipal_contexts: Dict[str, dict]
    priority: Priority = Priority.MEDIUM
    max_concurrent: int = 10
    timeout_per_document: int = 600
    retry_failed: bool = True


class BatchProcessingManager:
    """
    Manager for large-scale batch processing operations.
    
    Features:
    - Progress tracking
    - Resource management
    - Error handling and retries
    - Results aggregation
    - Report generation
    """
    
    def __init__(self, client: PDTClient):
        self.client = client
        self.logger = self._setup_logger()
        self.results = {
            'completed': [],
            'failed': [],
            'in_progress': [],
            'pending': []
        }
        self.start_time = None
        self.stats = {
            'documents_processed': 0,
            'total_processing_time': 0,
            'total_pages_processed': 0,
            'average_quality_score': 0,
            'recommendations_generated': 0
        }
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logging for batch processing."""
        logger = logging.getLogger('BatchProcessing')
        logger.setLevel(logging.INFO)
        
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    async def run_batch_job(self, config: BatchJobConfig) -> Dict[str, Any]:
        """
        Execute a batch processing job.
        
        Args:
            config: Batch job configuration
            
        Returns:
            Batch processing results and statistics
        """
        self.start_time = time.time()
        self.logger.info(f"🚀 Starting batch job: {config.name}")
        self.logger.info(f"   Documents to process: {len(config.document_uris)}")
        self.logger.info(f"   Max concurrent: {config.max_concurrent}")
        
        # Initialize progress tracking
        total_documents = len(config.document_uris)
        completed = 0
        
        # Create semaphore for concurrency control
        semaphore = asyncio.Semaphore(config.max_concurrent)
        
        # Create tasks for all documents
        tasks = []
        for uri in config.document_uris:
            task = self._process_document_with_tracking(
                semaphore, uri, config, completed, total_documents
            )
            tasks.append(task)
        
        # Execute all tasks
        self.logger.info("📋 Executing batch processing tasks...")
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        await self._process_batch_results(results, config.document_uris)
        
        # Generate final report
        return await self._generate_batch_report(config)
    
    async def _process_document_with_tracking(
        self,
        semaphore: asyncio.Semaphore,
        uri: str,
        config: BatchJobConfig,
        completed: int,
        total: int
    ):
        """Process single document with progress tracking."""
        async with semaphore:
            try:
                self.logger.info(f"🔄 Processing: {Path(uri).name}")
                
                # Get municipal context for this document
                municipal_context_dict = config.municipal_contexts.get(uri, {})
                municipal_context = MunicipalContext(**municipal_context_dict) if municipal_context_dict else None
                
                # Create processing request
                request = PDTProcessingRequest(
                    gcs_uri=uri,
                    municipal_context=municipal_context,
                    enable_adaptive_scoring=True,
                    enable_recommendations=True,
                    processing_priority=config.priority
                )
                
                # Process with timeout
                response = await asyncio.wait_for(
                    self.client.ingest_document_async(request),
                    timeout=config.timeout_per_document
                )
                
                self.logger.info(f"✅ Completed: {Path(uri).name} -> {response.pdt_id}")
                
                return {
                    'status': 'completed',
                    'uri': uri,
                    'response': response,
                    'error': None
                }
                
            except asyncio.TimeoutError:
                error_msg = f"Timeout after {config.timeout_per_document}s"
                self.logger.error(f"⏰ Timeout: {Path(uri).name} - {error_msg}")
                return {
                    'status': 'failed',
                    'uri': uri,
                    'response': None,
                    'error': error_msg
                }
                
            except Exception as e:
                self.logger.error(f"❌ Failed: {Path(uri).name} - {str(e)}")
                return {
                    'status': 'failed',
                    'uri': uri, 
                    'response': None,
                    'error': str(e)
                }
    
    async def _process_batch_results(self, results: List[Any], document_uris: List[str]):
        """Process and categorize batch results."""
        
        for i, result in enumerate(results):
            uri = document_uris[i]
            
            if isinstance(result, Exception):
                self.results['failed'].append({
                    'uri': uri,
                    'error': str(result),
                    'timestamp': time.time()
                })
            elif result['status'] == 'completed':
                self.results['completed'].append(result)
                self._update_stats(result['response'])
            else:
                self.results['failed'].append(result)
        
        self.logger.info(f"📊 Results: {len(self.results['completed'])} completed, {len(self.results['failed'])} failed")
    
    def _update_stats(self, response):
        """Update processing statistics."""
        self.stats['documents_processed'] += 1
        self.stats['total_processing_time'] += response.processing_metrics.processing_time_seconds
        self.stats['total_pages_processed'] += response.processing_metrics.pages_processed
        
        # Update quality score (running average)
        quality_score = response.quality_metrics.completeness_index
        n = self.stats['documents_processed']
        self.stats['average_quality_score'] = (
            (self.stats['average_quality_score'] * (n - 1) + quality_score) / n
        )
        
        # Count recommendations
        if response.recommendations:
            self.stats['recommendations_generated'] += response.recommendations.summary.total_recommendations
    
    async def _generate_batch_report(self, config: BatchJobConfig) -> Dict[str, Any]:
        """Generate comprehensive batch processing report."""
        
        end_time = time.time()
        total_time = end_time - self.start_time
        
        # Calculate success rate
        total_docs = len(config.document_uris)
        successful_docs = len(self.results['completed'])
        success_rate = (successful_docs / total_docs * 100) if total_docs > 0 else 0
        
        # Calculate throughput
        throughput = successful_docs / (total_time / 3600) if total_time > 0 else 0  # docs/hour
        
        report = {
            'job_info': {
                'name': config.name,
                'description': config.description,
                'started_at': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(self.start_time)),
                'completed_at': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(end_time)),
                'total_duration_seconds': total_time,
                'total_duration_human': self._format_duration(total_time)
            },
            'processing_summary': {
                'total_documents': total_docs,
                'successful_processing': successful_docs,
                'failed_processing': len(self.results['failed']),
                'success_rate_percent': round(success_rate, 2),
                'throughput_docs_per_hour': round(throughput, 2)
            },
            'performance_metrics': {
                'total_pages_processed': self.stats['total_pages_processed'],
                'average_processing_time_per_doc': (
                    self.stats['total_processing_time'] / self.stats['documents_processed']
                    if self.stats['documents_processed'] > 0 else 0
                ),
                'average_quality_score': round(self.stats['average_quality_score'], 3),
                'total_recommendations_generated': self.stats['recommendations_generated'],
                'average_recommendations_per_doc': (
                    self.stats['recommendations_generated'] / self.stats['documents_processed']
                    if self.stats['documents_processed'] > 0 else 0
                )
            },
            'detailed_results': {
                'completed_documents': [
                    {
                        'uri': result['uri'],
                        'pdt_id': result['response'].pdt_id,
                        'processing_time': result['response'].processing_metrics.processing_time_seconds,
                        'pages': result['response'].processing_metrics.pages_processed,
                        'quality_score': result['response'].quality_metrics.completeness_index,
                        'recommendations_count': (
                            result['response'].recommendations.summary.total_recommendations
                            if result['response'].recommendations else 0
                        )
                    }
                    for result in self.results['completed']
                ],
                'failed_documents': [
                    {
                        'uri': result['uri'],
                        'error': result['error'],
                        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(result.get('timestamp', time.time())))
                    }
                    for result in self.results['failed']
                ]
            }
        }
        
        return report
    
    def _format_duration(self, seconds: float) -> str:
        """Format duration in human readable format."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        seconds = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}h {minutes}m {seconds}s"
        elif minutes > 0:
            return f"{minutes}m {seconds}s"
        else:
            return f"{seconds}s"


async def create_sample_batch_job() -> BatchJobConfig:
    """Create a sample batch processing configuration."""
    
    # Sample municipal contexts
    municipal_contexts = {
        "gs://pdt-documents/medellin_pdt_2024.pdf": {
            "municipality_code": "05001",
            "municipality_name": "Medellín",
            "department": "Antioquia",
            "population": 2533424,
            "area_km2": 380.64,
            "budget": 7500000000000,
            "gdp_per_capita": 25000000,
            "urbanization_rate": 0.95,
            "education_index": 0.78,
            "health_index": 0.82,
            "poverty_index": 0.15,
            "infrastructure_index": 0.85,
            "governance_index": 0.72,
            "environmental_index": 0.68
        },
        "gs://pdt-documents/bogota_pdt_2024.pdf": {
            "municipality_code": "11001",
            "municipality_name": "Bogotá D.C.",
            "department": "Cundinamarca",
            "population": 7743955,
            "area_km2": 1587.0,
            "budget": 25000000000000,
            "gdp_per_capita": 35000000,
            "urbanization_rate": 1.0,
            "education_index": 0.85,
            "health_index": 0.88,
            "poverty_index": 0.10,
            "infrastructure_index": 0.92,
            "governance_index": 0.80,
            "environmental_index": 0.65
        },
        "gs://pdt-documents/cali_pdt_2024.pdf": {
            "municipality_code": "76001",
            "municipality_name": "Santiago de Cali",
            "department": "Valle del Cauca",
            "population": 2258653,
            "area_km2": 564.0,
            "budget": 6200000000000,
            "gdp_per_capita": 22000000,
            "urbanization_rate": 0.98,
            "education_index": 0.75,
            "health_index": 0.80,
            "poverty_index": 0.18,
            "infrastructure_index": 0.82,
            "governance_index": 0.75,
            "environmental_index": 0.70
        }
    }
    
    return BatchJobConfig(
        name="Q4 2024 PDT Analysis",
        description="Batch processing of Q4 2024 PDT documents for major Colombian cities",
        document_uris=list(municipal_contexts.keys()),
        municipal_contexts=municipal_contexts,
        priority=Priority.HIGH,
        max_concurrent=3,
        timeout_per_document=900,  # 15 minutes per document
        retry_failed=True
    )


async def main():
    """Main batch processing example."""
    
    # Setup client
    auth_config = AuthConfig(
        auth_type="token",
        token="your-api-token-here"  # Replace with actual token
    )
    
    async with PDTClient(
        base_url="http://localhost:8000",  # Replace with actual API URL
        auth=auth_config,
        timeout=900.0,  # 15 minute timeout
        max_retries=3,
        debug=True
    ) as client:
        
        # Create batch processing manager
        batch_manager = BatchProcessingManager(client)
        
        # Create sample batch job
        job_config = await create_sample_batch_job()
        
        # Run batch processing
        try:
            results = await batch_manager.run_batch_job(job_config)
            
            # Print summary
            print("\\n" + "="*60)
            print("📋 BATCH PROCESSING SUMMARY")
            print("="*60)
            print(f"Job: {results['job_info']['name']}")
            print(f"Duration: {results['job_info']['total_duration_human']}")
            print(f"Success Rate: {results['processing_summary']['success_rate_percent']}%")
            print(f"Documents Processed: {results['processing_summary']['successful_processing']}/{results['processing_summary']['total_documents']}")
            print(f"Average Quality Score: {results['performance_metrics']['average_quality_score']:.3f}")
            print(f"Total Recommendations: {results['performance_metrics']['total_recommendations_generated']}")
            print(f"Throughput: {results['processing_summary']['throughput_docs_per_hour']:.1f} docs/hour")
            
            # Save detailed report
            output_file = f"batch_report_{int(time.time())}.json"
            with open(output_file, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            
            print(f"\\n📄 Detailed report saved to: {output_file}")
            
            # Show failed documents if any
            if results['detailed_results']['failed_documents']:
                print("\\n❌ Failed Documents:")
                for failed_doc in results['detailed_results']['failed_documents']:
                    doc_name = Path(failed_doc['uri']).name
                    print(f"   - {doc_name}: {failed_doc['error']}")
            
        except Exception as e:
            print(f"💥 Batch processing failed: {e}")
            raise


if __name__ == "__main__":
    print("PDT Client Library - Batch Processing Example")
    print("=" * 60)
    
    asyncio.run(main())
    
    print("\\n🎉 Batch processing example completed!")