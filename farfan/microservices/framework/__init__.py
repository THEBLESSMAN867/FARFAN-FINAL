"""
Microservices Contract Framework

A comprehensive framework for microservices contract management with:
- Shared Pydantic schemas for request/response validation
- Event versioning using semantic versioning headers
- OpenTelemetry instrumentation for distributed tracing with Ray cluster operations
- SLO/SLI metrics using Prometheus exporters
- Automated quality gates for schema compatibility and performance benchmarks
- Centralized contract registry using FastAPI's OpenAPI + Ray's service discovery
"""

__version__ = "1.0.0"

from .contracts import *
from .tracing import *
from .metrics import *
from .registry import *
from .quality_gates import *