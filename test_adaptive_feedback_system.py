"""
Comprehensive test suite for the adaptive feedback control system
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta

from adaptive_feedback_system import (
    MetricsCollector,
    DecisionEngine,
    AdaptiveController, 
    StreamProcessor,
    FeedbackLoop
)
from adaptive_feedback_system.decision_engine import (
    ThresholdConfiguration,
    ScalingAction,
    MetricTrend
)
from adaptive_feedback_system.feedback_loop import FeedbackLoopConfiguration
from adaptive_feedback_integration import AdaptiveFeedbackIntegration


class TestMetricsCollector:
    """Test suite for MetricsCollector"""
    
    @pytest.fixture
    async def metrics_collector(self):
        """Create metrics collector for testing"""
        collector = MetricsCollector(
            redis_url="redis://localhost:6379",
            enable_prometheus=False,  # Disable for testing
            collection_interval=1.0
        )
        yield collector
        await collector.stop_collection()
        
    @pytest.mark.asyncio
    async def test_metrics_collection_initialization(self, metrics_collector):
        """Test metrics collector initialization"""
        # Should initialize without errors
        await metrics_collector.initialize()
        
        # Check that collection is active
        assert metrics_collector._collection_active
        
    @pytest.mark.asyncio
    async def test_processing_event_recording(self, metrics_collector):
        """Test processing event recording"""
        await metrics_collector.initialize()
        
        # Record processing events
        doc_id = "test_doc_1"
        metrics_collector.record_processing_start(doc_id)
        
        # Wait a bit then record success
        await asyncio.sleep(0.1)
        metrics_collector.record_processing_success(doc_id)
        
        # Check that events were recorded
        assert len(metrics_collector.processing_times) > 0
        assert len(metrics_collector.processing_success) > 0
        
    @pytest.mark.asyncio
    async def test_error_recording(self, metrics_collector):
        """Test error recording"""
        await metrics_collector.initialize()
        
        # Record error
        metrics_collector.record_processing_error("test_doc_error", "validation_error")
        
        # Check error was recorded
        assert len(metrics_collector.processing_errors) > 0
        
    @pytest.mark.asyncio
    async def test_recent_metrics_retrieval(self, metrics_collector):
        """Test retrieval of recent metrics"""
        await metrics_collector.initialize()
        
        # Let collector run for a bit to gather metrics
        await asyncio.sleep(2)
        
        # Get recent metrics
        recent_system = metrics_collector.get_recent_metrics('system', minutes=1)
        recent_processing = metrics_collector.get_recent_metrics('processing', minutes=1)
        
        # Should have some metrics
        assert isinstance(recent_system, list)
        assert isinstance(recent_processing, list)


class TestDecisionEngine:
    """Test suite for DecisionEngine"""
    
    @pytest.fixture
    def decision_engine(self):
        """Create decision engine for testing"""
        thresholds = ThresholdConfiguration(
            cpu_high_threshold=0.8,
            memory_high_threshold=0.85,
            latency_p95_threshold=5000,
            error_rate_threshold=5.0,
            min_workers=1,
            max_workers=10
        )
        return DecisionEngine(thresholds=thresholds)
        
    def test_threshold_validation(self):
        """Test threshold configuration validation"""
        # Valid configuration
        valid_config = ThresholdConfiguration()
        assert valid_config.validate()
        
        # Invalid configuration (high < low)
        invalid_config = ThresholdConfiguration(
            cpu_high_threshold=0.5,
            cpu_low_threshold=0.8
        )
        assert not invalid_config.validate()
        
    def test_ema_updates(self, decision_engine):
        """Test exponential moving average updates"""
        # Update with metrics
        metrics = {
            'system': {
                'cpu_usage': 0.6,
                'memory_usage': 0.4
            },
            'processing': {
                'throughput': 2.0,
                'latency_p95': 3000,
                'error_rate': 2.0
            }
        }
        
        decision_engine.update_metrics(metrics)
        
        # Check that EMAs were updated
        assert decision_engine.emas['cpu_usage'].get_value() is not None
        assert decision_engine.emas['throughput'].get_value() is not None
        
    def test_scaling_decision_generation(self, decision_engine):
        """Test scaling decision generation"""
        # Simulate high resource usage
        for _ in range(5):
            metrics = {
                'system': {
                    'cpu_usage': 0.9,  # High CPU
                    'memory_usage': 0.7
                },
                'processing': {
                    'throughput': 0.1,  # Low throughput
                    'latency_p95': 8000,  # High latency
                    'error_rate': 1.0
                }
            }
            decision_engine.update_metrics(metrics)
            
        # Generate decision
        decision = decision_engine.generate_scaling_decision()
        
        # Should recommend scaling up
        assert decision.action == ScalingAction.SCALE_UP
        assert decision.target_workers > decision_engine.current_workers
        assert decision.confidence > 0.5
        assert len(decision.reasons) > 0
        
    def test_scale_down_decision(self, decision_engine):
        """Test scale down decision generation"""
        # Set current workers to more than minimum
        decision_engine.current_workers = 5
        
        # Simulate low resource usage
        for _ in range(5):
            metrics = {
                'system': {
                    'cpu_usage': 0.2,  # Low CPU
                    'memory_usage': 0.3  # Low memory
                },
                'processing': {
                    'throughput': 1.0,
                    'latency_p95': 1000,  # Low latency
                    'error_rate': 0.5
                }
            }
            decision_engine.update_metrics(metrics)
            
        decision = decision_engine.generate_scaling_decision()
        
        # Should recommend scaling down or maintaining
        assert decision.action in [ScalingAction.SCALE_DOWN, ScalingAction.MAINTAIN]
        
    def test_emergency_scaling(self, decision_engine):
        """Test emergency scaling conditions"""
        # Simulate resource exhaustion
        metrics = {
            'system': {
                'cpu_usage': 0.98,  # Critical CPU
                'memory_usage': 0.97  # Critical memory
            },
            'processing': {
                'throughput': 0.05,
                'latency_p95': 20000,
                'error_rate': 15.0
            }
        }
        
        decision_engine.update_metrics(metrics)
        decision = decision_engine.generate_scaling_decision()
        
        # Should trigger emergency response
        assert decision.action == ScalingAction.EMERGENCY_SCALE_DOWN
        assert decision.confidence >= 0.8


class TestAdaptiveController:
    """Test suite for AdaptiveController"""
    
    @pytest.fixture
    async def adaptive_controller(self):
        """Create adaptive controller for testing"""
        controller = AdaptiveController(
            min_workers=1,
            max_workers=5,
            adjustment_cooldown=1.0  # Short cooldown for testing
        )
        yield controller
        await controller.shutdown()
        
    @pytest.mark.asyncio
    async def test_controller_initialization(self, adaptive_controller):
        """Test controller initialization"""
        # Mock Ray initialization to avoid actual cluster setup
        with patch('ray.is_initialized', return_value=False), \
             patch('ray.init'), \
             patch('ray.remote') as mock_remote:
            
            mock_remote.return_value.remote.return_value = "mock_worker"
            await adaptive_controller.initialize()
            
        assert adaptive_controller.is_active
        
    @pytest.mark.asyncio
    async def test_scaling_decision_application(self, adaptive_controller):
        """Test application of scaling decisions"""
        # Mock Ray operations
        with patch('ray.is_initialized', return_value=True), \
             patch.object(adaptive_controller.worker_pool, 'scale_workers', 
                         return_value=True) as mock_scale:
            
            await adaptive_controller.initialize()
            
            # Create a scaling decision
            from adaptive_feedback_system.decision_engine import ScalingDecision
            decision = ScalingDecision(
                action=ScalingAction.SCALE_UP,
                target_workers=3,
                target_window_size=15,
                target_frequency=1.5,
                confidence=0.8,
                reasons=["High CPU usage"]
            )
            
            # Apply the decision
            success = await adaptive_controller.apply_scaling_decision(decision)
            
            assert success
            mock_scale.assert_called_once()
            
    @pytest.mark.asyncio
    async def test_cooldown_enforcement(self, adaptive_controller):
        """Test that cooldown period is enforced"""
        with patch('ray.is_initialized', return_value=True):
            await adaptive_controller.initialize()
            
            from adaptive_feedback_system.decision_engine import ScalingDecision
            decision = ScalingDecision(
                action=ScalingAction.SCALE_UP,
                target_workers=3,
                target_window_size=15,
                target_frequency=1.5,
                confidence=0.8,
                reasons=["Test scaling"]
            )
            
            # Apply decision twice in quick succession
            with patch.object(adaptive_controller.worker_pool, 'scale_workers', 
                             return_value=True):
                success1 = await adaptive_controller.apply_scaling_decision(decision)
                success2 = await adaptive_controller.apply_scaling_decision(decision)
                
                # First should succeed, second should be deferred due to cooldown
                assert success1
                assert not success2


class TestStreamProcessor:
    """Test suite for StreamProcessor"""
    
    @pytest.fixture
    async def stream_processor(self):
        """Create stream processor for testing (without Kafka)"""
        processor = StreamProcessor(
            enable_kafka=False  # Use in-memory mode for testing
        )
        yield processor
        await processor.shutdown()
        
    @pytest.mark.asyncio
    async def test_stream_processor_initialization(self, stream_processor):
        """Test stream processor initialization"""
        await stream_processor.initialize()
        assert stream_processor.is_running
        
    @pytest.mark.asyncio
    async def test_event_publishing(self, stream_processor):
        """Test event publishing to stream"""
        await stream_processor.initialize()
        
        # Publish a metrics event
        success = await stream_processor.publish_metrics_event({
            'cpu_usage': 0.5,
            'memory_usage': 0.4
        })
        
        assert success
        assert len(stream_processor.event_buffer) > 0
        
    @pytest.mark.asyncio
    async def test_backpressure_detection(self, stream_processor):
        """Test backpressure detection"""
        await stream_processor.initialize()
        
        # Simulate high queue depth and latency
        metrics = {
            'queue_depth': 60,  # Above threshold
            'latency_p95': 8000,  # Above threshold
            'error_rate': 12.0  # Above threshold
        }
        
        stream_processor.backpressure_detector.update_metrics(metrics)
        status = stream_processor.get_backpressure_status()
        
        assert status['detected']
        assert status['severity'] > 0.5
        
    @pytest.mark.asyncio
    async def test_event_handler_registration(self, stream_processor):
        """Test event handler registration and execution"""
        await stream_processor.initialize()
        
        handler_called = False
        test_event_data = None
        
        def test_handler(event_data):
            nonlocal handler_called, test_event_data
            handler_called = True
            test_event_data = event_data
            
        # Register handler
        stream_processor.add_event_handler('metrics', test_handler)
        
        # Publish event that should trigger handler
        await stream_processor.publish_metrics_event({'test': 'data'})
        
        # Wait for processing
        await asyncio.sleep(0.2)
        
        # Handler should have been called
        assert handler_called
        assert test_event_data is not None


class TestFeedbackLoop:
    """Test suite for FeedbackLoop integration"""
    
    @pytest.fixture
    async def feedback_loop(self):
        """Create feedback loop for testing"""
        config = FeedbackLoopConfiguration(
            feedback_interval=1.0,  # Fast interval for testing
            enable_stream_processing=False,  # Disable for testing
            enable_prometheus=False
        )
        loop = FeedbackLoop(config)
        yield loop
        await loop.shutdown()
        
    @pytest.mark.asyncio
    async def test_feedback_loop_initialization(self, feedback_loop):
        """Test feedback loop initialization"""
        # Mock components
        with patch.object(feedback_loop.metrics_collector, 'initialize'), \
             patch.object(feedback_loop.adaptive_controller, 'initialize'):
            
            await feedback_loop.initialize()
            
        # Should be initialized but not running yet
        assert not feedback_loop.is_running
        
    @pytest.mark.asyncio
    async def test_feedback_loop_execution(self, feedback_loop):
        """Test feedback loop execution cycle"""
        # Mock all component operations
        with patch.object(feedback_loop.metrics_collector, 'initialize'), \
             patch.object(feedback_loop.adaptive_controller, 'initialize'), \
             patch.object(feedback_loop, '_collect_current_metrics', 
                         return_value={'system': {'cpu_usage': 0.5}}), \
             patch.object(feedback_loop.adaptive_controller, 'apply_scaling_decision',
                         return_value=True):
            
            await feedback_loop.initialize()
            await feedback_loop.start()
            
            # Let it run for one cycle
            await asyncio.sleep(1.5)
            
            # Should have executed at least one cycle
            assert len(feedback_loop.cycle_metrics) > 0
            
        await feedback_loop.stop()
        
    @pytest.mark.asyncio
    async def test_processing_event_recording(self, feedback_loop):
        """Test processing event recording"""
        with patch.object(feedback_loop.metrics_collector, 'initialize'), \
             patch.object(feedback_loop.adaptive_controller, 'initialize'):
            
            await feedback_loop.initialize()
            
            # Record processing events
            await feedback_loop.record_processing_event("doc1", "started")
            await feedback_loop.record_processing_event("doc1", "completed", 2.5)
            
            # Events should be recorded (even if components are mocked)
            # This tests the integration layer


class TestAdaptiveFeedbackIntegration:
    """Test suite for AdaptiveFeedbackIntegration"""
    
    @pytest.fixture
    def integration(self):
        """Create integration instance for testing"""
        return AdaptiveFeedbackIntegration()
        
    @pytest.mark.asyncio
    async def test_integration_initialization(self, integration):
        """Test integration initialization"""
        # Mock the settings to enable adaptive feedback
        with patch.object(integration, 'settings') as mock_settings:
            mock_settings.adaptive_feedback.enable_adaptive_feedback = True
            mock_settings.adaptive_feedback.cpu_high_threshold = 0.8
            mock_settings.adaptive_feedback.memory_high_threshold = 0.85
            mock_settings.adaptive_feedback.latency_p95_threshold = 5000
            mock_settings.adaptive_feedback.error_rate_threshold = 5.0
            mock_settings.adaptive_feedback.feedback_interval = 10.0
            mock_settings.adaptive_feedback.decision_cooldown = 30.0
            mock_settings.adaptive_feedback.kafka_servers = "localhost:9092"
            mock_settings.adaptive_feedback.enable_emergency_scaling = True
            mock_settings.adaptive_feedback.max_scaling_events_per_hour = 10
            mock_settings.processing.max_workers = 5
            
            # Mock feedback loop initialization
            with patch('adaptive_feedback_integration.FeedbackLoop') as mock_feedback_loop:
                mock_instance = AsyncMock()
                mock_feedback_loop.return_value = mock_instance
                
                success = await integration.initialize()
                
                assert success
                assert integration.is_initialized
                mock_instance.initialize.assert_called_once()
                
    @pytest.mark.asyncio
    async def test_document_processing_tracking(self, integration):
        """Test document processing tracking"""
        # Mock initialization
        integration.is_initialized = True
        integration.feedback_loop = AsyncMock()
        
        # Record processing events
        await integration.record_document_processing_start("doc1", {"size": "2MB"})
        await integration.record_document_processing_success("doc1", {"pages": 10})
        await integration.record_document_processing_error("doc2", Exception("Test error"))
        
        # Check that events were tracked
        assert "doc1" not in integration.active_documents  # Completed and removed
        assert "doc2" not in integration.active_documents  # Error and removed
        
        # Feedback loop should have been called
        assert integration.feedback_loop.record_processing_event.call_count == 3
        
    @pytest.mark.asyncio
    async def test_processing_recommendations(self, integration):
        """Test processing recommendations"""
        # Mock components
        integration.is_initialized = True
        mock_feedback_loop = AsyncMock()
        integration.feedback_loop = mock_feedback_loop
        
        # Mock system status response
        mock_feedback_loop.get_system_status.return_value = {
            'components': {
                'adaptive_controller': {
                    'worker_pool': {'active_workers': 3},
                    'window_manager': {'current_window_size': 15}
                }
            }
        }
        
        mock_feedback_loop.get_metrics_summary.return_value = {
            'current_metrics': {
                'processing': {
                    'error_rate': 12.0,  # High error rate
                    'latency_p95': 8000  # High latency
                }
            },
            'backpressure_status': {
                'detected': True,
                'severity': 0.8
            }
        }
        
        recommendations = await integration.get_current_processing_recommendations()
        
        # Should get recommendations for high error rate, latency, and backpressure
        assert recommendations['status'] == 'active'
        assert len(recommendations['recommendations']) >= 2  # Error rate and latency
        assert any('error rate' in r['message'].lower() for r in recommendations['recommendations'])


if __name__ == "__main__":
    pytest.main(["-v", __file__])