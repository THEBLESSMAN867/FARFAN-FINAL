"""
Contract testing for microservices schemas and API compliance.
"""

import pytest
import json
import asyncio
from typing import Dict, Any, List
from datetime import datetime
from unittest.mock import Mock, patch

from pydantic import ValidationError
from fastapi.testclient import TestClient
from httpx import AsyncClient
import hypothesis
from hypothesis import strategies as st
from faker import Faker

from farfan.schemas.contract_models import (
    ServiceContract, RequestContract, ResponseContract, EventContract,
    ValidationRule, SLOThreshold, QualityGate, ServiceRequest, ServiceResponse
)
from farfan.schemas.version_metadata import ContractVersion, SchemaMetadata, BackwardCompatibilityMarker
from farfan.schemas.event_schemas import PDTProcessingStartedEvent, PDTProcessingCompletedEvent
from farfan.schemas.api_models import PDTProcessingRequest, PDTProcessingResponse, ErrorResponse
from tracing.metrics import MetricsCollector, SLOMonitor

fake = Faker()


class TestContractValidation:
    """Test contract schema validation and compliance"""
    
    def test_pdt_processing_request_validation(self):
        """Test PDT processing request contract validation"""
        # Valid request
        valid_request = {
            "gcs_uri": "gs://test-bucket/test.pdf",
            "ocr_config": {
                "force_ocr": False,
                "ocr_language": "es"
            },
            "table_config": {
                "force_tables": False,
                "extraction_method": "auto"
            }
        }
        
        request = PDTProcessingRequest(**valid_request)
        assert request.gcs_uri == "gs://test-bucket/test.pdf"
        assert request.ocr_config.ocr_language == "es"
        assert request.table_config.extraction_method == "auto"
    
    def test_pdt_processing_request_invalid_data(self):
        """Test validation of invalid PDT processing request"""
        # Missing required field
        with pytest.raises(ValidationError) as exc_info:
            PDTProcessingRequest()
        assert "gcs_uri" in str(exc_info.value)
        
        # Invalid OCR config
        with pytest.raises(ValidationError):
            PDTProcessingRequest(
                gcs_uri="gs://test/test.pdf",
                ocr_config={
                    "ocr_confidence_threshold": 1.5  # > 1.0
                }
            )
        
        # Invalid table extraction method
        with pytest.raises(ValidationError):
            PDTProcessingRequest(
                gcs_uri="gs://test/test.pdf",
                table_config={
                    "extraction_method": "invalid_method"
                }
            )
    
    def test_pdt_processing_response_structure(self):
        """Test PDT processing response contract structure"""
        response_data = {
            "pdt_id": "pdt_123456",
            "package_uri": "gs://processed/pdt_123456/package.jsonl",
            "metadata_row_id": "pdt_123456",
            "processing_timestamp": datetime.now(),
            "quality_metrics": {
                "completeness_index": 0.95,
                "coherence_score": 0.88,
                "readability_score": 0.82,
                "structure_quality": 0.91,
                "tables_found": 5,
                "figures_found": 3,
                "ocr_pages_ratio": 0.15,
                "mandatory_sections_present": ["introduccion", "diagnostico"],
                "missing_sections": [],
                "section_coverage_ratio": 1.0
            },
            "processing_metrics": {
                "processing_time_seconds": 45.2,
                "pages_processed": 120
            },
            "output_artifacts": {
                "package": "gs://processed/pdt_123456/package.jsonl"
            }
        }
        
        response = PDTProcessingResponse(**response_data)
        assert response.pdt_id == "pdt_123456"
        assert response.quality_metrics.completeness_index == 0.95
        assert response.processing_metrics.pages_processed == 120
    
    def test_error_response_contract(self):
        """Test error response contract validation"""
        error_data = {
            "error_code": "VALIDATION_ERROR",
            "error_type": "ValidationError",
            "message": "Invalid input parameters",
            "details": "Field 'gcs_uri' is required",
            "timestamp": datetime.now(),
            "correlation_id": "corr-123",
            "validation_errors": [
                {
                    "field": "gcs_uri",
                    "message": "This field is required"
                }
            ]
        }
        
        error_response = ErrorResponse(**error_data)
        assert error_response.error_code == "VALIDATION_ERROR"
        assert len(error_response.validation_errors) == 1
        assert error_response.validation_errors[0].field == "gcs_uri"


class TestEventSchemas:
    """Test event schema contracts"""
    
    def test_pdt_processing_started_event(self):
        """Test PDT processing started event schema"""
        event_data = {
            "message_id": "msg-123",
            "message_type": "event",
            "source_service": "pdt-ingestion",
            "schema_version": ContractVersion(major=1, minor=0, patch=0),
            "event_name": "pdt.processing.started",
            "payload": {
                "pdt_id": "pdt-456",
                "gcs_uri": "gs://input/test.pdf",
                "processing_config": {
                    "ocr_enabled": True,
                    "table_extraction": True
                }
            }
        }
        
        event = PDTProcessingStartedEvent(**event_data)
        assert event.event_name == "pdt.processing.started"
        assert event.payload["pdt_id"] == "pdt-456"
        assert event.source_service == "pdt-ingestion"
    
    def test_pdt_processing_completed_event(self):
        """Test PDT processing completed event schema"""
        event_data = {
            "message_id": "msg-124",
            "message_type": "event",
            "source_service": "pdt-ingestion",
            "schema_version": ContractVersion(major=1, minor=0, patch=0),
            "event_name": "pdt.processing.completed",
            "payload": {
                "pdt_id": "pdt-456",
                "package_uri": "gs://output/pdt-456/package.jsonl",
                "processing_metrics": {
                    "duration_seconds": 120.5,
                    "pages_processed": 85
                },
                "quality_metrics": {
                    "completeness": 0.92,
                    "quality_score": 0.88
                }
            }
        }
        
        event = PDTProcessingCompletedEvent(**event_data)
        assert event.event_name == "pdt.processing.completed"
        assert event.payload["package_uri"] == "gs://output/pdt-456/package.jsonl"


class TestVersionCompatibility:
    """Test backward compatibility and version management"""
    
    def test_contract_version_comparison(self):
        """Test contract version comparison logic"""
        v1_0_0 = ContractVersion(major=1, minor=0, patch=0)
        v1_0_1 = ContractVersion(major=1, minor=0, patch=1)
        v1_1_0 = ContractVersion(major=1, minor=1, patch=0)
        v2_0_0 = ContractVersion(major=2, minor=0, patch=0)
        
        assert v1_0_0 < v1_0_1
        assert v1_0_1 < v1_1_0
        assert v1_1_0 < v2_0_0
        
        # Test compatibility
        assert v1_0_1.is_compatible_with(v1_0_0)
        assert v1_1_0.is_compatible_with(v1_0_0)
        assert not v2_0_0.is_compatible_with(v1_0_0)
    
    def test_backward_compatibility_marker(self):
        """Test backward compatibility tracking"""
        from_version = ContractVersion(major=1, minor=0, patch=0)
        to_version = ContractVersion(major=1, minor=1, patch=0)
        
        marker = BackwardCompatibilityMarker(
            from_version=from_version,
            to_version=to_version,
            compatibility_level="compatible",
            migration_required=False,
            changes=[],
            breaking_changes=[]
        )
        
        assert marker.compatibility_level == "compatible"
        assert not marker.migration_required
        assert len(marker.changes) == 0


class TestSLOMonitoring:
    """Test SLO monitoring and quality gates"""
    
    @pytest.fixture
    def metrics_collector(self):
        return MetricsCollector("test-metrics")
    
    @pytest.fixture
    def slo_monitor(self, metrics_collector):
        return SLOMonitor(
            metrics_collector=metrics_collector,
            response_time_p95_threshold_ms=1000.0,
            error_rate_threshold=0.05
        )
    
    def test_slo_threshold_validation(self):
        """Test SLO threshold configuration validation"""
        threshold = SLOThreshold(
            slo_name="response_time_p95",
            metric_name="http_request_duration_p95",
            threshold_value=1000.0,
            comparison_operator="lt",
            measurement_window_seconds=300,
            evaluation_frequency_seconds=60
        )
        
        assert threshold.slo_name == "response_time_p95"
        assert threshold.comparison_operator == "lt"
        
        # Test invalid operator
        with pytest.raises(ValidationError):
            SLOThreshold(
                slo_name="test",
                metric_name="test_metric",
                threshold_value=100.0,
                comparison_operator="invalid_op",
                measurement_window_seconds=60,
                evaluation_frequency_seconds=10
            )
    
    def test_quality_gate_validation(self):
        """Test quality gate configuration"""
        gate = QualityGate(
            gate_id="response-time-gate",
            gate_name="Response Time Gate",
            description="Ensures response times meet SLO",
            validation_rules=[],
            slo_thresholds=[
                SLOThreshold(
                    slo_name="response_time",
                    metric_name="http_request_duration_ms",
                    threshold_value=1000.0,
                    comparison_operator="lt",
                    measurement_window_seconds=300,
                    evaluation_frequency_seconds=60
                )
            ],
            blocking=True,
            timeout_seconds=300
        )
        
        assert gate.gate_id == "response-time-gate"
        assert gate.blocking is True
        assert len(gate.slo_thresholds) == 1
    
    def test_slo_compliance_checking(self, slo_monitor, metrics_collector):
        """Test SLO compliance checking logic"""
        # Simulate some metrics
        metrics_collector.record_request_duration("GET", "/ingest", 200, 800.0)
        metrics_collector.record_request_duration("GET", "/ingest", 200, 1200.0)  # SLO violation
        metrics_collector.record_request_duration("GET", "/ingest", 500, 500.0)  # Error
        
        compliance_results = slo_monitor.check_slo_compliance()
        
        assert "GET /ingest" in compliance_results
        endpoint_result = compliance_results["GET /ingest"]
        
        assert endpoint_result["request_count"] == 3
        assert endpoint_result["error_rate"] > 0  # Has errors
        assert len(endpoint_result["violations"]) > 0  # Should have violations


class TestContractTesting:
    """Property-based and fuzz testing for contracts"""
    
    @hypothesis.given(
        gcs_uri=st.text(min_size=10).map(lambda x: f"gs://bucket/{x}.pdf"),
        force_ocr=st.booleans(),
        ocr_language=st.sampled_from(["es", "en", "fr"]),
        force_tables=st.booleans()
    )
    def test_pdt_request_property_based(self, gcs_uri, force_ocr, ocr_language, force_tables):
        """Property-based testing of PDT processing request"""
        try:
            request = PDTProcessingRequest(
                gcs_uri=gcs_uri,
                ocr_config={
                    "force_ocr": force_ocr,
                    "ocr_language": ocr_language,
                    "ocr_confidence_threshold": 0.7
                },
                table_config={
                    "force_tables": force_tables,
                    "extraction_method": "auto",
                    "quality_threshold": 0.5
                }
            )
            
            # Properties that should always hold
            assert request.gcs_uri.startswith("gs://")
            assert request.gcs_uri.endswith(".pdf")
            assert request.ocr_config.ocr_language in ["es", "en", "fr"]
            assert 0.0 <= request.ocr_config.ocr_confidence_threshold <= 1.0
            assert 0.0 <= request.table_config.quality_threshold <= 1.0
            
        except ValidationError:
            # Some generated data might be invalid, which is expected
            pass
    
    @hypothesis.given(
        score=st.floats(min_value=0.0, max_value=1.0),
        pages=st.integers(min_value=1, max_value=1000),
        tables=st.integers(min_value=0, max_value=50)
    )
    def test_quality_metrics_properties(self, score, pages, tables):
        """Property-based testing of quality metrics"""
        from farfan.schemas.api_models import QualityMetrics
        
        metrics = QualityMetrics(
            completeness_index=score,
            coherence_score=score,
            readability_score=score,
            structure_quality=score,
            tables_found=tables,
            figures_found=0,
            ocr_pages_ratio=score,
            mandatory_sections_present=[],
            missing_sections=[],
            section_coverage_ratio=score
        )
        
        # Properties that should always hold
        assert 0.0 <= metrics.completeness_index <= 1.0
        assert 0.0 <= metrics.coherence_score <= 1.0
        assert 0.0 <= metrics.readability_score <= 1.0
        assert 0.0 <= metrics.structure_quality <= 1.0
        assert metrics.tables_found >= 0
        assert 0.0 <= metrics.ocr_pages_ratio <= 1.0
    
    def test_schema_compliance_with_faker(self):
        """Test schema compliance using realistic fake data"""
        # Generate realistic test data
        fake_request = {
            "gcs_uri": f"gs://{fake.word()}-bucket/{fake.file_name(extension='pdf')}",
            "municipal_context": {
                "municipality_code": fake.pystr(min_chars=5, max_chars=8),
                "municipality_name": fake.city(),
                "department": fake.state(),
                "population": fake.random_int(min=1000, max=5000000),
                "area_km2": fake.pyfloat(positive=True, max_value=10000),
                "budget": fake.pyfloat(positive=True, max_value=1e12),
                "gdp_per_capita": fake.pyfloat(positive=True, max_value=100000000),
                "urbanization_rate": fake.pyfloat(positive=True, max_value=1.0),
                "education_index": fake.pyfloat(positive=True, max_value=1.0),
                "health_index": fake.pyfloat(positive=True, max_value=1.0),
                "poverty_index": fake.pyfloat(positive=True, max_value=1.0),
                "infrastructure_index": fake.pyfloat(positive=True, max_value=1.0),
                "governance_index": fake.pyfloat(positive=True, max_value=1.0),
                "environmental_index": fake.pyfloat(positive=True, max_value=1.0)
            },
            "evaluation_questions": [
                {
                    "question_id": fake.uuid4(),
                    "dimension": "DE1",
                    "text": fake.text(max_nb_chars=200),
                    "weight": fake.pyfloat(positive=True, max_value=1.0),
                    "evaluation_criteria": [fake.sentence() for _ in range(3)],
                    "expected_evidence_types": [fake.word() for _ in range(2)]
                }
            ]
        }
        
        # This should not raise validation errors
        request = PDTProcessingRequest(**fake_request)
        
        # Validate key properties
        assert request.gcs_uri.startswith("gs://")
        assert request.municipal_context is not None
        assert len(request.evaluation_questions) == 1
        assert request.evaluation_questions[0].dimension == "DE1"


class TestAPIResponseConsistency:
    """Test API response format consistency"""
    
    def test_error_response_format_consistency(self):
        """Test that all error responses follow the same format"""
        # Standard error response
        error1 = ErrorResponse(
            error_code="VALIDATION_ERROR",
            error_type="ValidationError",
            message="Validation failed"
        )
        
        # Error with validation details
        error2 = ErrorResponse(
            error_code="PROCESSING_ERROR",
            error_type="ProcessingError", 
            message="Processing failed",
            validation_errors=[{
                "field": "gcs_uri",
                "message": "Invalid GCS URI format"
            }]
        )
        
        # Both should have consistent base structure
        assert hasattr(error1, 'error_code')
        assert hasattr(error1, 'error_type')
        assert hasattr(error1, 'message')
        assert hasattr(error1, 'timestamp')
        
        assert hasattr(error2, 'error_code')
        assert hasattr(error2, 'error_type')
        assert hasattr(error2, 'message')
        assert hasattr(error2, 'timestamp')
    
    def test_success_response_format_consistency(self):
        """Test that all success responses include required fields"""
        response = PDTProcessingResponse(
            pdt_id="test-123",
            package_uri="gs://test/package.jsonl",
            metadata_row_id="test-123",
            processing_timestamp=datetime.now(),
            quality_metrics={
                "completeness_index": 0.9,
                "coherence_score": 0.8,
                "readability_score": 0.85,
                "structure_quality": 0.9,
                "tables_found": 3,
                "figures_found": 2,
                "ocr_pages_ratio": 0.1,
                "mandatory_sections_present": [],
                "missing_sections": [],
                "section_coverage_ratio": 1.0
            },
            processing_metrics={
                "processing_time_seconds": 30.5,
                "pages_processed": 50
            },
            output_artifacts={
                "package": "gs://test/package.jsonl"
            }
        )
        
        # Required fields should always be present
        assert response.pdt_id is not None
        assert response.package_uri is not None
        assert response.processing_timestamp is not None
        assert response.quality_metrics is not None
        assert response.processing_metrics is not None


@pytest.mark.asyncio
class TestAPIContractCompliance:
    """Test API contract compliance with actual HTTP requests"""
    
    async def test_health_endpoint_contract(self):
        """Test health endpoint contract compliance"""
        # This would require a running FastAPI instance
        # In a real scenario, you'd use TestClient or httpx.AsyncClient
        pass
    
    async def test_ingest_endpoint_request_validation(self):
        """Test ingest endpoint request validation"""
        # Mock the endpoint behavior
        valid_request = {
            "gcs_uri": "gs://test-bucket/test.pdf"
        }
        
        # This would test against the actual FastAPI app
        # client = TestClient(app)
        # response = client.post("/ingest", json=valid_request)
        # assert response.status_code in [200, 202]
        pass
    
    async def test_response_time_slo_compliance(self):
        """Test that API responses meet SLO requirements"""
        # This would measure actual response times and verify they meet SLOs
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])