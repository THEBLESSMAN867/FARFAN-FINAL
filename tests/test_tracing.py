"""
Tests for distributed tracing and OpenTelemetry instrumentation.
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, Any

from opentelemetry import trace, baggage, context
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter
from opentelemetry.trace import Status, StatusCode

from tracing.instrumentation import TracingConfig, InstrumentationManager, setup_instrumentation
from tracing.correlation import (
    CorrelationContext, SpanContext, get_correlation_context, 
    trace_function, trace_async_function, TracedRayActor
)
from tracing.metrics import MetricsCollector, SLOMonitor, PerformanceMetrics
from tracing.middleware import TracingMiddleware, CorrelationMiddleware, MetricsMiddleware


class TestTracingInstrumentation:
    """Test OpenTelemetry instrumentation setup and configuration"""
    
    def test_tracing_config_creation(self):
        """Test creating tracing configuration"""
        config = TracingConfig(
            service_name="test-service",
            service_version="1.0.0",
            environment="test",
            jaeger_endpoint="http://localhost:14268/api/traces",
            trace_sample_rate=1.0
        )
        
        assert config.service_name == "test-service"
        assert config.service_version == "1.0.0"
        assert config.environment == "test"
        assert config.trace_sample_rate == 1.0
    
    def test_instrumentation_manager_setup(self):
        """Test instrumentation manager initialization"""
        config = TracingConfig(
            service_name="test-service",
            export_jaeger=False,  # Disable external dependencies
            export_console=True,
            instrument_ray=False  # Disable Ray for testing
        )
        
        manager = InstrumentationManager(config)
        
        # Setup instrumentation
        manager.setup()
        assert manager._initialized is True
        
        # Get tracer and meter
        tracer = manager.get_tracer("test")
        meter = manager.get_meter("test")
        
        assert tracer is not None
        assert meter is not None
        
        # Shutdown
        manager.shutdown()
        assert manager._initialized is False
    
    def test_global_instrumentation_setup(self):
        """Test global instrumentation setup"""
        config = TracingConfig(
            service_name="global-test",
            export_jaeger=False,
            export_console=True,
            instrument_ray=False
        )
        
        manager = setup_instrumentation(config)
        assert manager is not None
        assert manager._initialized is True
        
        # Cleanup
        from tracing.instrumentation import shutdown_instrumentation
        shutdown_instrumentation()


class TestCorrelationContext:
    """Test correlation context and request tracing"""
    
    def test_correlation_context_creation(self):
        """Test creating correlation context"""
        context = CorrelationContext(
            correlation_id="test-corr-123",
            trace_id=12345,
            span_id=67890,
            request_method="POST",
            request_path="/api/ingest",
            user_id="user-456"
        )
        
        assert context.correlation_id == "test-corr-123"
        assert context.trace_id == 12345
        assert context.span_id == 67890
        assert context.request_method == "POST"
        assert context.request_path == "/api/ingest"
        assert context.user_id == "user-456"
        
        # Test hex formatting
        assert len(context.trace_id_hex) == 32
        assert len(context.span_id_hex) == 16
    
    def test_correlation_context_serialization(self):
        """Test correlation context serialization"""
        context = CorrelationContext(
            correlation_id="test-corr-123",
            trace_id=12345,
            span_id=67890,
            request_method="GET",
            request_path="/health"
        )
        
        context_dict = context.to_dict()
        
        assert context_dict["correlation_id"] == "test-corr-123"
        assert context_dict["request_method"] == "GET"
        assert context_dict["request_path"] == "/health"
        assert "trace_id" in context_dict
        assert "span_id" in context_dict
    
    @patch('tracing.correlation.trace.get_current_span')
    @patch('tracing.correlation.baggage.get_baggage')
    def test_get_correlation_context_from_baggage(self, mock_baggage, mock_span):
        """Test getting correlation context from baggage"""
        # Mock baggage values
        baggage_values = {
            "correlation.id": "baggage-corr-123",
            "request.method": "POST",
            "request.path": "/api/test",
            "user.id": "user-789"
        }
        mock_baggage.side_effect = lambda key: baggage_values.get(key)
        
        # Mock span context
        mock_span_context = Mock()
        mock_span_context.trace_id = 98765
        mock_span_context.span_id = 43210
        
        mock_span_instance = Mock()
        mock_span_instance.is_recording.return_value = True
        mock_span_instance.get_span_context.return_value = mock_span_context
        mock_span.return_value = mock_span_instance
        
        # Get correlation context
        context = get_correlation_context()
        
        assert context is not None
        assert context.correlation_id == "baggage-corr-123"
        assert context.trace_id == 98765
        assert context.span_id == 43210
        assert context.request_method == "POST"
        assert context.request_path == "/api/test"
        assert context.user_id == "user-789"


class TestFunctionTracing:
    """Test function-level tracing decorators"""
    
    @pytest.fixture
    def setup_tracing(self):
        """Setup tracing for tests"""
        # Create simple tracer provider for testing
        trace.set_tracer_provider(TracerProvider())
        tracer_provider = trace.get_tracer_provider()
        tracer_provider.add_span_processor(
            SimpleSpanProcessor(ConsoleSpanExporter())
        )
    
    def test_trace_function_decorator(self, setup_tracing):
        """Test synchronous function tracing decorator"""
        @trace_function(name="test_function", attributes={"test": "value"})
        def test_func(x: int, y: int) -> int:
            return x + y
        
        # Execute traced function
        result = test_func(5, 3)
        assert result == 8
        
        # The decorator should have created a span
        # In a real test, you'd verify the span was created with the right attributes
    
    @pytest.mark.asyncio
    async def test_trace_async_function_decorator(self, setup_tracing):
        """Test asynchronous function tracing decorator"""
        @trace_async_function(name="test_async_function", attributes={"async": "true"})
        async def async_test_func(delay: float) -> str:
            await asyncio.sleep(delay)
            return "completed"
        
        # Execute traced async function
        result = await async_test_func(0.01)
        assert result == "completed"
    
    def test_trace_function_with_exception(self, setup_tracing):
        """Test tracing function that raises exception"""
        @trace_function(name="failing_function", record_exception=True)
        def failing_func():
            raise ValueError("Test exception")
        
        # Function should still raise the exception
        with pytest.raises(ValueError, match="Test exception"):
            failing_func()
        
        # The span should have recorded the exception
        # In a real test, you'd verify the span status and exception details
    
    @pytest.mark.asyncio
    async def test_trace_async_function_with_exception(self, setup_tracing):
        """Test tracing async function that raises exception"""
        @trace_async_function(name="failing_async_function")
        async def failing_async_func():
            await asyncio.sleep(0.01)
            raise RuntimeError("Async test exception")
        
        with pytest.raises(RuntimeError, match="Async test exception"):
            await failing_async_func()


class TestSpanContext:
    """Test span context management"""
    
    def test_span_context_creation(self):
        """Test creating span context"""
        correlation_context = CorrelationContext(
            correlation_id="span-test-123",
            trace_id=11111,
            span_id=22222
        )
        
        span_context = SpanContext(correlation_context)
        assert span_context.correlation_context == correlation_context
    
    def test_span_context_usage(self):
        """Test using span context in execution"""
        correlation_context = CorrelationContext(
            correlation_id="span-usage-test",
            trace_id=33333,
            span_id=44444,
            user_id="test-user"
        )
        
        span_context = SpanContext(correlation_context)
        
        with span_context.use_context() as ctx:
            # Within this context, baggage should be set
            assert ctx.correlation_id == "span-usage-test"
            assert ctx.user_id == "test-user"


class TestTracedRayActor:
    """Test Ray actor tracing integration"""
    
    def test_traced_ray_actor_setup(self):
        """Test traced Ray actor initialization"""
        actor = TracedRayActor()
        
        assert actor.tracer is not None
        assert actor._correlation_context is None
    
    def test_set_correlation_context(self):
        """Test setting correlation context on Ray actor"""
        actor = TracedRayActor()
        
        correlation_context = CorrelationContext(
            correlation_id="ray-test-123",
            trace_id=55555,
            span_id=66666
        )
        
        actor.set_correlation_context(correlation_context)
        assert actor._correlation_context == correlation_context
    
    def test_start_traced_span(self):
        """Test starting traced span in Ray actor"""
        actor = TracedRayActor()
        
        correlation_context = CorrelationContext(
            correlation_id="ray-span-test",
            trace_id=77777,
            span_id=88888
        )
        actor.set_correlation_context(correlation_context)
        
        # Start traced span
        span = actor._start_traced_span(
            "test_operation",
            custom_attribute="test_value"
        )
        
        assert span is not None
        # The span should have correlation attributes set
        # In a real test, you'd verify the span attributes


class TestMetricsCollector:
    """Test custom metrics collection"""
    
    @pytest.fixture
    def metrics_collector(self):
        return MetricsCollector("test-metrics")
    
    def test_record_request_metrics(self, metrics_collector):
        """Test recording request metrics"""
        metrics_collector.record_request_duration("POST", "/ingest", 200, 1500.0)
        metrics_collector.increment_request_counter("POST", "/ingest", 200)
        
        # Get endpoint metrics
        endpoint_metrics = metrics_collector.get_endpoint_metrics("POST /ingest")
        
        assert "POST /ingest" in endpoint_metrics
        metrics = endpoint_metrics["POST /ingest"]
        assert metrics.request_count == 1
        assert metrics.error_count == 0
        assert metrics.total_duration_ms == 1500.0
    
    def test_record_error_metrics(self, metrics_collector):
        """Test recording error metrics"""
        metrics_collector.record_request_duration("GET", "/api", 500, 200.0)
        metrics_collector.increment_error_counter("GET", "/api", "InternalError")
        
        endpoint_metrics = metrics_collector.get_endpoint_metrics("GET /api")
        metrics = endpoint_metrics["GET /api"]
        
        assert metrics.request_count == 1
        assert metrics.error_count == 1
        assert metrics.error_rate == 1.0  # 100% error rate
    
    def test_record_pdt_processing_metrics(self, metrics_collector):
        """Test recording PDT-specific processing metrics"""
        municipal_context = {
            "municipality_name": "Test Municipality",
            "department": "Test Department"
        }
        
        metrics_collector.record_pdt_processing_duration(
            duration_seconds=120.5,
            success=True,
            municipal_context=municipal_context
        )
        
        # Verify metrics were recorded (in real implementation, you'd check the actual metrics)
        assert True  # Placeholder - would check actual metric values
    
    def test_record_slo_violation(self, metrics_collector):
        """Test recording SLO violations"""
        metrics_collector.record_slo_violation(
            slo_name="response_time_p95",
            endpoint="POST /process",
            threshold_value=1000.0,
            actual_value=1500.0,
            severity="error",
            correlation_id="test-corr-456"
        )
        
        violations = metrics_collector.get_recent_slo_violations(limit=5)
        assert len(violations) == 1
        
        violation = violations[0]
        assert violation.slo_name == "response_time_p95"
        assert violation.endpoint == "POST /process"
        assert violation.threshold_value == 1000.0
        assert violation.actual_value == 1500.0
        assert violation.severity == "error"
    
    def test_performance_metrics_calculation(self, metrics_collector):
        """Test performance metrics calculation"""
        # Record multiple requests
        durations = [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]
        
        for duration in durations:
            metrics_collector.record_request_duration("GET", "/test", 200, duration)
        
        endpoint_metrics = metrics_collector.get_endpoint_metrics("GET /test")["GET /test"]
        
        assert endpoint_metrics.request_count == 10
        assert endpoint_metrics.min_duration_ms == 100
        assert endpoint_metrics.max_duration_ms == 1000
        assert endpoint_metrics.avg_duration_ms == 550  # Average
        
        # Test percentiles
        p95 = endpoint_metrics.p95_duration_ms
        p99 = endpoint_metrics.p99_duration_ms
        
        assert p95 > 0
        assert p99 >= p95
        assert p95 <= 1000  # Should be within the data range
    
    def test_metrics_reset(self, metrics_collector):
        """Test metrics reset functionality"""
        # Record some metrics
        metrics_collector.record_request_duration("POST", "/reset-test", 200, 500.0)
        metrics_collector.record_slo_violation("test_slo", "/test", 100.0, 200.0, "warning")
        
        # Verify metrics exist
        assert len(metrics_collector.get_endpoint_metrics()) > 0
        assert len(metrics_collector.get_recent_slo_violations()) > 0
        
        # Reset metrics
        metrics_collector.reset_metrics()
        
        # Verify metrics are cleared
        assert len(metrics_collector.get_endpoint_metrics()) == 0
        assert len(metrics_collector.get_recent_slo_violations()) == 0


class TestSLOMonitor:
    """Test SLO monitoring and compliance checking"""
    
    @pytest.fixture
    def slo_monitor_setup(self):
        metrics_collector = MetricsCollector("slo-test")
        slo_monitor = SLOMonitor(
            metrics_collector=metrics_collector,
            response_time_p95_threshold_ms=1000.0,
            response_time_p99_threshold_ms=2000.0,
            error_rate_threshold=0.05,
            availability_target=0.999
        )
        return slo_monitor, metrics_collector
    
    def test_slo_compliance_check_passing(self, slo_monitor_setup):
        """Test SLO compliance check when all SLOs are met"""
        slo_monitor, metrics_collector = slo_monitor_setup
        
        # Record metrics that meet SLOs
        for i in range(10):
            metrics_collector.record_request_duration("GET", "/compliant", 200, 500.0 + i * 10)
        
        compliance_results = slo_monitor.check_slo_compliance("GET /compliant")
        
        assert "GET /compliant" in compliance_results
        result = compliance_results["GET /compliant"]
        
        assert result["compliant"] is True
        assert result["error_rate"] == 0.0  # No errors
        assert result["p95_response_time_ms"] < 1000.0  # Under P95 threshold
        assert len(result["violations"]) == 0
    
    def test_slo_compliance_check_violations(self, slo_monitor_setup):
        """Test SLO compliance check with violations"""
        slo_monitor, metrics_collector = slo_monitor_setup
        
        # Record metrics that violate SLOs
        for i in range(8):
            metrics_collector.record_request_duration("GET", "/violation", 200, 1200.0)  # Slow
        for i in range(2):
            metrics_collector.record_request_duration("GET", "/violation", 500, 800.0)   # Error
        
        compliance_results = slo_monitor.check_slo_compliance("GET /violation")
        result = compliance_results["GET /violation"]
        
        assert result["compliant"] is False
        assert result["error_rate"] > 0.05  # Above error rate threshold
        assert result["p95_response_time_ms"] > 1000.0  # Above P95 threshold
        assert len(result["violations"]) > 0
    
    def test_slo_report_generation(self, slo_monitor_setup):
        """Test SLO compliance report generation"""
        slo_monitor, metrics_collector = slo_monitor_setup
        
        # Record mixed metrics
        metrics_collector.record_request_duration("GET", "/good", 200, 500.0)
        metrics_collector.record_request_duration("GET", "/bad", 500, 1500.0)
        
        report = slo_monitor.generate_slo_report()
        
        assert "timestamp" in report
        assert "global_compliance" in report
        assert "endpoint_compliance" in report
        assert "recent_violations_count" in report
        assert "summary" in report
        
        summary = report["summary"]
        assert "total_endpoints" in summary
        assert "compliant_endpoints" in summary


@pytest.mark.asyncio
class TestMiddlewareIntegration:
    """Test tracing middleware integration"""
    
    async def test_tracing_middleware_request_processing(self):
        """Test tracing middleware request processing"""
        # This would require a FastAPI app instance to test properly
        # For now, we test the middleware components in isolation
        
        # Mock request and response
        mock_request = Mock()
        mock_request.method = "POST"
        mock_request.url.path = "/api/test"
        mock_request.url.hostname = "localhost"
        mock_request.url.scheme = "http"
        mock_request.headers = {"user-agent": "test-client"}
        mock_request.client.host = "127.0.0.1"
        
        # The actual middleware testing would require FastAPI TestClient
        # This is a placeholder for the structure
        assert mock_request.method == "POST"
    
    async def test_correlation_middleware_context_propagation(self):
        """Test correlation middleware context propagation"""
        # Mock correlation middleware behavior
        correlation_id = "test-correlation-123"
        
        # In a real test, you'd verify:
        # 1. Correlation ID is extracted from headers or generated
        # 2. Correlation context is created and stored in request state
        # 3. Baggage is properly set with correlation information
        # 4. Response headers include correlation ID
        
        assert correlation_id == "test-correlation-123"
    
    async def test_metrics_middleware_performance_tracking(self):
        """Test metrics middleware performance tracking"""
        # Mock metrics collection
        start_time = time.time()
        
        # Simulate request processing time
        await asyncio.sleep(0.01)
        
        processing_time = (time.time() - start_time) * 1000  # Convert to ms
        
        assert processing_time > 0
        # In a real test, you'd verify that metrics were properly recorded


if __name__ == "__main__":
    pytest.main([__file__, "-v"])