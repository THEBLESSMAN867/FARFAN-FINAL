# Comprehensive Microservices Contract Framework

A production-ready framework for microservices contract management with shared Pydantic schemas, event versioning, distributed tracing, SLO/SLI metrics, and automated quality gates.

## 🌟 Features

### 🔄 Shared Pydantic Schemas
- **Unified Request/Response Validation** across all FastAPI endpoints
- **Strongly Typed Contracts** with automatic validation and serialization
- **Versioned Schema Evolution** with backward compatibility checks
- **Auto-generated OpenAPI Documentation** from Pydantic models

### 📊 Event Versioning System
- **Semantic Versioning Headers** for API version management
- **Contract Version Tracking** with compatibility validation
- **Automated Version Increment** suggestions based on changes
- **Migration Path Generation** for breaking changes

### 🔍 OpenTelemetry Distributed Tracing
- **Ray Cluster Integration** for distributed task tracing
- **FastAPI Middleware** for automatic request/response tracing
- **Service-to-Service** correlation with context propagation
- **Custom Span Attributes** and events for business logic

### 📈 SLO/SLI Metrics with Prometheus
- **Service Level Indicators** for availability, latency, error rate
- **Service Level Objectives** with configurable thresholds
- **Error Budget Tracking** with automated alerting
- **Business Metrics Collection** for domain-specific KPIs

### ✅ Automated Quality Gates
- **Schema Compatibility Validation** before deployment
- **Performance Regression Detection** with benchmarks
- **Breaking Change Analysis** with impact assessment
- **Approval Workflows** for critical changes

### 🗂️ Centralized Contract Registry
- **Service Discovery** with health checking and load balancing
- **OpenAPI Schema Storage** with version history
- **Ray Integration** for dynamic service detection
- **Contract Evolution Tracking** with compatibility matrices

## 🚀 Quick Start

### 1. Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Install additional microservices framework dependencies
pip install opentelemetry-api opentelemetry-sdk prometheus-client
```

### 2. Basic Service Setup

```python
from microservices_framework.contracts.base import BaseRequest, BaseResponse
from microservices_framework.tracing.instrumentation import initialize_tracing, TracingConfiguration
from microservices_framework.metrics.prometheus_exporter import create_prometheus_exporter

# Initialize tracing
tracing_config = TracingConfiguration(
    service_name="my-service",
    service_version="1.0.0",
    jaeger_endpoint="localhost:6832"
)
initialize_tracing(tracing_config)

# Initialize metrics
exporter = create_prometheus_exporter("my-service", "1.0.0")
exporter.start_metrics_server(8001)
```

### 3. Define Service Contracts

```python
from microservices_framework.contracts.base import BaseRequest, BaseResponse

class ProcessDocumentRequest(BaseRequest):
    document_id: str
    document_url: str
    options: Dict[str, Any] = {}

class ProcessDocumentResponse(BaseResponse[Dict[str, Any]]):
    document_id: str
    processing_status: str
    quality_score: float
```

### 4. Add Quality Gates

```python
from microservices_framework.quality_gates.schema_gates import (
    create_schema_gate_manager, StandardSchemaGates
)

# Setup schema validation gates
gate_manager = create_schema_gate_manager()
gate_manager.register_gate(StandardSchemaGates.production_gate())

# Evaluate schema before deployment
results = await gate_manager.evaluate_all_gates(current_schema, previous_schema)
```

## 🏗️ Architecture Overview

### Core Components

```
┌─────────────────────────────────────────────────────────────┐
│                 Microservices Framework                     │
├─────────────────┬─────────────────┬─────────────────────────┤
│   Contracts     │    Tracing      │        Metrics          │
│                 │                 │                         │
│ • Base Models   │ • OpenTelemetry │ • Prometheus Exporters  │
│ • Versioning    │ • Ray Tracing   │ • SLO/SLI Monitoring   │
│ • Validators    │ • FastAPI       │ • Business Metrics     │
│ • Events        │   Middleware    │ • Alerting             │
└─────────────────┴─────────────────┴─────────────────────────┘
┌─────────────────┬─────────────────────────────────────────────┤
│   Registry      │            Quality Gates                    │
│                 │                                             │
│ • Service       │ • Schema Compatibility                     │
│   Discovery     │ • Performance Benchmarks                   │
│ • Contract      │ • Breaking Change Detection                │
│   Registry      │ • Automated Approval                       │
└─────────────────┴─────────────────────────────────────────────┘
```

### Request Flow

```
Client Request
     │
     ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│ FastAPI         │────│ Tracing          │────│ Metrics         │
│ Middleware      │    │ Middleware       │    │ Collection      │
│ - Validation    │    │ - Span Creation  │    │ - SLI Recording │
│ - Versioning    │    │ - Context Prop.  │    │ - Error Tracking│
└─────────────────┘    └──────────────────┘    └─────────────────┘
     │
     ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│ Business Logic  │────│ Service Registry │────│ Quality Gates   │
│ - Request Proc. │    │ - Discovery      │    │ - Pre-deploy    │
│ - Response Gen. │    │ - Health Check   │    │ - Validation    │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## 📋 Configuration

### Environment Variables

```bash
# Tracing Configuration
JAEGER_ENDPOINT=http://jaeger:14268
OTEL_SERVICE_NAME=my-service
OTEL_SERVICE_VERSION=1.0.0

# Metrics Configuration
PROMETHEUS_PORT=8001
METRICS_NAMESPACE=microservices

# Registry Configuration
SERVICE_REGISTRY_URL=http://consul:8500
REGISTRY_HEALTH_CHECK_INTERVAL=30s

# Quality Gates
SCHEMA_VALIDATION_ENABLED=true
PERFORMANCE_GATE_THRESHOLD=2000ms
```

### Docker Compose Setup

```yaml
services:
  my-service:
    build: .
    environment:
      - JAEGER_ENDPOINT=jaeger:6832
      - PROMETHEUS_ENDPOINT=prometheus:9090
    depends_on:
      - jaeger
      - prometheus
      - consul

  jaeger:
    image: jaegertracing/all-in-one:latest
    ports:
      - "16686:16686"

  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"

  consul:
    image: consul:latest
    ports:
      - "8500:8500"
```

## 📊 Monitoring & Observability

### SLO/SLI Configuration

```python
from microservices_framework.metrics.slo_sli import StandardSLOs

# Register standard SLOs
slo_monitor.register_slo(StandardSLOs.web_service_availability("my-service", 0.999))
slo_monitor.register_slo(StandardSLOs.web_service_latency("my-service", 0.95))
slo_monitor.register_slo(StandardSLOs.document_processing_quality("my-service", 0.9))
```

### Custom Metrics

```python
from microservices_framework.metrics.prometheus_exporter import MetricDefinition, MetricType

# Define custom business metric
custom_metric = MetricDefinition(
    name="documents_processed_total",
    description="Total documents processed",
    metric_type=MetricType.COUNTER,
    labels=["document_type", "status"]
)

exporter.register_metric(custom_metric)
exporter.increment_counter("documents_processed_total", {
    "document_type": "pdt",
    "status": "success"
})
```

### Alerting Rules

```yaml
# monitoring/alert_rules.yml
- alert: HighErrorRate
  expr: sli_error_rate > 0.05
  for: 2m
  labels:
    severity: warning
  annotations:
    summary: "High error rate detected"
    runbook: "https://runbooks.company.com/high-error-rate"
```

## 🔧 Development Workflow

### 1. Schema Evolution

```python
# Before deploying schema changes
from microservices_framework.quality_gates.schema_gates import SchemaCompatibilityGate

gate = SchemaCompatibilityGate(config)
evaluation = await gate.evaluate(new_schema, old_schema)

if evaluation.result == "BLOCKED":
    print(f"Deployment blocked: {evaluation.decision_reason}")
    for change in evaluation.breaking_changes:
        print(f"Breaking change: {change.description}")
```

### 2. Performance Testing

```python
from microservices_framework.metrics.collectors import create_business_metrics_collector

# Record performance metrics
business_metrics = create_business_metrics_collector(exporter)
business_metrics.record_document_processed(
    document_type="pdt",
    status="success", 
    processing_duration=1.5,
    document_size=2048000,
    quality_score=0.92
)
```

### 3. Service Registration

```python
from microservices_framework.registry.service_registry import create_service_registry

registry = create_service_registry("production")
await registry.register_service(ServiceRegistration(
    service_id="my-service-instance-1",
    service_name="my-service",
    service_version="1.0.0",
    service_url="http://my-service:8000",
    capabilities=["document_processing", "quality_analysis"]
))
```

## 🧪 Testing

### Contract Testing

```python
import pytest
from microservices_framework.contracts.validators import SchemaValidator

def test_request_validation():
    validator = SchemaValidator()
    
    # Test valid request
    request = ProcessDocumentRequest(
        service_name="test-service",
        service_version="1.0.0",
        document_id="test-123",
        document_url="http://example.com/doc.pdf"
    )
    assert request.service_name == "test-service"
    
    # Test schema compatibility
    result = validator.compare_schemas(old_schema, new_schema)
    assert len(result) == 0  # No breaking changes
```

### Integration Testing

```python
@pytest.mark.asyncio
async def test_service_integration():
    # Test with tracing
    with distributed_tracer.trace_operation("test_operation") as tracer:
        response = await client.post("/process", json=request_data)
        assert response.status_code == 200
        tracer.mark_success("Integration test passed")
```

## 📚 API Reference

### Core Contracts

- `BaseRequest` - Base class for all service requests
- `BaseResponse[T]` - Generic base class for responses  
- `HealthCheckResponse` - Standard health check response
- `ErrorResponse` - Standard error response format

### Tracing Components

- `TracingManager` - Central tracing configuration
- `ServiceTracer` - Service-to-service tracing utilities
- `RayClusterTracer` - Ray-specific distributed tracing

### Metrics & SLI

- `PrometheusExporter` - Metrics collection and export
- `SLICollector` - Service level indicator collection
- `SLOMonitor` - Service level objective monitoring

### Quality Gates

- `SchemaCompatibilityGate` - Schema validation gate
- `PerformanceGate` - Performance regression gate
- `DeploymentGate` - Pre-deployment validation

## 🤝 Contributing

1. **Fork the repository**
2. **Create a feature branch** (`git checkout -b feature/amazing-feature`)
3. **Commit your changes** (`git commit -m 'Add amazing feature'`)
4. **Push to branch** (`git push origin feature/amazing-feature`)
5. **Open a Pull Request**

### Development Setup

```bash
# Clone repository
git clone <repo-url>
cd microservices-framework

# Install development dependencies  
pip install -r requirements-dev.txt

# Run tests
pytest tests/

# Run linting
flake8 microservices_framework/
black microservices_framework/

# Start development environment
docker-compose -f docker-compose.microservices.yml up
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🔗 Links

- **Documentation**: [Framework Docs](https://docs.microservices-framework.com)
- **Examples**: [Example Services](./examples/)
- **Issue Tracker**: [GitHub Issues](https://github.com/company/microservices-framework/issues)
- **Changelog**: [CHANGELOG.md](CHANGELOG.md)

## 🏆 Acknowledgments

- OpenTelemetry community for distributed tracing standards
- Prometheus team for metrics and monitoring
- FastAPI team for the excellent web framework
- Ray team for distributed computing capabilities
- Pydantic team for data validation and serialization

---

**Built with ❤️ for reliable, observable, and maintainable microservices**