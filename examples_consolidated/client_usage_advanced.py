#!/usr/bin/env python3
"""
Advanced usage example for the PDT Client Library.

This example demonstrates advanced features:
- Batch processing
- Model training
- System monitoring
- Error handling strategies
- Configuration management
"""

import asyncio
import json
import time
from pathlib import Path
from typing import List, Dict, Any

from pdt_client import PDTClient, AuthConfig, GoogleCloudAuth
from pdt_client.exceptions import PDTAPIError, PDTValidationError, PDTTimeoutError
from farfan.schemas.api_models import (
    PDTProcessingRequest,
    BatchProcessingRequest,
    ModelTrainingRequest,
    EvaluationQuestion,
    MunicipalContext,
    Priority
)


class PDTProcessingOrchestrator:
    """
    Advanced orchestrator for PDT processing operations.
    Demonstrates best practices for production usage.
    """
    
    def __init__(self, client: PDTClient):
        self.client = client
        self.processed_documents = []
        self.failed_documents = []
    
    async def process_multiple_documents(
        self, 
        document_uris: List[str],
        municipal_contexts: Dict[str, MunicipalContext],
        max_concurrent: int = 5
    ) -> Dict[str, Any]:
        """
        Process multiple documents concurrently with error handling.
        
        Args:
            document_uris: List of GCS URIs to process
            municipal_contexts: Municipal context per document
            max_concurrent: Maximum concurrent processing jobs
            
        Returns:
            Processing summary with results and errors
        """
        print(f"🚀 Starting batch processing of {len(document_uris)} documents...")
        print(f"   Max concurrent jobs: {max_concurrent}")
        
        semaphore = asyncio.Semaphore(max_concurrent)
        tasks = []
        
        for uri in document_uris:
            task = self._process_single_document_with_semaphore(
                semaphore, uri, municipal_contexts.get(uri)
            )
            tasks.append(task)
        
        # Wait for all tasks to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        successful = 0
        failed = 0
        
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                print(f"❌ Document {i+1} failed: {result}")
                self.failed_documents.append({
                    'uri': document_uris[i],
                    'error': str(result)
                })
                failed += 1
            else:
                print(f"✅ Document {i+1} processed: {result.pdt_id}")
                self.processed_documents.append(result)
                successful += 1
        
        return {
            'total_documents': len(document_uris),
            'successful': successful,
            'failed': failed,
            'success_rate': successful / len(document_uris) * 100,
            'processed_documents': self.processed_documents,
            'failed_documents': self.failed_documents
        }
    
    async def _process_single_document_with_semaphore(
        self, 
        semaphore: asyncio.Semaphore, 
        uri: str, 
        municipal_context: MunicipalContext
    ):
        """Process single document with semaphore control."""
        async with semaphore:
            return await self._process_with_retry(uri, municipal_context)
    
    async def _process_with_retry(
        self, 
        uri: str, 
        municipal_context: MunicipalContext,
        max_retries: int = 3
    ):
        """Process document with custom retry logic."""
        
        request = PDTProcessingRequest(
            gcs_uri=uri,
            municipal_context=municipal_context,
            enable_adaptive_scoring=True,
            enable_recommendations=True,
            processing_priority=Priority.HIGH
        )
        
        for attempt in range(max_retries + 1):
            try:
                response = await self.client.ingest_document_async(request)
                
                # Wait for processing to complete if needed
                await self._wait_for_completion(response.pdt_id)
                
                return response
                
            except PDTTimeoutError:
                if attempt == max_retries:
                    raise
                print(f"⏰ Timeout on attempt {attempt + 1}, retrying...")
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
                
            except PDTValidationError as e:
                # Don't retry validation errors
                print(f"❌ Validation error: {e.message}")
                raise
                
            except PDTAPIError as e:
                if e.status_code >= 500:  # Server errors, retry
                    if attempt == max_retries:
                        raise
                    print(f"🔄 Server error on attempt {attempt + 1}, retrying...")
                    await asyncio.sleep(2 ** attempt)
                else:  # Client errors, don't retry
                    raise
    
    async def _wait_for_completion(
        self, 
        pdt_id: str, 
        max_wait_time: int = 300,
        poll_interval: int = 10
    ):
        """Wait for document processing to complete."""
        
        start_time = time.time()
        
        while (time.time() - start_time) < max_wait_time:
            try:
                status = self.client.get_processing_status(pdt_id)
                
                if status.status == "completed":
                    print(f"✅ Processing completed for {pdt_id}")
                    return
                elif status.status == "failed":
                    raise PDTAPIError(f"Processing failed for {pdt_id}", 500)
                
                print(f"⏳ Processing {status.progress_percentage}% complete...")
                await asyncio.sleep(poll_interval)
                
            except PDTAPIError as e:
                if e.status_code == 404:
                    # Document not found, might be completed and cleaned up
                    return
                raise
        
        raise PDTTimeoutError(f"Processing did not complete within {max_wait_time}s")


async def advanced_example():
    """Demonstrate advanced PDT client usage."""
    
    # Setup authentication using Google Cloud
    try:
        auth = GoogleCloudAuth(
            service_account_path="/path/to/service-account.json",  # Update path
            project_id="your-gcp-project-id",  # Update project
            scopes=['https://www.googleapis.com/auth/cloud-platform']
        )
    except ImportError:
        # Fallback to token auth if Google Cloud libraries not available
        auth = AuthConfig(
            auth_type="token",
            token="your-api-token"
        )
    
    async with PDTClient(
        base_url="https://your-api-domain.com",  # Update URL
        auth=auth,
        timeout=600.0,  # 10 minute timeout for long operations
        max_retries=5,
        debug=True
    ) as client:
        
        # 1. System health check before starting
        print("🏥 Checking system health...")
        try:
            health = client.get_health_check()
            system_status = client.get_system_status()
            
            print(f"   System: {health.get('status')}")
            print(f"   Queue length: {system_status.processing_queue_length}")
            print(f"   Available workers: {system_status.available_workers}")
            
            if system_status.available_workers < 1:
                print("⚠️  No workers available, processing may be slow")
                
        except Exception as e:
            print(f"❌ Health check failed: {e}")
            return
        
        # 2. Setup municipal contexts
        municipal_contexts = {
            "gs://bucket/medellin_pdt.pdf": MunicipalContext(
                municipality_code="05001",
                municipality_name="Medellín",
                department="Antioquia",
                population=2533424,
                area_km2=380.64,
                budget=7500000000000,
                gdp_per_capita=25000000,
                urbanization_rate=0.95,
                education_index=0.78,
                health_index=0.82,
                poverty_index=0.15,
                infrastructure_index=0.85,
                governance_index=0.72,
                environmental_index=0.68
            ),
            "gs://bucket/bogota_pdt.pdf": MunicipalContext(
                municipality_code="11001",
                municipality_name="Bogotá",
                department="Cundinamarca", 
                population=7743955,
                area_km2=1587.0,
                budget=25000000000000,
                gdp_per_capita=35000000,
                urbanization_rate=1.0,
                education_index=0.85,
                health_index=0.88,
                poverty_index=0.10,
                infrastructure_index=0.92,
                governance_index=0.80,
                environmental_index=0.65
            )
        }
        
        # 3. Advanced batch processing
        orchestrator = PDTProcessingOrchestrator(client)
        
        document_uris = list(municipal_contexts.keys())
        
        results = await orchestrator.process_multiple_documents(
            document_uris=document_uris,
            municipal_contexts=municipal_contexts,
            max_concurrent=3
        )
        
        print(f"\\n📊 Batch Processing Results:")
        print(f"   Total documents: {results['total_documents']}")
        print(f"   Successful: {results['successful']}")
        print(f"   Failed: {results['failed']}")
        print(f"   Success rate: {results['success_rate']:.1f}%")
        
        # 4. Model training with processed data
        if results['successful'] > 0:
            print(f"\\n🧠 Training adaptive models...")
            
            # Prepare training samples from processed documents
            training_samples = []
            for doc_response in results['processed_documents']:
                if doc_response.adaptive_scoring:
                    training_sample = {
                        'pdt_id': doc_response.pdt_id,
                        'municipal_context': municipal_contexts[doc_response.package_uri.replace('/package.jsonl', '.pdf')].model_dump(),
                        'scores': doc_response.adaptive_scoring.model_dump(),
                        'quality_metrics': doc_response.quality_metrics.model_dump()
                    }
                    training_samples.append(training_sample)
            
            if len(training_samples) >= 2:  # Minimum samples for training
                training_request = ModelTrainingRequest(
                    training_samples=training_samples,
                    model_types=["dimension", "decalogo", "global"],
                    validation_split=0.3,
                    hyperparameter_config={
                        'learning_rate': 0.001,
                        'batch_size': 16,
                        'epochs': 100,
                        'early_stopping_patience': 10
                    }
                )
                
                try:
                    training_response = client.train_models(training_request)
                    print(f"   Training job started: {training_response.training_job_id}")
                    print(f"   Estimated completion: {training_response.estimated_completion_time}")
                    
                    # Monitor training progress
                    job_id = training_response.training_job_id
                    await monitor_training_progress(client, job_id)
                    
                except Exception as e:
                    print(f"❌ Model training failed: {e}")
        
        # 5. Generate processing report
        await generate_processing_report(results, "processing_report.json")
        
        print(f"\\n🎉 Advanced processing example completed!")


async def monitor_training_progress(client: PDTClient, job_id: str):
    """Monitor model training progress."""
    
    print(f"📈 Monitoring training progress for job {job_id}...")
    
    max_wait_time = 1800  # 30 minutes
    start_time = time.time()
    
    while (time.time() - start_time) < max_wait_time:
        try:
            status = client.get_model_status(job_id)
            
            print(f"   Training progress: {status.get('progress_percentage', 0):.1f}%")
            print(f"   Current metric: {status.get('current_validation_score', 'N/A')}")
            
            if status.get('status') == 'completed':
                print(f"✅ Training completed!")
                print(f"   Final score: {status.get('final_validation_score')}")
                print(f"   Model artifacts: {status.get('model_artifacts_uri')}")
                return
            
            elif status.get('status') == 'failed':
                print(f"❌ Training failed: {status.get('error_message')}")
                return
            
            await asyncio.sleep(30)  # Check every 30 seconds
            
        except Exception as e:
            print(f"⚠️  Error checking training status: {e}")
            await asyncio.sleep(60)  # Wait longer on error
    
    print(f"⏰ Training monitoring timed out after {max_wait_time}s")


async def generate_processing_report(results: Dict[str, Any], output_path: str):
    """Generate detailed processing report."""
    
    report = {
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'summary': {
            'total_documents': results['total_documents'],
            'successful_processing': results['successful'],
            'failed_processing': results['failed'],
            'success_rate_percent': results['success_rate']
        },
        'successful_documents': [],
        'failed_documents': results['failed_documents'],
        'performance_metrics': {
            'average_processing_time': 0,
            'total_pages_processed': 0,
            'average_quality_score': 0
        }
    }
    
    # Calculate performance metrics
    if results['processed_documents']:
        processing_times = []
        total_pages = 0
        quality_scores = []
        
        for doc in results['processed_documents']:
            processing_times.append(doc.processing_metrics.processing_time_seconds)
            total_pages += doc.processing_metrics.pages_processed
            quality_scores.append(doc.quality_metrics.completeness_index)
            
            report['successful_documents'].append({
                'pdt_id': doc.pdt_id,
                'package_uri': doc.package_uri,
                'processing_time_seconds': doc.processing_metrics.processing_time_seconds,
                'pages_processed': doc.processing_metrics.pages_processed,
                'quality_score': doc.quality_metrics.completeness_index,
                'adaptive_scoring_available': doc.adaptive_scoring is not None,
                'recommendations_count': doc.recommendations.summary.total_recommendations if doc.recommendations else 0
            })
        
        report['performance_metrics']['average_processing_time'] = sum(processing_times) / len(processing_times)
        report['performance_metrics']['total_pages_processed'] = total_pages
        report['performance_metrics']['average_quality_score'] = sum(quality_scores) / len(quality_scores)
    
    # Save report
    with open(output_path, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    print(f"📋 Processing report saved to {output_path}")


def load_client_from_config():
    """Load client configuration from file."""
    
    config_path = Path("client_config.json")
    
    if not config_path.exists():
        # Create example config
        example_config = {
            "base_url": "https://your-api-domain.com",
            "auth": {
                "auth_type": "token",
                "token": "your-api-token-here"
            },
            "timeout": 600.0,
            "max_retries": 5,
            "retry_delay": 2.0,
            "debug": False
        }
        
        with open(config_path, 'w') as f:
            json.dump(example_config, f, indent=2)
        
        print(f"📝 Created example config at {config_path}")
        print("   Please update the configuration with your actual values")
        return None
    
    return PDTClient.from_config(str(config_path))


if __name__ == "__main__":
    print("PDT Client Library - Advanced Usage Example")
    print("=" * 60)
    
    # Try to load client from config file
    client = load_client_from_config()
    
    if client:
        asyncio.run(advanced_example())
    else:
        print("\\n⚠️  Please configure the client before running the example")
        print("    Update client_config.json with your API details")