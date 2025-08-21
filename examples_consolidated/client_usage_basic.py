#!/usr/bin/env python3
"""
Basic usage example for the PDT Client Library.

This example demonstrates the fundamental operations:
- Document processing
- Status checking
- Error handling
"""

import asyncio
from datetime import datetime

from pdt_client import PDTClient, AuthConfig, PDTClientError
from farfan.schemas.api_models import (
    PDTProcessingRequest,
    OCRConfiguration, 
    TableExtractionConfig,
    MunicipalContext
)


def main():
    """Basic synchronous client usage example."""
    
    # Initialize client with token authentication
    auth_config = AuthConfig(
        auth_type="token",
        token="your-api-token-here"  # Replace with actual token
    )
    
    client = PDTClient(
        base_url="http://localhost:8000",  # Replace with actual API URL
        auth=auth_config,
        timeout=300.0,
        debug=True
    )
    
    try:
        # 1. Basic document processing
        print("🚀 Starting basic document processing...")
        
        request = PDTProcessingRequest(
            gcs_uri="gs://your-bucket/sample_pdt.pdf",  # Replace with actual GCS URI
            ocr_config=OCRConfiguration(
                force_ocr=False,
                ocr_language="es",
                ocr_confidence_threshold=0.8
            ),
            table_config=TableExtractionConfig(
                force_tables=True,
                extraction_method="auto",
                quality_threshold=0.7
            ),
            enable_adaptive_scoring=True,
            enable_recommendations=True
        )
        
        # Process document
        response = client.ingest_document(request)
        
        print(f"✅ Document processed successfully!")
        print(f"   PDT ID: {response.pdt_id}")
        print(f"   Package URI: {response.package_uri}")
        print(f"   Processing time: {response.processing_metrics.processing_time_seconds:.2f}s")
        print(f"   Pages processed: {response.processing_metrics.pages_processed}")
        print(f"   Quality score: {response.quality_metrics.completeness_index:.2f}")
        
        # 2. Check processing status
        print("\\n📊 Checking processing status...")
        status = client.get_processing_status(response.pdt_id)
        print(f"   Status: {status.status}")
        print(f"   Progress: {status.progress_percentage}%")
        
        # 3. Get system health
        print("\\n🏥 Checking system health...")
        health = client.get_health_check()
        print(f"   System status: {health.get('status', 'Unknown')}")
        
    except PDTClientError as e:
        print(f"❌ Client error: {e.message}")
        if hasattr(e, 'details') and e.details:
            print(f"   Details: {e.details}")
            
    except Exception as e:
        print(f"💥 Unexpected error: {e}")
        
    finally:
        # Always close the client
        client.close()
        print("\\n🔒 Client closed")


async def async_main():
    """Async client usage example."""
    
    print("🌟 Running async example...")
    
    auth_config = AuthConfig(
        auth_type="token",
        token="your-api-token-here"
    )
    
    async with PDTClient(
        base_url="http://localhost:8000",
        auth=auth_config,
        timeout=300.0
    ) as client:
        
        # Enhanced processing with municipal context
        municipal_context = MunicipalContext(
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
        )
        
        request = PDTProcessingRequest(
            gcs_uri="gs://your-bucket/advanced_pdt.pdf",
            municipal_context=municipal_context,
            enable_adaptive_scoring=True,
            enable_recommendations=True
        )
        
        try:
            response = await client.ingest_document_async(request)
            
            print(f"✅ Async processing completed!")
            print(f"   PDT ID: {response.pdt_id}")
            
            # Check if adaptive scoring was successful
            if response.adaptive_scoring:
                print(f"   Global score: {response.adaptive_scoring.global_score:.3f}")
                print(f"   Dimensions analyzed: {len(response.adaptive_scoring.dimension_scores)}")
            
            # Check recommendations
            if response.recommendations:
                total_recs = response.recommendations.summary.total_recommendations
                print(f"   Recommendations generated: {total_recs}")
                
                # Show high priority recommendations
                high_priority = [
                    rec for rec in response.recommendations.recommendations 
                    if rec.priority == "high"
                ]
                print(f"   High priority recommendations: {len(high_priority)}")
                
                for rec in high_priority[:3]:  # Show first 3
                    print(f"   - {rec.title[:60]}...")
            
        except PDTClientError as e:
            print(f"❌ Async processing failed: {e.message}")


if __name__ == "__main__":
    print("PDT Client Library - Basic Usage Example")
    print("=" * 50)
    
    # Run synchronous example
    main()
    
    print("\\n" + "=" * 50)
    
    # Run async example  
    asyncio.run(async_main())
    
    print("\\n🎉 Examples completed!")