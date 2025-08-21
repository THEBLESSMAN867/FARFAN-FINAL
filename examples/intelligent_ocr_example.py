#!/usr/bin/env python3
"""
Example usage of Intelligent OCR Decision System with Cloud Caching

This example demonstrates how to use the new intelligent OCR system that:
1. Evaluates document characteristics to determine if OCR is cost-effective
2. Caches OCR results in cloud storage using document hashes
3. Provides configurable cost thresholds and cache expiration policies

Prerequisites:
- Google Cloud Project with Vision API and Storage API enabled
- Service account with appropriate permissions
- Environment variables set for GCP authentication
"""

import os
import sys
import tempfile
from pathlib import Path
from PIL import Image
import numpy as np

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_consolidated.settings import get_settings
from farfan.core.ingestion_engine import IntelligentOCRProcessor, IntelligentOCRDecisionSystem, CloudOCRCache
from ingestion_engine.pdf_reader import PDFPageIterator


def create_sample_document():
    """Create a sample PDF-like document for testing."""
    # Create a sample image that simulates a PDF page
    img_array = np.random.randint(0, 255, (800, 600, 3), dtype=np.uint8)
    
    # Add some text-like patterns
    img_array[100:150, 100:500] = 255  # White rectangle (simulates text area)
    img_array[200:250, 100:500] = 255
    img_array[300:350, 100:500] = 255
    
    return Image.fromarray(img_array)


def demonstrate_cost_evaluation():
    """Demonstrate the cost evaluation system."""
    print("=== OCR Cost Evaluation Demo ===\n")
    
    settings = get_settings()
    decision_system = IntelligentOCRDecisionSystem(settings)
    
    # Create sample images
    sample_images = [create_sample_document() for _ in range(3)]
    
    # Create a temporary file to simulate document
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
        temp_file.write(b"dummy pdf content")
        temp_file_path = temp_file.name
    
    try:
        # Evaluate document characteristics
        print("Evaluating document characteristics...")
        characteristics = decision_system.evaluate_document(temp_file_path, sample_images)
        
        print(f"File size: {characteristics.file_size_mb:.2f} MB")
        print(f"Page count: {characteristics.page_count}")
        print(f"Average text density: {characteristics.avg_text_density:.3f}")
        print(f"Image complexity score: {characteristics.image_complexity_score:.3f}")
        print(f"Has tables: {characteristics.has_tables}")
        print(f"Has images: {characteristics.has_images}")
        print(f"Estimated processing time: {characteristics.estimated_processing_time:.1f} minutes")
        
        # Make OCR decision
        print("\nMaking OCR decision...")
        decision = decision_system.make_ocr_decision(characteristics)
        
        print(f"Should process: {decision.should_process}")
        print(f"Estimated cost: ${decision.estimated_cost:.4f}")
        print(f"Confidence: {decision.confidence:.2f}")
        print(f"Decision reasons:")
        for reason in decision.decision_reasons:
            print(f"  - {reason}")
        
        if decision.alternative_suggestions:
            print("Alternative suggestions:")
            for suggestion in decision.alternative_suggestions:
                print(f"  - {suggestion}")
        
    finally:
        os.unlink(temp_file_path)


def demonstrate_cache_system():
    """Demonstrate the cloud caching system."""
    print("\n=== OCR Cache System Demo ===\n")
    
    settings = get_settings()
    
    # Override cache settings for demo
    settings.ocr.enable_cache = True
    settings.ocr.cache_expiration_days = 30
    
    cache = CloudOCRCache(settings)
    
    # Create a temporary file for hashing
    with tempfile.NamedTemporaryFile(mode='w', suffix='.pdf', delete=False) as temp_file:
        temp_file.write("Sample document content for cache demo")
        temp_file_path = temp_file.name
    
    try:
        # Generate document hash
        document_hash = cache.generate_document_hash(temp_file_path)
        print(f"Generated document hash: {document_hash[:16]}...")
        
        # Generate cache key
        cache_key = cache.get_cache_key(document_hash)
        print(f"Cache key: {cache_key}")
        
        # Simulate checking for cached results
        print("\nChecking for cached results...")
        cached_results = cache.get_cached_results(document_hash)
        
        if cached_results:
            print("Found cached results!")
            print(f"Cache timestamp: {cached_results.timestamp}")
            print(f"OCR results: {list(cached_results.ocr_results.keys())}")
        else:
            print("No cached results found.")
            
            # Simulate storing results
            sample_ocr_results = {
                "1": "Page 1 OCR text content",
                "2": "Page 2 OCR text content",
                "3": "Page 3 OCR text content"
            }
            
            sample_metadata = {
                "provider": "google_vision",
                "processing_time": 2.5,
                "confidence": 0.95,
                "pages_processed": 3
            }
            
            print("Storing sample OCR results in cache...")
            success = cache.store_cache_entry(document_hash, sample_ocr_results, sample_metadata)
            
            if success:
                print("✓ Successfully stored cache entry")
            else:
                print("✗ Failed to store cache entry (may require GCS setup)")
        
    finally:
        os.unlink(temp_file_path)


def demonstrate_intelligent_processor():
    """Demonstrate the complete intelligent OCR processor."""
    print("\n=== Intelligent OCR Processor Demo ===\n")
    
    settings = get_settings()
    
    # Configure settings for demo
    settings.ocr.enable_cost_evaluation = True
    settings.ocr.max_file_size_mb = 50.0
    settings.ocr.max_page_count = 100
    settings.ocr.max_cost_threshold = 5.0
    settings.ocr.cloud_ocr_provider = "local_tesseract"  # Use local for demo
    
    processor = IntelligentOCRProcessor(settings)
    
    # Create sample document images
    sample_images = [create_sample_document() for _ in range(5)]
    
    # Create temporary document file
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
        # Write some content to make it a reasonable size
        temp_file.write(b"dummy pdf content " * 1000)
        temp_file_path = temp_file.name
    
    try:
        print("Processing document with intelligent OCR...")
        print(f"Document: {temp_file_path}")
        print(f"Pages: {len(sample_images)}")
        
        # Process with intelligent decision making
        result = processor.process_document(
            temp_file_path, 
            sample_images,
            additional_context={'demo': True, 'source': 'example_script'}
        )
        
        print(f"\nProcessing result:")
        print(f"Success: {result['success']}")
        print(f"Cached: {result.get('cached', False)}")
        
        if result['success']:
            if result.get('ocr_results'):
                print(f"OCR results for {len(result['ocr_results'])} pages")
                for page_num, text in result['ocr_results'].items():
                    preview = text[:100] + "..." if len(text) > 100 else text
                    print(f"  Page {page_num}: {preview}")
            
            if result.get('processing_metadata'):
                metadata = result['processing_metadata']
                print(f"\nProcessing metadata:")
                print(f"  Provider: {metadata.get('actual_provider', 'unknown')}")
                print(f"  Processing time: {metadata.get('processing_time', 0):.2f} minutes")
                print(f"  Pages processed: {metadata.get('total_pages_processed', 0)}")
                if 'characteristics' in metadata:
                    chars = metadata['characteristics']
                    print(f"  File size: {chars['file_size_mb']:.2f} MB")
                    print(f"  Text density: {chars['avg_text_density']:.3f}")
        else:
            print(f"Processing failed or skipped: {result.get('message', 'Unknown reason')}")
            if result.get('decision'):
                decision = result['decision']
                print(f"Decision reasons: {decision.get('decision_reasons', [])}")
        
    finally:
        os.unlink(temp_file_path)


def demonstrate_pdf_integration():
    """Demonstrate integration with PDF reader."""
    print("\n=== PDF Reader Integration Demo ===\n")
    
    # This would require an actual PDF file
    print("PDF integration demo requires an actual PDF file.")
    print("Example usage with real PDF:")
    print("""
    from ingestion_engine.pdf_reader import PDFPageIterator
    
    with PDFPageIterator('document.pdf', enable_intelligent_ocr=True) as pdf_reader:
        # Process full document with intelligent OCR
        ocr_result = pdf_reader.process_full_document_with_ocr()
        
        if ocr_result['success']:
            print("Document processed successfully")
            if ocr_result.get('cached'):
                print("Used cached results")
            else:
                print("Performed new OCR processing")
        
        # Or process page by page
        for page in pdf_reader:
            print(f"Page {page.page_num}: {len(page.text)} characters")
    """)


def main():
    """Main demonstration function."""
    print("Intelligent OCR Decision System Demo")
    print("===================================\n")
    
    # Check if we have basic dependencies
    try:
        from config_consolidated.settings import get_settings
        settings = get_settings()
        print(f"Current OCR settings:")
        print(f"  Max file size: {settings.ocr.max_file_size_mb} MB")
        print(f"  Max pages: {settings.ocr.max_page_count}")
        print(f"  Cost per page: ${settings.ocr.cost_per_page}")
        print(f"  Max cost threshold: ${settings.ocr.max_cost_threshold}")
        print(f"  Cache enabled: {settings.ocr.enable_cache}")
        print(f"  Cache bucket: {settings.ocr.cache_bucket}")
        print(f"  Cloud provider: {settings.ocr.cloud_ocr_provider}")
        print()
        
    except ImportError as e:
        print(f"Error importing settings: {e}")
        print("Make sure you've installed all requirements: pip install -r requirements.txt")
        return 1
    
    try:
        # Run demonstrations
        demonstrate_cost_evaluation()
        demonstrate_cache_system()
        demonstrate_intelligent_processor()
        demonstrate_pdf_integration()
        
        print("\n=== Demo Complete ===")
        print("Key features demonstrated:")
        print("✓ Document characteristic evaluation")
        print("✓ Cost-based OCR decision making")
        print("✓ Cloud storage caching with document hashes")
        print("✓ Configurable thresholds and policies")
        print("✓ Integration with PDF processing pipeline")
        
        return 0
        
    except Exception as e:
        print(f"\nError during demonstration: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())