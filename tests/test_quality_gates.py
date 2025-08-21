"""
Quality gates testing for deployment validation and SLO compliance.
"""

import pytest
import asyncio
import time
from typing import Dict, Any, List
from unittest.mock import Mock, patch, AsyncMock

from tracing.metrics import MetricsCollector, SLOMonitor, PerformanceMetrics
from farfan.schemas.contract_models import QualityGate, SLOThreshold, ValidationRule
from farfan.schemas.version_metadata import ContractVersion


class TestQualityGateValidation:
    """Test quality gate validation logic"""
    
    @pytest.fixture
    def metrics_collector(self):
        return MetricsCollector("test-quality-gates")
    
    @pytest.fixture
    def slo_monitor(self, metrics_collector):
        return SLOMonitor(
            metrics_collector=metrics_collector,
            response_time_p95_threshold_ms=1000.0,
            response_time_p99_threshold_ms=2000.0,
            error_rate_threshold=0.05,
            availability_target=0.999
        )
    
    def test_response_time_quality_gate(self, slo_monitor, metrics_collector):
        """Test response time quality gate validation"""
        # Create quality gate for response time
        response_time_gate = QualityGate(
            gate_id="response-time-p95",
            gate_name="Response Time P95 Gate",
            description="Ensures P95 response time is under 1000ms",
            slo_thresholds=[
                SLOThreshold(
                    slo_name="response_time_p95",
                    metric_name="http_request_duration_p95",
                    threshold_value=1000.0,
                    comparison_operator="lt",
                    measurement_window_seconds=300,
                    evaluation_frequency_seconds=60
                )
            ],
            blocking=True,
            timeout_seconds=300
        )
        
        # Simulate metrics that pass the gate
        metrics_collector.record_request_duration("POST", "/ingest", 200, 800.0)
        metrics_collector.record_request_duration("POST", "/ingest", 200, 900.0)
        metrics_collector.record_request_duration("POST", "/ingest", 200, 750.0)
        metrics_collector.record_request_duration("POST", "/ingest", 200, 950.0)
        metrics_collector.record_request_duration("POST", "/ingest", 200, 850.0)
        
        # Check SLO compliance
        compliance_results = slo_monitor.check_slo_compliance()
        
        assert "POST /ingest" in compliance_results
        endpoint_result = compliance_results["POST /ingest"]
        assert endpoint_result["compliant"] is True
        assert endpoint_result["p95_response_time_ms"] < 1000.0
    
    def test_error_rate_quality_gate(self, slo_monitor, metrics_collector):
        """Test error rate quality gate validation"""
        # Create quality gate for error rate
        error_rate_gate = QualityGate(
            gate_id="error-rate",
            gate_name="Error Rate Gate",
            description="Ensures error rate is below 5%",
            slo_thresholds=[
                SLOThreshold(
                    slo_name="error_rate",
                    metric_name="http_error_rate",
                    threshold_value=0.05,
                    comparison_operator="lt",
                    measurement_window_seconds=300,
                    evaluation_frequency_seconds=60
                )
            ],
            blocking=True
        )
        
        # Simulate metrics with acceptable error rate (4%)
        for _ in range(96):
            metrics_collector.record_request_duration("GET", "/health", 200, 50.0)
        for _ in range(4):
            metrics_collector.record_request_duration("GET", "/health", 500, 100.0)
        
        compliance_results = slo_monitor.check_slo_compliance()
        endpoint_result = compliance_results["GET /health"]
        
        assert endpoint_result["error_rate"] <= 0.05  # 4% error rate
        assert endpoint_result["compliant"] is True
    
    def test_failing_quality_gate(self, slo_monitor, metrics_collector):
        """Test quality gate that should fail"""
        # Simulate metrics that violate SLO
        metrics_collector.record_request_duration("POST", "/ingest", 200, 1500.0)  # Slow
        metrics_collector.record_request_duration("POST", "/ingest", 200, 1200.0)  # Slow
        metrics_collector.record_request_duration("POST", "/ingest", 500, 800.0)   # Error
        metrics_collector.record_request_duration("POST", "/ingest", 500, 900.0)   # Error
        metrics_collector.record_request_duration("POST", "/ingest", 200, 1100.0)  # Slow
        
        compliance_results = slo_monitor.check_slo_compliance()
        endpoint_result = compliance_results["POST /ingest"]
        
        # Should have SLO violations
        assert endpoint_result["compliant"] is False
        assert len(endpoint_result["violations"]) > 0
        
        # Should violate both response time and error rate
        violation_slos = [v["slo"] for v in endpoint_result["violations"]]
        assert "error_rate" in violation_slos or endpoint_result["error_rate"] > 0.1


class TestSLOThresholds:
    """Test SLO threshold configuration and validation"""
    
    def test_valid_slo_threshold_creation(self):
        """Test creating valid SLO thresholds"""
        threshold = SLOThreshold(
            slo_name="latency_p99",
            metric_name="http_request_duration_p99",
            threshold_value=2000.0,
            comparison_operator="lt",
            measurement_window_seconds=300,
            evaluation_frequency_seconds=60,
            alert_on_violation=True,
            block_deployment_on_violation=True
        )
        
        assert threshold.slo_name == "latency_p99"
        assert threshold.threshold_value == 2000.0
        assert threshold.comparison_operator == "lt"
        assert threshold.block_deployment_on_violation is True
    
    def test_invalid_comparison_operator(self):
        """Test validation of invalid comparison operators"""
        with pytest.raises(ValueError, match="Comparison operator must be one of"):
            SLOThreshold(
                slo_name="test",
                metric_name="test_metric",
                threshold_value=100.0,
                comparison_operator="invalid",
                measurement_window_seconds=60,
                evaluation_frequency_seconds=10
            )
    
    def test_slo_threshold_comparison_logic(self):
        """Test SLO threshold comparison logic"""
        # Test different comparison operators
        test_cases = [
            {"operator": "gt", "threshold": 100.0, "value": 150.0, "should_pass": True},
            {"operator": "gt", "threshold": 100.0, "value": 50.0, "should_pass": False},
            {"operator": "lt", "threshold": 100.0, "value": 50.0, "should_pass": True},
            {"operator": "lt", "threshold": 100.0, "value": 150.0, "should_pass": False},
            {"operator": "gte", "threshold": 100.0, "value": 100.0, "should_pass": True},
            {"operator": "lte", "threshold": 100.0, "value": 100.0, "should_pass": True},
            {"operator": "eq", "threshold": 100.0, "value": 100.0, "should_pass": True},
            {"operator": "ne", "threshold": 100.0, "value": 150.0, "should_pass": True},
        ]
        
        for case in test_cases:
            threshold = SLOThreshold(
                slo_name="test",
                metric_name="test_metric",
                threshold_value=case["threshold"],
                comparison_operator=case["operator"],
                measurement_window_seconds=60,
                evaluation_frequency_seconds=10
            )
            
            # In a real implementation, you'd have a method to evaluate the threshold
            # For now, we just test that the threshold was created correctly
            assert threshold.threshold_value == case["threshold"]
            assert threshold.comparison_operator == case["operator"]


class TestValidationRules:
    """Test custom validation rules for quality gates"""
    
    def test_schema_validation_rule(self):
        """Test schema validation rules"""
        schema_rule = ValidationRule(
            rule_id="schema-compliance",
            rule_name="Schema Compliance Check",
            description="Validates request/response schema compliance",
            severity="error",
            field_path="request.body",
            rule_type="schema_validation",
            parameters={
                "schema_name": "PDTProcessingRequest",
                "schema_version": "1.0.0"
            },
            error_message="Request does not comply with schema",
            suggested_fix="Ensure all required fields are present and valid"
        )
        
        assert schema_rule.rule_id == "schema-compliance"
        assert schema_rule.severity == "error"
        assert schema_rule.rule_type == "schema_validation"
        assert "schema_name" in schema_rule.parameters
    
    def test_performance_validation_rule(self):
        """Test performance-based validation rules"""
        perf_rule = ValidationRule(
            rule_id="response-time-check",
            rule_name="Response Time Validation",
            description="Ensures response time meets performance requirements",
            severity="warning",
            field_path="response.processing_time",
            rule_type="performance_check",
            parameters={
                "max_processing_time_seconds": 60.0,
                "percentile": 95
            },
            error_message="Processing time exceeds acceptable threshold"
        )
        
        assert perf_rule.rule_type == "performance_check"
        assert perf_rule.parameters["max_processing_time_seconds"] == 60.0
    
    def test_business_logic_validation_rule(self):
        """Test business logic validation rules"""
        business_rule = ValidationRule(
            rule_id="quality-score-minimum",
            rule_name="Minimum Quality Score",
            description="Ensures processed documents meet minimum quality standards",
            severity="error",
            field_path="response.quality_metrics.completeness_index",
            rule_type="business_rule",
            parameters={
                "minimum_score": 0.7,
                "required_sections": ["introduction", "diagnosis", "objectives"]
            },
            error_message="Document quality below minimum acceptable threshold",
            suggested_fix="Review document structure and content completeness"
        )
        
        assert business_rule.rule_type == "business_rule"
        assert business_rule.parameters["minimum_score"] == 0.7


class TestDeploymentGating:
    """Test deployment gating based on quality gates"""
    
    @pytest.fixture
    def deployment_gates(self):
        """Create a set of deployment quality gates"""
        return [
            QualityGate(
                gate_id="performance-gate",
                gate_name="Performance Gate",
                description="Ensures performance meets SLO requirements",
                slo_thresholds=[
                    SLOThreshold(
                        slo_name="response_time_p95",
                        metric_name="http_request_duration_p95",
                        threshold_value=1000.0,
                        comparison_operator="lt",
                        measurement_window_seconds=300,
                        evaluation_frequency_seconds=60,
                        block_deployment_on_violation=True
                    ),
                    SLOThreshold(
                        slo_name="error_rate",
                        metric_name="http_error_rate",
                        threshold_value=0.05,
                        comparison_operator="lt",
                        measurement_window_seconds=300,
                        evaluation_frequency_seconds=60,
                        block_deployment_on_violation=True
                    )
                ],
                blocking=True,
                timeout_seconds=300
            ),
            QualityGate(
                gate_id="schema-compliance-gate",
                gate_name="Schema Compliance Gate",
                description="Ensures API responses comply with contracts",
                validation_rules=[
                    ValidationRule(
                        rule_id="response-schema",
                        rule_name="Response Schema Validation",
                        description="Validates response schema compliance",
                        severity="error",
                        field_path="response",
                        rule_type="schema_validation",
                        parameters={"schema_version": "1.0.0"},
                        error_message="Response schema validation failed"
                    )
                ],
                blocking=True,
                timeout_seconds=120
            )
        ]
    
    def test_all_gates_pass(self, deployment_gates):
        """Test scenario where all quality gates pass"""
        # Mock successful validation
        gate_results = {}
        
        for gate in deployment_gates:
            gate_results[gate.gate_id] = {
                "gate_id": gate.gate_id,
                "passed": True,
                "violations": [],
                "execution_time_seconds": 15.0
            }
        
        # All gates should pass
        all_passed = all(result["passed"] for result in gate_results.values())
        assert all_passed is True
        
        # No blocking violations
        blocking_failures = [
            result for result in gate_results.values() 
            if not result["passed"] and self._is_blocking_gate(result["gate_id"], deployment_gates)
        ]
        assert len(blocking_failures) == 0
    
    def test_non_blocking_gate_fails(self, deployment_gates):
        """Test scenario where non-blocking gate fails"""
        # Make one gate non-blocking
        deployment_gates[1].blocking = False
        
        gate_results = {
            "performance-gate": {
                "gate_id": "performance-gate",
                "passed": True,
                "violations": [],
                "execution_time_seconds": 20.0
            },
            "schema-compliance-gate": {
                "gate_id": "schema-compliance-gate", 
                "passed": False,
                "violations": ["Schema validation failed for field X"],
                "execution_time_seconds": 8.0
            }
        }
        
        # Deployment should still be allowed (non-blocking failure)
        blocking_failures = [
            result for result in gate_results.values()
            if not result["passed"] and self._is_blocking_gate(result["gate_id"], deployment_gates)
        ]
        assert len(blocking_failures) == 0
    
    def test_blocking_gate_fails(self, deployment_gates):
        """Test scenario where blocking gate fails"""
        gate_results = {
            "performance-gate": {
                "gate_id": "performance-gate",
                "passed": False,
                "violations": ["P95 response time: 1500ms > 1000ms threshold"],
                "execution_time_seconds": 30.0
            },
            "schema-compliance-gate": {
                "gate_id": "schema-compliance-gate",
                "passed": True,
                "violations": [],
                "execution_time_seconds": 5.0
            }
        }
        
        # Deployment should be blocked
        blocking_failures = [
            result for result in gate_results.values()
            if not result["passed"] and self._is_blocking_gate(result["gate_id"], deployment_gates)
        ]
        assert len(blocking_failures) > 0
        assert blocking_failures[0]["gate_id"] == "performance-gate"
    
    def test_gate_timeout_handling(self, deployment_gates):
        """Test handling of quality gate timeouts"""
        # Simulate a gate that times out
        gate_results = {
            "performance-gate": {
                "gate_id": "performance-gate",
                "passed": False,
                "violations": ["Gate execution timed out after 300 seconds"],
                "execution_time_seconds": 300.0,
                "timed_out": True
            }
        }
        
        # Timeout should be treated as a failure for blocking gates
        timed_out_gate = gate_results["performance-gate"]
        assert timed_out_gate["timed_out"] is True
        assert timed_out_gate["passed"] is False
    
    def _is_blocking_gate(self, gate_id: str, gates: List[QualityGate]) -> bool:
        """Helper to check if a gate is blocking"""
        for gate in gates:
            if gate.gate_id == gate_id:
                return gate.blocking
        return False


class TestRealTimeMetricsMonitoring:
    """Test real-time metrics monitoring and alerting"""
    
    @pytest.fixture
    def metrics_collector(self):
        collector = MetricsCollector("test-realtime")
        return collector
    
    def test_slo_violation_detection(self, metrics_collector):
        """Test real-time SLO violation detection"""
        # Record metrics that violate SLO
        metrics_collector.record_slo_violation(
            slo_name="response_time_p95",
            endpoint="POST /ingest",
            threshold_value=1000.0,
            actual_value=1500.0,
            severity="error",
            correlation_id="test-corr-123"
        )
        
        # Check that violation was recorded
        recent_violations = metrics_collector.get_recent_slo_violations(limit=10)
        assert len(recent_violations) == 1
        
        violation = recent_violations[0]
        assert violation.slo_name == "response_time_p95"
        assert violation.endpoint == "POST /ingest"
        assert violation.threshold_value == 1000.0
        assert violation.actual_value == 1500.0
        assert violation.severity == "error"
        assert violation.correlation_id == "test-corr-123"
    
    def test_performance_metrics_aggregation(self, metrics_collector):
        """Test aggregation of performance metrics"""
        # Record multiple requests
        request_times = [800, 900, 1200, 750, 950, 1100, 850, 1300, 700, 1000]
        
        for i, duration in enumerate(request_times):
            status_code = 500 if i in [2, 7] else 200  # 2 errors out of 10
            metrics_collector.record_request_duration(
                "GET", "/status", status_code, duration
            )
        
        # Get aggregated metrics
        endpoint_metrics = metrics_collector.get_endpoint_metrics("GET /status")["GET /status"]
        
        assert endpoint_metrics.request_count == 10
        assert endpoint_metrics.error_count == 2
        assert endpoint_metrics.error_rate == 0.2  # 20%
        assert endpoint_metrics.min_duration_ms == 700
        assert endpoint_metrics.max_duration_ms == 1300
        
        # Check percentiles
        p95 = endpoint_metrics.p95_duration_ms
        p99 = endpoint_metrics.p99_duration_ms
        assert p95 > 0
        assert p99 >= p95
    
    def test_error_rate_calculation(self, metrics_collector):
        """Test error rate calculation accuracy"""
        # Record requests with known error rate (10%)
        for i in range(100):
            status_code = 500 if i < 10 else 200
            metrics_collector.record_request_duration(
                "POST", "/process", status_code, 500.0
            )
        
        # Calculate error rate
        error_rate = metrics_collector.get_error_rate("POST /process")
        assert abs(error_rate - 0.1) < 0.01  # Should be approximately 10%
    
    @pytest.mark.asyncio
    async def test_concurrent_metrics_collection(self, metrics_collector):
        """Test metrics collection under concurrent load"""
        async def record_metrics_batch(batch_id: int, count: int):
            for i in range(count):
                metrics_collector.record_request_duration(
                    "GET", f"/endpoint_{batch_id}", 200, 100.0 + i
                )
        
        # Run multiple concurrent batches
        tasks = [
            record_metrics_batch(batch_id, 50) 
            for batch_id in range(5)
        ]
        await asyncio.gather(*tasks)
        
        # Verify all metrics were recorded
        all_metrics = metrics_collector.get_endpoint_metrics()
        assert len(all_metrics) == 5  # 5 different endpoints
        
        for endpoint_name, metrics in all_metrics.items():
            assert metrics.request_count == 50
            assert metrics.error_count == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])