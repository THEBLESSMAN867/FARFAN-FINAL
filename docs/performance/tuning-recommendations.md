# Performance Tuning Recommendations

This document provides comprehensive guidance for optimizing the PDT ingestion engine performance, including system tuning, resource optimization, and configuration recommendations.

## System Architecture Optimization

### 1. Concurrent Processing Configuration

#### PDF Processing Parallelism

```python
# config/settings.py
PROCESSING_CONFIG = {
    # Optimize based on CPU cores and I/O capacity
    'max_pages_parallel': min(multiprocessing.cpu_count() * 2, 16),
    'max_ocr_concurrent': min(multiprocessing.cpu_count(), 8),
    'pdf_reader_threads': 4,
    'table_extraction_threads': 2
}
```

**Recommendations**:
- **CPU-bound operations**: Set workers = CPU cores
- **I/O-bound operations**: Set workers = CPU cores × 2-4  
- **Memory-intensive operations**: Limit based on available RAM
- **Mixed workloads**: Use separate thread pools

#### Async Operation Optimization

```python
# Optimize asyncio settings for high concurrency
import asyncio

# Increase default limits
asyncio.set_event_loop_policy(asyncio.DefaultEventLoopPolicy())
loop = asyncio.new_event_loop()
loop.set_default_executor(
    ThreadPoolExecutor(max_workers=32)
)

# Configure connection pools
HTTPX_LIMITS = httpx.Limits(
    max_keepalive_connections=100,
    max_connections=200,
    keepalive_expiry=30
)
```

### 2. Memory Management Optimization

#### Garbage Collection Tuning

```python
import gc

# Optimize GC thresholds for document processing workloads
gc.set_threshold(700, 10, 10)  # More aggressive collection

# Force GC after large operations
def process_with_gc_management(func):
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        gc.collect()  # Force collection after processing
        return result
    return wrapper
```

#### Memory Pool Configuration

```python
# Use object pools for frequently created objects
from multiprocessing import Pool
import psutil

# Size pools based on available memory
available_memory_gb = psutil.virtual_memory().available / (1024**3)

MEMORY_CONFIG = {
    'object_pool_size': min(int(available_memory_gb * 100), 1000),
    'buffer_size': min(int(available_memory_gb * 10), 100) * 1024 * 1024,  # MB
    'max_document_size': min(int(available_memory_gb * 500), 2000) * 1024 * 1024  # MB
}
```

### 3. I/O Performance Optimization

#### Google Cloud Storage Optimization

```python
from google.cloud import storage

# Optimize GCS client configuration
storage_client = storage.Client()
bucket = storage_client.bucket(bucket_name)

# Enable parallel composite uploads for large files
blob.chunk_size = 256 * 1024 * 1024  # 256MB chunks
blob.upload_from_filename(
    filename,
    num_retries=3,
    timeout=300
)

# Use batch operations for metadata
batch = storage_client.batch()
# Add multiple operations to batch
batch.commit()
```

#### Local Disk I/O Optimization

```python
import tempfile
import os

# Configure optimal temp directory
TEMP_CONFIG = {
    'temp_dir': '/tmp/pdt_processing',  # Use fastest available storage
    'cleanup_interval': 300,  # 5 minutes
    'max_temp_size_gb': 10,
    'use_memory_temp': True if available_memory_gb > 8 else False
}

# Use memory-mapped files for large documents
import mmap

def process_large_file(file_path):
    with open(file_path, 'rb') as f:
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
            # Process memory-mapped file
            return process_data(mm)
```

## Component-Specific Optimizations

### 1. PDF Reader Optimization

#### PyMuPDF Configuration

```python
import fitz  # PyMuPDF

# Optimize PDF processing settings
fitz.TOOLS.mupdf_display_errors(False)  # Suppress non-critical errors

def optimized_pdf_reader(pdf_path):
    doc = fitz.open(pdf_path)
    
    # Configure for performance
    doc.set_metadata({})  # Skip metadata processing if not needed
    
    for page_num in range(doc.page_count):
        page = doc[page_num]
        
        # Optimize text extraction
        text = page.get_text("text", flags=fitz.TEXT_PRESERVE_WHITESPACE)
        
        # Optimize image extraction only when needed
        if needs_images(page):
            images = page.get_images()
        
        yield {
            'page_num': page_num,
            'text': text,
            'images': images if needs_images(page) else None
        }
    
    doc.close()
```

#### pdfplumber Optimization

```python
import pdfplumber

# Configure pdfplumber for better performance
PDF_CONFIG = {
    'laparams': {
        'char_margin': 2.0,
        'line_margin': 0.5,
        'word_margin': 0.1
    },
    'password': '',
    'caching': True,
    'check_extractable': True
}

def extract_tables_optimized(pdf_path):
    with pdfplumber.open(pdf_path, **PDF_CONFIG) as pdf:
        for page in pdf.pages:
            # Only extract tables from pages likely to contain them
            if likely_has_tables(page):
                tables = page.extract_tables()
                yield tables
```

### 2. OCR Service Optimization

#### Tesseract Configuration

```python
import pytesseract
from PIL import Image

# Optimize Tesseract settings for speed vs accuracy
TESSERACT_CONFIG = {
    'fast': r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz ',
    'balanced': r'--oem 3 --psm 6',
    'accurate': r'--oem 1 --psm 6'
}

def ocr_with_preprocessing(image, config='balanced'):
    # Optimize image before OCR
    if image.mode != 'L':
        image = image.convert('L')  # Convert to grayscale
    
    # Resize if too large (OCR performance degrades with very large images)
    max_dimension = 3000
    if max(image.size) > max_dimension:
        ratio = max_dimension / max(image.size)
        new_size = tuple(int(dim * ratio) for dim in image.size)
        image = image.resize(new_size, Image.Resampling.LANCZOS)
    
    return pytesseract.image_to_string(image, config=TESSERACT_CONFIG[config])
```

#### OCR Batch Processing

```python
import concurrent.futures
from functools import partial

def batch_ocr_processing(images, max_workers=4):
    """Process multiple images in parallel with optimal batching"""
    
    def process_batch(image_batch):
        results = []
        for image in image_batch:
            result = ocr_with_preprocessing(image)
            results.append(result)
        return results
    
    # Create optimal batch sizes (balance memory vs parallelism)
    batch_size = max(1, len(images) // (max_workers * 2))
    batches = [images[i:i+batch_size] for i in range(0, len(images), batch_size)]
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        batch_results = list(executor.map(process_batch, batches))
    
    # Flatten results
    return [item for batch in batch_results for item in batch]
```

### 3. Table Extraction Optimization

#### Camelot Optimization

```python
import camelot

# Optimize Camelot settings for different document types
CAMELOT_CONFIG = {
    'lattice': {
        'table_regions': None,  # Auto-detect
        'process_background': False,  # Skip background processing
        'line_scale': 15,
        'copy_text': None,
        'shift_text': [''],
        'split_text': False,
        'strip_text': '\n'
    },
    'stream': {
        'table_regions': None,
        'columns': None,
        'edge_tol': 50,
        'row_tol': 2,
        'column_tol': 0
    }
}

def extract_tables_optimized(pdf_path, method='lattice'):
    try:
        tables = camelot.read_pdf(
            pdf_path, 
            flavor=method,
            **CAMELOT_CONFIG[method]
        )
        return [table.df for table in tables if table.accuracy > 50]
    except Exception:
        # Fallback to alternative method
        if method == 'lattice':
            return extract_tables_optimized(pdf_path, 'stream')
        return []
```

#### Tabula Optimization

```python
import tabula

def tabula_extract_optimized(pdf_path):
    """Optimized tabula extraction with error handling"""
    try:
        # Use multiple strategies
        strategies = [
            {'stream': True, 'guess': True},
            {'lattice': True, 'guess': True},
            {'stream': True, 'multiple_tables': True}
        ]
        
        for strategy in strategies:
            try:
                tables = tabula.read_pdf(pdf_path, pages='all', **strategy)
                if tables and len(tables) > 0:
                    return [df for df in tables if not df.empty]
            except Exception:
                continue
        
        return []
    except Exception:
        return []
```

## Infrastructure Optimization

### 1. Container Configuration

#### Docker Optimization

```dockerfile
# Optimized Dockerfile
FROM python:3.11-slim

# Install system dependencies efficiently
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-spa \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

# Optimize Python settings
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONHASHSEED=random

# Configure memory settings
ENV MALLOC_MMAP_THRESHOLD_=65536
ENV MALLOC_TRIM_THRESHOLD_=131072
ENV MALLOC_TOP_PAD_=131072

# Set optimal worker processes
ENV WEB_CONCURRENCY=4
ENV MAX_WORKERS=8

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

#### Kubernetes Resource Configuration

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: pdt-ingestion-engine
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: pdt-engine
        image: pdt-ingestion:latest
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        env:
        - name: MAX_WORKERS
          value: "8"
        - name: WORKER_CONNECTIONS
          value: "1000"
        # Optimize JVM if using Java components
        - name: JAVA_OPTS
          value: "-Xms512m -Xmx2g -XX:+UseG1GC"
```

### 2. Database Optimization

#### BigQuery Optimization

```python
from google.cloud import bigquery

# Optimize BigQuery operations
client = bigquery.Client()

# Use batch inserts for better performance
def batch_insert_metadata(rows, table_id):
    table = client.get_table(table_id)
    
    # Configure batch insert
    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_APPEND",
        ignore_unknown_values=True,
        max_bad_records=10
    )
    
    # Insert in optimal batch sizes
    batch_size = 1000
    for i in range(0, len(rows), batch_size):
        batch = rows[i:i+batch_size]
        job = client.load_table_from_json(batch, table, job_config=job_config)
        job.result()  # Wait for completion
```

#### Connection Pool Optimization

```python
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

# Configure connection pooling
engine = create_engine(
    database_url,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=30,
    pool_pre_ping=True,
    pool_recycle=300
)
```

### 3. Monitoring and Metrics

#### Performance Metrics Collection

```python
import time
from functools import wraps
from prometheus_client import Counter, Histogram, Gauge

# Define metrics
REQUEST_COUNT = Counter('pdt_requests_total', 'Total requests', ['endpoint', 'status'])
REQUEST_LATENCY = Histogram('pdt_request_duration_seconds', 'Request latency')
MEMORY_USAGE = Gauge('pdt_memory_usage_bytes', 'Memory usage')

def monitor_performance(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            REQUEST_COUNT.labels(endpoint=func.__name__, status='success').inc()
            return result
        except Exception as e:
            REQUEST_COUNT.labels(endpoint=func.__name__, status='error').inc()
            raise
        finally:
            REQUEST_LATENCY.observe(time.time() - start_time)
            MEMORY_USAGE.set(psutil.Process().memory_info().rss)
    return wrapper
```

## Configuration Tuning

### 1. Environment-Specific Settings

#### Development Environment

```python
# config/development.py
PERFORMANCE_CONFIG = {
    'max_pages_parallel': 2,
    'max_ocr_concurrent': 1,
    'timeout_per_page': 30,
    'total_timeout': 300,
    'enable_profiling': True,
    'cache_results': True,
    'log_level': 'DEBUG'
}
```

#### Production Environment

```python
# config/production.py  
PERFORMANCE_CONFIG = {
    'max_pages_parallel': 16,
    'max_ocr_concurrent': 8,
    'timeout_per_page': 60,
    'total_timeout': 1800,
    'enable_profiling': False,
    'cache_results': True,
    'log_level': 'INFO',
    'connection_pool_size': 50,
    'worker_threads': 32
}
```

### 2. Load-Based Configuration

#### Auto-Scaling Configuration

```python
import psutil
import asyncio

class AdaptiveConfigManager:
    def __init__(self):
        self.base_config = PERFORMANCE_CONFIG.copy()
        self.current_load = 0
        
    def adjust_for_load(self):
        cpu_percent = psutil.cpu_percent(interval=1)
        memory_percent = psutil.virtual_memory().percent
        
        # Adjust parallelism based on resource usage
        if cpu_percent > 80:
            self.scale_down_cpu_operations()
        elif cpu_percent < 40:
            self.scale_up_cpu_operations()
            
        if memory_percent > 85:
            self.reduce_memory_usage()
            
    def scale_down_cpu_operations(self):
        self.base_config['max_pages_parallel'] = max(1, self.base_config['max_pages_parallel'] - 2)
        self.base_config['max_ocr_concurrent'] = max(1, self.base_config['max_ocr_concurrent'] - 1)
        
    def scale_up_cpu_operations(self):
        max_cores = psutil.cpu_count()
        self.base_config['max_pages_parallel'] = min(max_cores * 2, self.base_config['max_pages_parallel'] + 2)
        self.base_config['max_ocr_concurrent'] = min(max_cores, self.base_config['max_ocr_concurrent'] + 1)
```

## Performance Monitoring and Alerting

### 1. Key Performance Indicators (KPIs)

```python
# Define performance KPIs to monitor
PERFORMANCE_KPIS = {
    'api_response_time_p95': 2.0,  # seconds
    'document_processing_rate': 20,  # documents/hour
    'ocr_processing_rate': 2,  # images/second
    'memory_usage_limit': 2048,  # MB
    'cpu_usage_limit': 80,  # percentage
    'error_rate_limit': 5,  # percentage
}

async def check_performance_kpis():
    """Monitor and alert on KPI violations"""
    current_metrics = await collect_current_metrics()
    
    for kpi, limit in PERFORMANCE_KPIS.items():
        current_value = current_metrics.get(kpi, 0)
        if current_value > limit:
            await send_alert(f"KPI violation: {kpi} = {current_value} (limit: {limit})")
```

### 2. Performance Dashboard

```python
# Grafana dashboard configuration
DASHBOARD_CONFIG = {
    'panels': [
        {
            'title': 'API Response Time',
            'query': 'rate(pdt_request_duration_seconds[5m])',
            'threshold': 2.0
        },
        {
            'title': 'Document Processing Rate',
            'query': 'rate(pdt_documents_processed_total[1h])',
            'threshold': 20
        },
        {
            'title': 'Memory Usage',
            'query': 'pdt_memory_usage_bytes / 1024 / 1024',
            'threshold': 2048
        }
    ]
}
```

## Optimization Checklist

### Pre-Deployment Optimization

- [ ] **Profiling Complete**: Run performance profiler on critical paths
- [ ] **Load Testing**: Validate SLOs under expected load
- [ ] **Memory Analysis**: Check for memory leaks in long-running operations
- [ ] **Configuration Review**: Verify environment-specific settings
- [ ] **Dependency Updates**: Ensure latest performance-optimized versions

### Runtime Optimization

- [ ] **Connection Pooling**: Configure optimal pool sizes
- [ ] **Caching Strategy**: Implement appropriate caching layers
- [ ] **Async Operations**: Maximize concurrent processing
- [ ] **Resource Monitoring**: Set up real-time performance monitoring
- [ ] **Auto-scaling**: Configure horizontal and vertical scaling

### Continuous Optimization

- [ ] **Performance Regression Testing**: Automated performance tests in CI/CD
- [ ] **Capacity Planning**: Regular review of resource requirements  
- [ ] **SLO Monitoring**: Continuous tracking of service level objectives
- [ ] **Optimization Opportunities**: Regular identification and implementation
- [ ] **Performance Culture**: Team training and performance awareness

## Troubleshooting Performance Issues

### Common Performance Problems

1. **Slow API Response Times**
   ```bash
   # Diagnose with profiling
   python -m cProfile -o profile.stats main.py
   # Analyze with snakeviz
   snakeviz profile.stats
   ```

2. **High Memory Usage**
   ```python
   import tracemalloc
   tracemalloc.start()
   # ... run problematic code ...
   snapshot = tracemalloc.take_snapshot()
   top_stats = snapshot.statistics('lineno')
   print("Top 10 memory consumers:")
   for stat in top_stats[:10]:
       print(stat)
   ```

3. **CPU Bottlenecks**
   ```bash
   # Monitor CPU usage by process
   htop
   # Profile CPU usage
   py-spy top --pid $PID
   ```

This comprehensive tuning guide provides the foundation for optimal system performance while maintaining operational flexibility and monitoring capabilities.