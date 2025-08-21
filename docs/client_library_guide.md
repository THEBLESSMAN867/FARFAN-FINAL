# PDT Client Library Guide

A comprehensive Python client library for the PDT Ingestion Engine API, providing type-safe methods for document processing, model training, and system monitoring.

## Table of Contents

1. [Installation](#installation)
2. [Quick Start](#quick-start)
3. [Authentication](#authentication)
4. [Core Operations](#core-operations)
5. [Advanced Features](#advanced-features)
6. [Error Handling](#error-handling)
7. [Best Practices](#best-practices)
8. [API Reference](#api-reference)

## Installation

### Basic Installation

```bash
pip install pdt-ingestion-engine[client]
```

### Development Installation

```bash
git clone https://github.com/your-org/pdt-ingestion-engine.git
cd pdt-ingestion-engine
pip install -e .[client,dev]
```

### Installation with All Features

```bash
pip install pdt-ingestion-engine[full]
```

## Quick Start

### Basic Document Processing

```python
from pdt_client import PDTClient, AuthConfig
from schemas.api_models import PDTProcessingRequest, OCRConfiguration

# Initialize client
auth_config = AuthConfig(
    auth_type="token",
    token="your-api-token-here"
)

client = PDTClient(
    base_url="https://your-api-domain.com",
    auth=auth_config,
    timeout=300.0
)

# Process document
request = PDTProcessingRequest(
    gcs_uri="gs://your-bucket/document.pdf",
    ocr_config=OCRConfiguration(
        force_ocr=False,
        ocr_language="es"
    ),
    enable_adaptive_scoring=True,
    enable_recommendations=True
)

try:
    response = client.ingest_document(request)
    print(f"Document processed: {response.pdt_id}")
    print(f"Quality score: {response.quality_metrics.completeness_index:.3f}")
    
finally:
    client.close()
```

### Async Processing

```python
import asyncio
from pdt_client import PDTClient, AuthConfig

async def process_document():
    auth_config = AuthConfig(
        auth_type="token",
        token="your-api-token-here"
    )
    
    async with PDTClient(
        base_url="https://your-api-domain.com",
        auth=auth_config
    ) as client:
        
        response = await client.ingest_document_async(request)
        return response

# Run async processing
response = asyncio.run(process_document())
```

## Authentication

The client supports multiple authentication methods:

### Token Authentication

```python
from pdt_client import AuthConfig, TokenAuth

# Using AuthConfig
auth_config = AuthConfig(
    auth_type="token",
    token="your-jwt-token-here"
)

# Using TokenAuth directly
auth = TokenAuth("your-jwt-token-here")

client = PDTClient(base_url="...", auth=auth)
```

### Google Cloud Authentication

```python
from pdt_client import GoogleCloudAuth, AuthConfig

# Using service account file
auth = GoogleCloudAuth(
    service_account_path="/path/to/service-account.json",
    project_id="your-gcp-project",
    scopes=['https://www.googleapis.com/auth/cloud-platform']
)

# Using AuthConfig
auth_config = AuthConfig(
    auth_type="google_cloud",
    service_account_path="/path/to/service-account.json",
    project_id="your-gcp-project"
)

client = PDTClient(base_url="...", auth=auth)
```

### No Authentication

```python
from pdt_client import PDTClient

# For development/testing environments
client = PDTClient(base_url="http://localhost:8000")
```

## Core Operations

### Document Processing

#### Basic Processing

```python
from schemas.api_models import (
    PDTProcessingRequest,
    OCRConfiguration,
    TableExtractionConfig
)

request = PDTProcessingRequest(
    gcs_uri="gs://bucket/document.pdf",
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

response = client.ingest_document(request)
```

#### Advanced Processing with Municipal Context

```python
from schemas.api_models import MunicipalContext, EvaluationQuestion

# Define municipal context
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

# Define custom evaluation questions
evaluation_questions = [
    EvaluationQuestion(
        question_id="DE1_Q1",
        dimension="DE1",
        text="¿El PDT incluye un diagnóstico territorial completo?",
        weight=1.0,
        evaluation_criteria=["Diagnóstico demográfico", "Análisis económico"],
        expected_evidence_types=["tablas", "gráficos", "mapas"]
    )
]

request = PDTProcessingRequest(
    gcs_uri="gs://bucket/advanced_document.pdf",
    municipal_context=municipal_context,
    evaluation_questions=evaluation_questions,
    enable_adaptive_scoring=True,
    enable_recommendations=True
)

response = client.ingest_document(request)

# Access adaptive scoring results
if response.adaptive_scoring:
    print(f"Global score: {response.adaptive_scoring.global_score:.3f}")
    for dim_id, dim_score in response.adaptive_scoring.dimension_scores.items():
        print(f"{dim_id}: {dim_score.weighted_score:.3f}")

# Access recommendations
if response.recommendations:
    print(f"Total recommendations: {response.recommendations.summary.total_recommendations}")
    for rec in response.recommendations.recommendations[:5]:  # Top 5
        print(f"- {rec.title} (Priority: {rec.priority})")
```

### Status Monitoring

```python
# Check processing status
status = client.get_processing_status(response.pdt_id)
print(f"Status: {status.status}")
print(f"Progress: {status.progress_percentage}%")

# System health check
health = client.get_health_check()
print(f"System health: {health['status']}")

# System status
system_status = client.get_system_status()
print(f"Queue length: {system_status.processing_queue_length}")
print(f"Available workers: {system_status.available_workers}")
```

### Batch Processing

```python
from schemas.api_models import BatchProcessingRequest

# Create batch job
batch_request = BatchProcessingRequest(
    job_name="Q4 2024 PDT Analysis",
    document_uris=[
        "gs://bucket/doc1.pdf",
        "gs://bucket/doc2.pdf", 
        "gs://bucket/doc3.pdf"
    ],
    processing_config={
        "enable_adaptive_scoring": True,
        "enable_recommendations": True
    }
)

batch_response = client.create_batch_job(batch_request)
batch_id = batch_response['batch_id']

# Monitor batch progress
while True:
    batch_status = client.get_batch_status(batch_id)
    if batch_status.status == "completed":
        print(f"Batch completed: {batch_status.successful_documents} successful")
        break
    elif batch_status.status == "failed":
        print(f"Batch failed: {batch_status.error_message}")
        break
    
    print(f"Progress: {batch_status.progress_percentage}%")
    time.sleep(30)  # Check every 30 seconds
```

## Advanced Features

### Model Training

```python
from schemas.api_models import ModelTrainingRequest

# Prepare training data
training_samples = [
    {
        'pdt_id': 'pdt_123',
        'municipal_context': {...},
        'scores': {...},
        'quality_metrics': {...}
    },
    # More samples...
]

training_request = ModelTrainingRequest(
    training_samples=training_samples,
    model_types=["dimension", "decalogo", "global"],
    validation_split=0.2,
    hyperparameter_config={
        'learning_rate': 0.001,
        'batch_size': 16,
        'epochs': 100
    }
)

training_response = client.train_models(training_request)
print(f"Training job started: {training_response.training_job_id}")

# Monitor training progress
job_id = training_response.training_job_id
while True:
    status = client.get_model_status(job_id)
    if status['status'] == 'completed':
        print(f"Training completed! Final score: {status['final_validation_score']}")
        break
    print(f"Training progress: {status['progress_percentage']:.1f}%")
    time.sleep(60)
```

### System Monitoring

```python
import time
from datetime import datetime, timedelta

# Collect metrics
end_time = datetime.now()
start_time = end_time - timedelta(hours=24)

metrics = client.get_metrics(
    start_time=start_time.isoformat(),
    end_time=end_time.isoformat()
)

print(f"Documents processed (24h): {metrics.get('documents_processed', 0)}")
print(f"Average processing time: {metrics.get('avg_processing_time', 0):.1f}s")
print(f"Error rate: {metrics.get('error_rate', 0):.2%}")
```

## Error Handling

The client provides comprehensive error handling with specific exception types:

### Exception Types

```python
from pdt_client.exceptions import (
    PDTClientError,        # Base exception
    PDTAPIError,           # API errors (4xx, 5xx)
    PDTValidationError,    # Request validation errors
    PDTTimeoutError,       # Timeout errors
    PDTAuthenticationError,# Auth failures
    PDTNetworkError        # Network failures
)
```

### Error Handling Patterns

```python
try:
    response = client.ingest_document(request)
    
except PDTValidationError as e:
    print(f"Request validation failed: {e.message}")
    for error in e.validation_errors:
        print(f"  - {error['field']}: {error['message']}")
        
except PDTAPIError as e:
    print(f"API error [{e.status_code}]: {e.message}")
    if e.error_code:
        print(f"Error code: {e.error_code}")
        
except PDTTimeoutError as e:
    print(f"Operation timed out: {e.message}")
    
except PDTAuthenticationError as e:
    print(f"Authentication failed: {e.message}")
    # Re-authenticate or refresh token
    
except PDTNetworkError as e:
    print(f"Network error: {e.message}")
    # Implement retry logic
    
except PDTClientError as e:
    print(f"Client error: {e.message}")
    if e.details:
        print(f"Details: {e.details}")
```

### Retry Logic

```python
import time
from pdt_client.exceptions import PDTTimeoutError, PDTAPIError

def process_with_retry(client, request, max_retries=3):
    for attempt in range(max_retries + 1):
        try:
            return client.ingest_document(request)
            
        except PDTTimeoutError:
            if attempt == max_retries:
                raise
            print(f"Timeout on attempt {attempt + 1}, retrying...")
            time.sleep(2 ** attempt)  # Exponential backoff
            
        except PDTAPIError as e:
            if e.status_code >= 500:  # Server errors
                if attempt == max_retries:
                    raise
                print(f"Server error on attempt {attempt + 1}, retrying...")
                time.sleep(2 ** attempt)
            else:  # Client errors, don't retry
                raise
```

## Best Practices

### 1. Connection Management

```python
# Use context managers for automatic cleanup
async with PDTClient(base_url="...", auth=auth) as client:
    response = await client.ingest_document_async(request)

# Or manually manage connections
client = PDTClient(base_url="...", auth=auth)
try:
    response = client.ingest_document(request)
finally:
    client.close()
```

### 2. Configuration Management

```python
# Use configuration files
client = PDTClient.from_config("client_config.json")

# Example config file structure:
{
    "base_url": "https://api.example.com",
    "auth": {
        "auth_type": "token",
        "token": "your-token-here"
    },
    "timeout": 300.0,
    "max_retries": 3,
    "debug": false
}
```

### 3. Async Processing for High Throughput

```python
import asyncio

async def process_multiple_documents(client, requests):
    tasks = [
        client.ingest_document_async(request)
        for request in requests
    ]
    
    # Process with concurrency control
    semaphore = asyncio.Semaphore(5)  # Max 5 concurrent
    
    async def process_with_semaphore(request):
        async with semaphore:
            return await client.ingest_document_async(request)
    
    results = await asyncio.gather(*[
        process_with_semaphore(req) for req in requests
    ], return_exceptions=True)
    
    return results
```

### 4. Production Monitoring

```python
# Implement health checks
def check_api_health(client):
    try:
        health = client.get_health_check()
        return health.get('status') == 'healthy'
    except Exception:
        return False

# Monitor system metrics
def get_system_metrics(client):
    try:
        status = client.get_system_status()
        return {
            'queue_length': status.processing_queue_length,
            'available_workers': status.available_workers,
            'avg_processing_time': status.average_processing_time_seconds
        }
    except Exception as e:
        logger.error(f"Failed to get metrics: {e}")
        return None
```

## API Reference

### PDTClient

Main client class for interacting with the PDT API.

#### Constructor

```python
PDTClient(
    base_url: str,
    auth: Optional[Union[AuthProvider, AuthConfig]] = None,
    timeout: float = 300.0,
    max_retries: int = 3,
    retry_delay: float = 1.0,
    debug: bool = False
)
```

#### Document Processing Methods

- `ingest_document(request: PDTProcessingRequest) -> PDTProcessingResponse`
- `ingest_document_async(request: PDTProcessingRequest) -> PDTProcessingResponse`
- `reprocess_document(request: PDTProcessingRequest) -> PDTProcessingResponse`
- `get_processing_status(pdt_id: str) -> ProcessingStatus`

#### Batch Processing Methods

- `create_batch_job(request: BatchProcessingRequest) -> Dict[str, Any]`
- `get_batch_status(batch_id: str) -> BatchProcessingStatus`
- `cancel_batch_job(batch_id: str) -> Dict[str, Any]`

#### Model Training Methods

- `train_models(request: ModelTrainingRequest) -> ModelTrainingResponse`
- `get_model_status(model_id: str) -> Dict[str, Any]`

#### System Monitoring Methods

- `get_system_status() -> SystemStatusResponse`
- `get_health_check() -> Dict[str, Any]`
- `get_metrics(start_time: Optional[str], end_time: Optional[str]) -> Dict[str, Any]`

### Authentication Classes

#### AuthConfig

```python
@dataclass
class AuthConfig:
    auth_type: str
    token: Optional[str] = None
    service_account_path: Optional[str] = None
    project_id: Optional[str] = None
    scopes: Optional[list] = None
```

#### TokenAuth

```python
class TokenAuth(AuthProvider):
    def __init__(self, token: str)
    def get_headers(self) -> Dict[str, str]
    def refresh_if_needed(self) -> None
```

#### GoogleCloudAuth

```python
class GoogleCloudAuth(AuthProvider):
    def __init__(
        self,
        service_account_path: Optional[str] = None,
        project_id: Optional[str] = None,
        scopes: Optional[list] = None
    )
    def get_headers(self) -> Dict[str, str]
    def refresh_if_needed(self) -> None
```

### Exception Classes

All exceptions inherit from `PDTClientError` and include:
- `message`: Error message
- `details`: Additional error details (optional)

#### PDTAPIError
- `status_code`: HTTP status code
- `error_code`: API-specific error code (optional)

#### PDTValidationError
- `validation_errors`: List of validation error details

## Examples

See the `examples/` directory for comprehensive usage examples:

- `client_usage_basic.py` - Basic operations and error handling
- `client_usage_advanced.py` - Advanced features and orchestration
- `client_batch_processing.py` - Large-scale batch processing
- `client_monitoring.py` - System monitoring and alerting

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:
- GitHub Issues: [Project Issues](https://github.com/your-org/pdt-ingestion-engine/issues)
- Documentation: [Full Documentation](https://docs.example.com)
- API Reference: [API Docs](https://api.example.com/docs)