# API Reference - F.A.R.F.A.N 1.0

<div align="center">

[![API Version](https://img.shields.io/badge/API-v1.2.0-blue.svg)](#api-versioning)
[![OpenAPI](https://img.shields.io/badge/OpenAPI-3.0.3-green.svg)](#openapi-specification)
[![Authentication](https://img.shields.io/badge/auth-JWT_OAuth2-orange.svg)](#authentication)

*Comprehensive API documentation for technical interfaces and integration points*

</div>

## 🎯 API Overview

The F.A.R.F.A.N API provides comprehensive access to document processing, adaptive scoring, and recommendation services. Built with FastAPI, it offers automatic OpenAPI documentation, type validation, and async support for high-performance integrations.

### 🔑 Key Features

- **RESTful Design**: Standard HTTP methods with clear resource hierarchy
- **OpenAPI 3.0**: Complete specification with interactive documentation
- **Type Safety**: Pydantic models with comprehensive validation
- **Async Support**: High-performance async/await endpoints
- **Comprehensive Error Handling**: Detailed error responses with troubleshooting guidance
- **Rate Limiting**: Configurable rate limits with burst allowance
- **Monitoring Integration**: Built-in metrics and distributed tracing

## 🌐 Base URLs & Endpoints

| Environment | Base URL | Documentation | Status |
|-------------|----------|---------------|--------|
| **Production** | `https://api.farfan.gov.co` | `/docs` | 🟢 Live |
| **Staging** | `https://staging-api.farfan.gov.co` | `/docs` | 🟡 Testing |
| **Development** | `http://localhost:8000` | `/docs` | 🔵 Local |

### API Versioning Strategy

```mermaid
graph LR
    A[Client Request] --> B{Version Header}
    B -->|v1| C[API v1.x]
    B -->|v2| D[API v2.x] 
    B -->|None| E[Latest Stable]
    
    C --> F[Response v1]
    D --> G[Response v2]
    E --> G
```

**Version Headers:**
```http
Accept: application/json
API-Version: v1
```

## 🔐 Authentication

### JWT Token Authentication

**Authentication Flow:**
```mermaid
sequenceDiagram
    participant Client
    participant Auth API
    participant Resource API
    
    Client->>Auth API: POST /auth/login {credentials}
    Auth API->>Client: JWT Token + Refresh Token
    Client->>Resource API: GET /api/v1/documents {Authorization: Bearer JWT}
    Resource API->>Resource API: Validate JWT
    Resource API->>Client: Protected Resource Data
```

#### Obtaining Access Token

```http
POST /auth/login
Content-Type: application/json

{
  "username": "user@example.com",
  "password": "secure_password"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IlJlZnJlc2gifQ...",
  "token_type": "bearer",
  "expires_in": 3600,
  "scope": "documents:read documents:write scoring:read"
}
```

#### Using Access Token

```http
GET /api/v1/documents
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Accept: application/json
API-Version: v1
```

### OAuth2 Integration

**Supported Flows:**
- Authorization Code Flow (recommended for web applications)
- Client Credentials Flow (for service-to-service communication)
- PKCE Extension (for mobile and SPA applications)

#### OAuth2 Configuration

```python
# OAuth2 client configuration
from authlib.integrations.requests_client import OAuth2Session

client = OAuth2Session(
    client_id='your_client_id',
    redirect_uri='https://your-app.com/callback',
    scope='documents:read documents:write'
)

# Authorization URL
authorization_url, state = client.create_authorization_url(
    'https://api.farfan.gov.co/auth/authorize'
)

# Token exchange
token = client.fetch_token(
    'https://api.farfan.gov.co/auth/token',
    authorization_response='https://your-app.com/callback?code=...'
)
```

## 📋 Core API Endpoints

### Document Processing API

#### Process Document

**Endpoint:** `POST /api/v1/documents/process`

**Description:** Submit a PDT document for comprehensive processing including OCR, structure parsing, adaptive scoring, and recommendation generation.

```http
POST /api/v1/documents/process
Content-Type: application/json
Authorization: Bearer {token}

{
  "gcs_uri": "gs://your-bucket/document.pdf",
  "municipal_context": {
    "municipality_code": "05001",
    "municipality_name": "Medellín",
    "department": "Antioquia",
    "population": 2533424,
    "budget": 7500000000000,
    "education_index": 0.78,
    "infrastructure_index": 0.85
  },
  "ocr_config": {
    "force_ocr": false,
    "ocr_language": "es",
    "preprocessing": {
      "deskew": true,
      "denoise": true,
      "enhance_contrast": true
    }
  },
  "enable_adaptive_scoring": true,
  "enable_recommendations": true,
  "evaluation_questions": [
    {
      "question_id": "DE1_Q1",
      "dimension": "DE1",
      "text": "¿El PDT incluye un diagnóstico territorial completo?",
      "weight": 1.0
    }
  ]
}
```

**Response (202 Accepted):**
```json
{
  "job_id": "job_12345678-1234-5678-9abc-123456789abc",
  "status": "processing",
  "estimated_completion": "2024-01-15T14:30:00Z",
  "polling_url": "/api/v1/jobs/job_12345678-1234-5678-9abc-123456789abc",
  "webhook_url": "https://your-callback.com/webhook"
}
```

#### Get Processing Result

**Endpoint:** `GET /api/v1/documents/{document_id}/results`

```http
GET /api/v1/documents/doc_87654321-4321-8765-dcba-987654321fed/results
Authorization: Bearer {token}
```

**Response (200 OK):**
```json
{
  "document_id": "doc_87654321-4321-8765-dcba-987654321fed",
  "processing_status": "completed",
  "pdt_id": "PDT_MEDELLIN_2024_001",
  "metadata": {
    "filename": "PDT_Medellin_2024.pdf",
    "file_size_bytes": 15728640,
    "page_count": 234,
    "processing_duration_seconds": 45.6,
    "processed_at": "2024-01-15T14:28:33Z"
  },
  "extracted_content": {
    "total_pages": 234,
    "text_pages": 200,
    "ocr_pages": 34,
    "tables_extracted": 45,
    "images_found": 78,
    "structure": {
      "sections": [
        {
          "section_id": "1",
          "title": "Diagnóstico Territorial",
          "page_start": 15,
          "page_end": 89,
          "subsections": [
            {
              "subsection_id": "1.1",
              "title": "Contexto Demográfico",
              "content_summary": "Análisis poblacional detallado..."
            }
          ]
        }
      ]
    }
  },
  "adaptive_scoring": {
    "global_score": 0.847,
    "confidence_score": 0.923,
    "model_version": "v2.1.3",
    "dimension_scores": {
      "DE1": {
        "raw_score": 0.832,
        "weighted_score": 0.854,
        "confidence": 0.91,
        "evidence_count": 12
      },
      "DE2": {
        "raw_score": 0.798,
        "weighted_score": 0.823,
        "confidence": 0.87,
        "evidence_count": 8
      }
    }
  },
  "recommendations": {
    "total_recommendations": 15,
    "priority_distribution": {
      "high": 3,
      "medium": 8,
      "low": 4
    },
    "recommendations": [
      {
        "recommendation_id": "REC_001",
        "priority": "high",
        "category": "diagnostic_completeness",
        "title": "Ampliar diagnóstico socioeconómico",
        "description": "Se recomienda incluir análisis detallado de indicadores socioeconómicos...",
        "evidence": [
          {
            "section": "1.2",
            "page": 23,
            "excerpt": "...falta información sobre desempleo juvenil..."
          }
        ],
        "implementation_guide": {
          "suggested_actions": [
            "Incluir datos del DANE sobre empleo juvenil",
            "Agregar análisis de brechas socioeconómicas"
          ],
          "estimated_effort": "medium",
          "timeline": "2-4 weeks"
        }
      }
    ]
  },
  "quality_metrics": {
    "completeness_index": 0.847,
    "coherence_score": 0.892,
    "technical_quality": 0.756,
    "compliance_score": 0.934,
    "readability_score": 0.678
  }
}
```

### Job Management API

#### Get Job Status

**Endpoint:** `GET /api/v1/jobs/{job_id}`

```http
GET /api/v1/jobs/job_12345678-1234-5678-9abc-123456789abc
Authorization: Bearer {token}
```

**Response:**
```json
{
  "job_id": "job_12345678-1234-5678-9abc-123456789abc",
  "status": "processing",
  "progress": {
    "percentage": 67,
    "current_step": "adaptive_scoring",
    "total_steps": 6,
    "completed_steps": 4
  },
  "created_at": "2024-01-15T14:15:00Z",
  "updated_at": "2024-01-15T14:25:30Z",
  "estimated_completion": "2024-01-15T14:30:00Z",
  "steps": [
    {
      "step_name": "document_validation",
      "status": "completed",
      "duration_seconds": 2.3
    },
    {
      "step_name": "pdf_processing",
      "status": "completed", 
      "duration_seconds": 18.7
    },
    {
      "step_name": "structure_parsing",
      "status": "completed",
      "duration_seconds": 8.9
    },
    {
      "step_name": "content_extraction",
      "status": "completed",
      "duration_seconds": 12.4
    },
    {
      "step_name": "adaptive_scoring",
      "status": "processing",
      "started_at": "2024-01-15T14:23:15Z"
    },
    {
      "step_name": "recommendation_generation",
      "status": "pending"
    }
  ]
}
```

### Scoring API

#### Get Scoring Models

**Endpoint:** `GET /api/v1/scoring/models`

```http
GET /api/v1/scoring/models
Authorization: Bearer {token}
```

**Response:**
```json
{
  "models": [
    {
      "model_id": "adaptive_scoring_v2.1.3",
      "name": "Adaptive PDT Scoring Model",
      "version": "2.1.3",
      "status": "active",
      "created_at": "2024-01-01T00:00:00Z",
      "metrics": {
        "accuracy": 0.894,
        "precision": 0.887,
        "recall": 0.901,
        "f1_score": 0.894
      },
      "dimensions": ["DE1", "DE2", "DE3", "DE4", "DE5"],
      "training_data_size": 12500,
      "last_retrained": "2023-12-15T08:00:00Z"
    }
  ],
  "default_model": "adaptive_scoring_v2.1.3"
}
```

#### Score Document Content

**Endpoint:** `POST /api/v1/scoring/score`

```http
POST /api/v1/scoring/score
Content-Type: application/json
Authorization: Bearer {token}

{
  "content": {
    "sections": [
      {
        "section_id": "1",
        "title": "Diagnóstico Territorial",
        "content": "El municipio de Medellín presenta las siguientes características..."
      }
    ]
  },
  "municipal_context": {
    "municipality_code": "05001",
    "population": 2533424
  },
  "model_version": "adaptive_scoring_v2.1.3",
  "dimensions": ["DE1", "DE2", "DE3"]
}
```

### Analytics API

#### Get Processing Statistics

**Endpoint:** `GET /api/v1/analytics/processing-stats`

```http
GET /api/v1/analytics/processing-stats?period=7d&municipality=05001
Authorization: Bearer {token}
```

**Response:**
```json
{
  "period": "7d",
  "municipality": "05001",
  "statistics": {
    "total_documents": 47,
    "successful_processing": 45,
    "failed_processing": 2,
    "success_rate": 0.957,
    "average_processing_time": 42.3,
    "average_quality_score": 0.823
  },
  "trends": {
    "daily_counts": [
      {"date": "2024-01-08", "count": 8},
      {"date": "2024-01-09", "count": 12},
      {"date": "2024-01-10", "count": 6}
    ]
  }
}
```

## 🐍 Python Client SDK

### Installation

```bash
pip install farfan-client
```

### Basic Usage

```python
from farfan_client import FarfanClient, ProcessingRequest, MunicipalContext

# Initialize client
client = FarfanClient(
    base_url="https://api.farfan.gov.co",
    api_key="your-api-key"
)

# Create processing request
request = ProcessingRequest(
    gcs_uri="gs://your-bucket/document.pdf",
    municipal_context=MunicipalContext(
        municipality_code="05001",
        municipality_name="Medellín",
        population=2533424
    ),
    enable_adaptive_scoring=True,
    enable_recommendations=True
)

# Process document
result = client.process_document(request)
print(f"Job ID: {result.job_id}")

# Wait for completion
final_result = client.wait_for_completion(
    result.job_id,
    timeout=300,
    poll_interval=10
)

print(f"Quality Score: {final_result.quality_metrics.completeness_index}")
```

### Async Client Usage

```python
import asyncio
from farfan_client import AsyncFarfanClient

async def process_multiple_documents():
    async with AsyncFarfanClient(
        base_url="https://api.farfan.gov.co",
        api_key="your-api-key"
    ) as client:
        
        requests = [
            ProcessingRequest(gcs_uri="gs://bucket/doc1.pdf"),
            ProcessingRequest(gcs_uri="gs://bucket/doc2.pdf"),
            ProcessingRequest(gcs_uri="gs://bucket/doc3.pdf")
        ]
        
        # Process concurrently
        results = await asyncio.gather(*[
            client.process_document(req) for req in requests
        ])
        
        # Wait for all to complete
        final_results = await asyncio.gather(*[
            client.wait_for_completion(result.job_id) 
            for result in results
        ])
        
        return final_results

# Run async processing
results = asyncio.run(process_multiple_documents())
```

### Error Handling

```python
from farfan_client.exceptions import (
    FarfanAPIError,
    ProcessingTimeoutError,
    ValidationError,
    RateLimitExceededError
)

try:
    result = client.process_document(request)
except ValidationError as e:
    print(f"Invalid request: {e.details}")
except RateLimitExceededError as e:
    print(f"Rate limit exceeded. Retry after: {e.retry_after}")
    time.sleep(e.retry_after)
except ProcessingTimeoutError as e:
    print(f"Processing timeout: {e.job_id}")
except FarfanAPIError as e:
    print(f"API error: {e.status_code} - {e.message}")
```

## 📊 Request/Response Schemas

### ProcessingRequest Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "properties": {
    "gcs_uri": {
      "type": "string",
      "pattern": "^gs://[a-z0-9._-]+/.+",
      "description": "Google Cloud Storage URI for the document"
    },
    "municipal_context": {
      "type": "object",
      "properties": {
        "municipality_code": {"type": "string"},
        "municipality_name": {"type": "string"},
        "department": {"type": "string"},
        "population": {"type": "integer", "minimum": 1},
        "budget": {"type": "number", "minimum": 0},
        "education_index": {"type": "number", "minimum": 0, "maximum": 1},
        "infrastructure_index": {"type": "number", "minimum": 0, "maximum": 1}
      },
      "required": ["municipality_code"]
    },
    "ocr_config": {
      "type": "object",
      "properties": {
        "force_ocr": {"type": "boolean", "default": false},
        "ocr_language": {"type": "string", "enum": ["es", "en"], "default": "es"},
        "preprocessing": {
          "type": "object",
          "properties": {
            "deskew": {"type": "boolean", "default": true},
            "denoise": {"type": "boolean", "default": true},
            "enhance_contrast": {"type": "boolean", "default": true}
          }
        }
      }
    },
    "enable_adaptive_scoring": {"type": "boolean", "default": true},
    "enable_recommendations": {"type": "boolean", "default": true}
  },
  "required": ["gcs_uri"]
}
```

## 🚦 Rate Limiting

### Rate Limit Configuration

| Tier | Requests/Minute | Burst Allowance | Concurrent Jobs |
|------|-----------------|-----------------|-----------------|
| **Free** | 60 | 10 | 2 |
| **Standard** | 300 | 50 | 10 |
| **Premium** | 1000 | 200 | 50 |
| **Enterprise** | Unlimited | Unlimited | Unlimited |

### Rate Limit Headers

```http
HTTP/1.1 200 OK
X-RateLimit-Limit: 300
X-RateLimit-Remaining: 245
X-RateLimit-Reset: 1642689600
X-RateLimit-Burst-Limit: 50
X-RateLimit-Burst-Remaining: 48
```

### Handling Rate Limits

```python
import time
from farfan_client.exceptions import RateLimitExceededError

def process_with_retry(client, request, max_retries=3):
    for attempt in range(max_retries):
        try:
            return client.process_document(request)
        except RateLimitExceededError as e:
            if attempt == max_retries - 1:
                raise
            wait_time = e.retry_after or 60
            print(f"Rate limited. Waiting {wait_time} seconds...")
            time.sleep(wait_time)
```

## ❌ Error Handling

### Standard Error Response Format

```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "Request validation failed",
    "details": {
      "field_errors": [
        {
          "field": "gcs_uri",
          "error": "Invalid GCS URI format",
          "received": "invalid-uri",
          "expected": "gs://bucket/path"
        }
      ]
    },
    "request_id": "req_12345678-1234-5678-9abc-123456789abc",
    "timestamp": "2024-01-15T14:30:00Z",
    "documentation_url": "https://docs.farfan.gov.co/api/errors#validation_failed"
  }
}
```

### Error Codes Reference

| Code | HTTP Status | Description | Retry Strategy |
|------|-------------|-------------|----------------|
| `INVALID_REQUEST` | 400 | Malformed request body | Don't retry |
| `VALIDATION_FAILED` | 422 | Request validation failed | Fix and retry |
| `AUTHENTICATION_REQUIRED` | 401 | Missing/invalid auth | Refresh token |
| `INSUFFICIENT_PERMISSIONS` | 403 | Access denied | Check permissions |
| `RESOURCE_NOT_FOUND` | 404 | Resource doesn't exist | Don't retry |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests | Exponential backoff |
| `PROCESSING_FAILED` | 422 | Document processing failed | Check document |
| `INTERNAL_ERROR` | 500 | Server error | Retry with backoff |
| `SERVICE_UNAVAILABLE` | 503 | Temporary unavailable | Retry after delay |

## 📡 Webhooks

### Webhook Configuration

```http
POST /api/v1/webhooks
Content-Type: application/json
Authorization: Bearer {token}

{
  "url": "https://your-app.com/webhooks/farfan",
  "events": ["processing.completed", "processing.failed"],
  "secret": "your-webhook-secret",
  "active": true
}
```

### Webhook Event Types

| Event | Description | Payload |
|-------|-------------|---------|
| `processing.started` | Document processing began | Job details |
| `processing.completed` | Processing finished successfully | Full results |
| `processing.failed` | Processing failed | Error details |
| `scoring.updated` | Scoring model updated | New model info |

### Webhook Payload Example

```json
{
  "event": "processing.completed",
  "timestamp": "2024-01-15T14:30:00Z",
  "data": {
    "job_id": "job_12345678-1234-5678-9abc-123456789abc",
    "document_id": "doc_87654321-4321-8765-dcba-987654321fed",
    "status": "completed",
    "processing_time": 45.6,
    "quality_score": 0.847,
    "recommendation_count": 15
  },
  "signature": "sha256=a7b2c8d3e4f5..."
}
```

### Webhook Verification

```python
import hmac
import hashlib

def verify_webhook_signature(payload, signature, secret):
    expected_signature = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(
        f"sha256={expected_signature}",
        signature
    )
```

## 🔧 Development Tools

### OpenAPI Specification

Interactive API documentation is available at:
- **Production**: https://api.farfan.gov.co/docs
- **Staging**: https://staging-api.farfan.gov.co/docs  
- **Local**: http://localhost:8000/docs

### Postman Collection

Download the official Postman collection:
```bash
curl -o farfan-api.postman_collection.json \
  https://api.farfan.gov.co/postman/collection.json
```

### API Testing

```python
import pytest
from farfan_client.testing import TestClient

@pytest.fixture
def client():
    return TestClient(
        base_url="https://staging-api.farfan.gov.co",
        api_key="test-api-key"
    )

def test_document_processing(client):
    request = ProcessingRequest(
        gcs_uri="gs://test-bucket/sample.pdf",
        enable_adaptive_scoring=True
    )
    
    result = client.process_document(request)
    assert result.job_id is not None
    
    final_result = client.wait_for_completion(result.job_id)
    assert final_result.status == "completed"
    assert final_result.quality_metrics.completeness_index > 0
```

---

<div align="center">

**API Reference Complete** 📡

[🏠 Return to Main Documentation](README.md) • [⚙️ Installation Guide](README-INSTALLATION.md) • [🚀 Deployment Guide](README-DEPLOYMENT.md)

</div>