"""
Integration module for adaptive feedback system with the main PDT ingestion engine
"""

import asyncio
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
import time

from adaptive_feedback_system import (
    MetricsCollector,
    DecisionEngine, 
    AdaptiveController,
    StreamProcessor,
    FeedbackLoop,
    FeedbackLoopConfiguration
)
from adaptive_feedback_system.decision_engine import ThresholdConfiguration
from config_consolidated.settings import get_settings


class AdaptiveFeedbackIntegration:
    """
    Integration layer that connects the adaptive feedback system
    with the main PDT ingestion pipeline.
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.logger = logging.getLogger(__name__)
        
        # Adaptive feedback system components
        self.feedback_loop: Optional[FeedbackLoop] = None
        self.is_initialized = False
        
        # Processing state tracking
        self.active_documents: Dict[str, Dict[str, Any]] = {}
        
    async def initialize(self) -> bool:
        """Initialize the adaptive feedback system"""
        if not self.settings.adaptive_feedback.enable_adaptive_feedback:
            self.logger.info("Adaptive feedback system disabled in configuration")
            return False
            
        try:
            # Create threshold configuration from settings
            thresholds = ThresholdConfiguration(
                cpu_high_threshold=self.settings.adaptive_feedback.cpu_high_threshold,
                memory_high_threshold=self.settings.adaptive_feedback.memory_high_threshold,
                latency_p95_threshold=self.settings.adaptive_feedback.latency_p95_threshold,
                error_rate_threshold=self.settings.adaptive_feedback.error_rate_threshold,
                min_workers=self.settings.processing.max_workers or 1,
                max_workers=min(self.settings.processing.max_workers or 50, 50)
            )
            
            # Create feedback loop configuration
            config = FeedbackLoopConfiguration(
                feedback_interval=self.settings.adaptive_feedback.feedback_interval,
                decision_cooldown=self.settings.adaptive_feedback.decision_cooldown,
                thresholds=thresholds,
                min_workers=self.settings.processing.max_workers or 1,
                max_workers=min(self.settings.processing.max_workers or 50, 50),
                enable_stream_processing=True,
                enable_prometheus=True,
                kafka_servers=self.settings.adaptive_feedback.kafka_servers,
                redis_url="redis://localhost:6379",
                enable_emergency_scaling=self.settings.adaptive_feedback.enable_emergency_scaling,
                max_scaling_events_per_hour=self.settings.adaptive_feedback.max_scaling_events_per_hour
            )
            
            # Initialize feedback loop
            self.feedback_loop = FeedbackLoop(config)
            await self.feedback_loop.initialize()
            
            # Register callbacks for integration
            self.feedback_loop.add_processing_callback(self._on_processing_event)
            self.feedback_loop.add_scaling_callback(self._on_scaling_event)
            
            self.is_initialized = True
            self.logger.info("Adaptive feedback system initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize adaptive feedback system: {e}")
            self.is_initialized = False
            return False
            
    async def start(self):
        """Start the adaptive feedback system"""
        if not self.is_initialized or not self.feedback_loop:
            self.logger.warning("Cannot start: adaptive feedback system not initialized")
            return
            
        try:
            await self.feedback_loop.start()
            self.logger.info("Adaptive feedback system started")
        except Exception as e:
            self.logger.error(f"Failed to start adaptive feedback system: {e}")
            
    async def stop(self):
        """Stop the adaptive feedback system"""
        if self.feedback_loop:
            try:
                await self.feedback_loop.stop()
                self.logger.info("Adaptive feedback system stopped")
            except Exception as e:
                self.logger.error(f"Error stopping adaptive feedback system: {e}")
                
    async def shutdown(self):
        """Gracefully shutdown the adaptive feedback system"""
        if self.feedback_loop:
            try:
                await self.feedback_loop.shutdown()
                self.logger.info("Adaptive feedback system shutdown complete")
            except Exception as e:
                self.logger.error(f"Error during adaptive feedback system shutdown: {e}")
                
    # Integration methods for PDT processor
    
    async def record_document_processing_start(self, document_id: str, metadata: Optional[Dict[str, Any]] = None):
        """Record the start of document processing"""
        if not self.is_initialized or not self.feedback_loop:
            return
            
        self.active_documents[document_id] = {
            'start_time': time.time(),
            'metadata': metadata or {},
            'stage': 'started'
        }
        
        await self.feedback_loop.record_processing_event(
            document_id=document_id,
            stage='started'
        )
        
    async def record_document_processing_success(self, document_id: str, processing_metrics: Optional[Dict[str, Any]] = None):
        """Record successful document processing completion"""
        if not self.is_initialized or not self.feedback_loop:
            return
            
        processing_time = None
        if document_id in self.active_documents:
            start_time = self.active_documents[document_id]['start_time']
            processing_time = time.time() - start_time
            del self.active_documents[document_id]
            
        await self.feedback_loop.record_processing_event(
            document_id=document_id,
            stage='completed',
            processing_time=processing_time
        )
        
    async def record_document_processing_error(self, document_id: str, error: Exception, error_stage: str = "unknown"):
        """Record document processing error"""
        if not self.is_initialized or not self.feedback_loop:
            return
            
        processing_time = None
        if document_id in self.active_documents:
            start_time = self.active_documents[document_id]['start_time']
            processing_time = time.time() - start_time
            del self.active_documents[document_id]
            
        await self.feedback_loop.record_processing_event(
            document_id=document_id,
            stage='failed',
            processing_time=processing_time,
            error=f"{error_stage}: {str(error)}"
        )
        
    async def get_current_processing_recommendations(self) -> Dict[str, Any]:
        """Get current processing recommendations from the adaptive system"""
        if not self.is_initialized or not self.feedback_loop:
            return {'recommendations': [], 'status': 'disabled'}
            
        try:
            system_status = await self.feedback_loop.get_system_status()
            metrics_summary = await self.feedback_loop.get_metrics_summary()
            
            recommendations = []
            
            # Analyze current state and provide recommendations
            controller_state = system_status.get('components', {}).get('adaptive_controller', {})
            current_workers = controller_state.get('worker_pool', {}).get('active_workers', 1)
            current_window = controller_state.get('window_manager', {}).get('current_window_size', 10)
            
            # Check for performance issues
            current_metrics = metrics_summary.get('current_metrics', {})
            processing_metrics = current_metrics.get('processing', {})
            
            if processing_metrics.get('error_rate', 0) > 10:
                recommendations.append({
                    'type': 'error_rate_high',
                    'message': f"High error rate detected: {processing_metrics.get('error_rate', 0):.1f}%",
                    'suggested_action': 'Review error logs and consider reducing processing load'
                })
                
            if processing_metrics.get('latency_p95', 0) > 10000:
                recommendations.append({
                    'type': 'latency_high', 
                    'message': f"High latency detected: {processing_metrics.get('latency_p95', 0):.0f}ms",
                    'suggested_action': 'Consider scaling up workers or optimizing processing pipeline'
                })
                
            backpressure = metrics_summary.get('backpressure_status', {})
            if backpressure and backpressure.get('detected', False):
                recommendations.append({
                    'type': 'backpressure',
                    'message': f"Backpressure detected (severity: {backpressure.get('severity', 0):.1f})",
                    'suggested_action': 'System is automatically adjusting processing parameters'
                })
                
            return {
                'recommendations': recommendations,
                'current_workers': current_workers,
                'current_window_size': current_window,
                'system_status': system_status,
                'status': 'active'
            }
            
        except Exception as e:
            self.logger.error(f"Error getting processing recommendations: {e}")
            return {'recommendations': [], 'status': 'error', 'error': str(e)}
            
    async def trigger_manual_adjustment(self, workers: Optional[int] = None, window_size: Optional[int] = None) -> Dict[str, Any]:
        """Manually trigger scaling adjustments"""
        if not self.is_initialized or not self.feedback_loop:
            return {'success': False, 'message': 'Adaptive system not initialized'}
            
        try:
            success = await self.feedback_loop.trigger_manual_scaling(workers, window_size)
            
            return {
                'success': success,
                'message': f'Manual scaling {"successful" if success else "failed"}',
                'workers': workers,
                'window_size': window_size
            }
            
        except Exception as e:
            self.logger.error(f"Manual scaling adjustment failed: {e}")
            return {'success': False, 'message': str(e)}
            
    async def get_metrics_summary(self) -> Dict[str, Any]:
        """Get comprehensive metrics summary"""
        if not self.is_initialized or not self.feedback_loop:
            return {'status': 'disabled'}
            
        try:
            return await self.feedback_loop.get_metrics_summary()
        except Exception as e:
            self.logger.error(f"Error getting metrics summary: {e}")
            return {'status': 'error', 'error': str(e)}
            
    # Callback handlers
    
    async def _on_processing_event(self, document_id: str, stage: str, processing_time: Optional[float], error: Optional[str]):
        """Handle processing events from feedback system"""
        self.logger.debug(f"Processing event: {document_id} - {stage}")
        # Additional processing event handling can be added here
        
    async def _on_scaling_event(self, decision):
        """Handle scaling events from feedback system"""
        self.logger.info(f"Scaling event: {decision.action.value} - Workers: {decision.target_workers}, "
                        f"Window: {decision.target_window_size}, Confidence: {decision.confidence:.2f}")
        
    # Health check and status methods
    
    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check of adaptive feedback system"""
        if not self.is_initialized:
            return {
                'status': 'disabled',
                'message': 'Adaptive feedback system not initialized'
            }
            
        try:
            system_status = await self.feedback_loop.get_system_status()
            
            # Overall health assessment
            health_score = 0
            total_checks = 0
            
            # Check feedback loop
            if system_status.get('feedback_loop', {}).get('running', False):
                health_score += 1
            total_checks += 1
            
            # Check components
            components = system_status.get('components', {})
            for component_name, component_status in components.items():
                if isinstance(component_status, dict):
                    # Look for health indicators
                    if component_status.get('stream_processor_active', True):
                        health_score += 1
                    if component_status.get('ray_initialized', True):
                        health_score += 1
                    if component_status.get('redis_connected', True):
                        health_score += 1
                total_checks += 3
                
            overall_health = (health_score / total_checks) if total_checks > 0 else 0
            
            return {
                'status': 'healthy' if overall_health > 0.8 else 'degraded' if overall_health > 0.5 else 'unhealthy',
                'health_score': overall_health,
                'system_status': system_status,
                'active_documents': len(self.active_documents),
                'components_status': {
                    name: 'healthy' if status.get('cluster_healthy', True) else 'unhealthy'
                    for name, status in components.items()
                    if isinstance(status, dict)
                }
            }
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }


# Global instance for use throughout the application
_adaptive_feedback_instance: Optional[AdaptiveFeedbackIntegration] = None


def get_adaptive_feedback() -> AdaptiveFeedbackIntegration:
    """Get the global adaptive feedback integration instance"""
    global _adaptive_feedback_instance
    if _adaptive_feedback_instance is None:
        _adaptive_feedback_instance = AdaptiveFeedbackIntegration()
    return _adaptive_feedback_instance


async def initialize_adaptive_feedback() -> bool:
    """Initialize the global adaptive feedback system"""
    adaptive_feedback = get_adaptive_feedback()
    return await adaptive_feedback.initialize()


async def start_adaptive_feedback():
    """Start the global adaptive feedback system"""
    adaptive_feedback = get_adaptive_feedback()
    await adaptive_feedback.start()


async def shutdown_adaptive_feedback():
    """Shutdown the global adaptive feedback system"""
    global _adaptive_feedback_instance
    if _adaptive_feedback_instance:
        await _adaptive_feedback_instance.shutdown()
        _adaptive_feedback_instance = None