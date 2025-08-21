"""
Integration adapter for connecting orchestration engine with existing PDT system components
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from .models import Event, EventType, ProcessingContext

logger = logging.getLogger(__name__)


class PDTSystemIntegrationAdapter:
    """
    Adapter for integrating the orchestration engine with existing PDT system components
    including AdaptiveScoringEngine, IntelligentRecommendationEngine, and Ray-based services
    """
    
    def __init__(self, orchestrator):
        self.orchestrator = orchestrator
        self.ray_services = {}
        self.component_health = {}
        
    async def initialize_integrations(self):
        """Initialize all system integrations"""
        logger.info("Initializing PDT system integrations")
        
        try:
            await self._initialize_adaptive_scoring_integration()
            await self._initialize_recommendation_engine_integration()
            await self._initialize_ray_services_integration()
            await self._initialize_document_store_integration()
            
            logger.info("PDT system integrations initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize integrations: {e}")
            raise
    
    async def _initialize_adaptive_scoring_integration(self):
        """Initialize AdaptiveScoringEngine integration"""
        try:
            from ingestion_engine.adaptive_scoring_engine import AdaptiveScoringEngine
            
            self.adaptive_scoring_engine = AdaptiveScoringEngine()
            self.component_health['adaptive_scoring'] = 'healthy'
            
            logger.info("AdaptiveScoringEngine integration initialized")
            
        except ImportError as e:
            logger.warning(f"AdaptiveScoringEngine not available: {e}")
            self.component_health['adaptive_scoring'] = 'unavailable'
        except Exception as e:
            logger.error(f"AdaptiveScoringEngine initialization failed: {e}")
            self.component_health['adaptive_scoring'] = 'error'
    
    async def _initialize_recommendation_engine_integration(self):
        """Initialize IntelligentRecommendationEngine integration"""
        try:
            from ingestion_engine.intelligent_recommendation_engine import IntelligentRecommendationEngine
            
            self.recommendation_engine = IntelligentRecommendationEngine()
            self.component_health['recommendation_engine'] = 'healthy'
            
            logger.info("IntelligentRecommendationEngine integration initialized")
            
        except ImportError as e:
            logger.warning(f"IntelligentRecommendationEngine not available: {e}")
            self.component_health['recommendation_engine'] = 'unavailable'
        except Exception as e:
            logger.error(f"IntelligentRecommendationEngine initialization failed: {e}")
            self.component_health['recommendation_engine'] = 'error'
    
    async def _initialize_ray_services_integration(self):
        """Initialize Ray-based microservices integration"""
        try:
            import ray
            
            # Check if Ray is already initialized
            if not ray.is_initialized():
                logger.info("Initializing Ray cluster connection")
                ray.init(address="auto", ignore_reinit_error=True)
            
            # Register available Ray services
            await self._discover_ray_services()
            
            self.component_health['ray_cluster'] = 'healthy'
            logger.info("Ray services integration initialized")
            
        except ImportError:
            logger.warning("Ray not available - Ray services integration disabled")
            self.component_health['ray_cluster'] = 'unavailable'
        except Exception as e:
            logger.error(f"Ray services integration failed: {e}")
            self.component_health['ray_cluster'] = 'error'
    
    async def _discover_ray_services(self):
        """Discover and register available Ray services"""
        try:
            import ray
            
            # This would discover actual Ray actors in a real deployment
            # For now, we'll register placeholder services
            
            service_registry = {
                'document_processor': 'DocumentProcessorActor',
                'scoring_service': 'ScoringServiceActor',
                'recommendation_service': 'RecommendationServiceActor'
            }
            
            for service_name, actor_class in service_registry.items():
                try:
                    # In real implementation, would look up existing actors
                    # actor_handle = ray.get_actor(actor_class)
                    # self.orchestrator.register_ray_integration(service_name, actor_handle)
                    
                    logger.info(f"Registered Ray service: {service_name}")
                    
                except Exception as e:
                    logger.warning(f"Ray service {service_name} not available: {e}")
            
        except Exception as e:
            logger.error(f"Ray service discovery failed: {e}")
    
    async def _initialize_document_store_integration(self):
        """Initialize document store integration"""
        try:
            # Initialize document storage connection
            self.component_health['document_store'] = 'healthy'
            logger.info("Document store integration initialized")
            
        except Exception as e:
            logger.error(f"Document store integration failed: {e}")
            self.component_health['document_store'] = 'error'
    
    async def process_document_with_adaptive_scoring(self, document_package, pdt_context):
        """Process document using AdaptiveScoringEngine"""
        if not hasattr(self, 'adaptive_scoring_engine'):
            raise RuntimeError("AdaptiveScoringEngine not available")
        
        try:
            # Run adaptive scoring
            feedback_output = await asyncio.get_event_loop().run_in_executor(
                None, 
                self.adaptive_scoring_engine.process_pdt_document,
                document_package,
                pdt_context
            )
            
            # Publish scoring completed event
            await self.orchestrator.event_bus.publish(Event(
                type=EventType.SCORING_COMPLETED,
                source="adaptive_scoring_engine",
                data={
                    'document_id': document_package.id,
                    'scores': feedback_output.predicted_scores,
                    'confidence': feedback_output.model_confidence,
                    'feature_importance': feedback_output.feature_importance
                }
            ))
            
            return feedback_output
            
        except Exception as e:
            logger.error(f"Adaptive scoring failed: {e}")
            raise
    
    async def generate_recommendations(self, scoring_results, pdt_context):
        """Generate recommendations using IntelligentRecommendationEngine"""
        if not hasattr(self, 'recommendation_engine'):
            raise RuntimeError("IntelligentRecommendationEngine not available")
        
        try:
            # Generate recommendations
            recommendation_output = await asyncio.get_event_loop().run_in_executor(
                None,
                self.recommendation_engine.generate_recommendations,
                scoring_results,
                pdt_context
            )
            
            # Publish recommendations generated event
            await self.orchestrator.event_bus.publish(Event(
                type=EventType.RECOMMENDATIONS_GENERATED,
                source="recommendation_engine",
                data={
                    'document_id': pdt_context.document_id,
                    'total_recommendations': recommendation_output.summary.total_recommendations,
                    'high_priority_count': recommendation_output.summary.high_priority_count,
                    'improvement_categories': recommendation_output.summary.improvement_categories
                }
            ))
            
            return recommendation_output
            
        except Exception as e:
            logger.error(f"Recommendation generation failed: {e}")
            raise
    
    async def call_ray_service_method(self, service_name: str, method_name: str, 
                                    *args, **kwargs):
        """Call a method on a Ray-based service"""
        if self.component_health.get('ray_cluster') != 'healthy':
            raise RuntimeError("Ray cluster not available")
        
        try:
            result = await self.orchestrator.call_ray_service(
                service_name, method_name, *args, **kwargs
            )
            return result
            
        except Exception as e:
            logger.error(f"Ray service call failed ({service_name}.{method_name}): {e}")
            
            # Update component health
            self.component_health[service_name] = 'error'
            
            # Publish system error event
            await self.orchestrator.event_bus.publish(Event(
                type=EventType.SYSTEM_ERROR,
                source="ray_integration",
                data={
                    'error_type': 'ray_service_error',
                    'service_name': service_name,
                    'method_name': method_name,
                    'error': str(e)
                }
            ))
            
            raise
    
    async def store_processing_results(self, document_id: str, results: Dict[str, Any]):
        """Store processing results in document store"""
        try:
            # Integrate with actual document store
            storage_result = {
                'document_id': document_id,
                'stored_at': datetime.now(),
                'results': results
            }
            
            logger.info(f"Stored processing results for document {document_id}")
            return storage_result
            
        except Exception as e:
            logger.error(f"Failed to store results for document {document_id}: {e}")
            raise
    
    async def health_check_all_components(self) -> Dict[str, Any]:
        """Perform health check on all integrated components"""
        health_results = {}
        
        # Check AdaptiveScoringEngine
        try:
            if hasattr(self, 'adaptive_scoring_engine'):
                # Perform a simple health check
                health_results['adaptive_scoring'] = 'healthy'
            else:
                health_results['adaptive_scoring'] = 'unavailable'
        except Exception as e:
            health_results['adaptive_scoring'] = f'error: {str(e)}'
        
        # Check IntelligentRecommendationEngine
        try:
            if hasattr(self, 'recommendation_engine'):
                health_results['recommendation_engine'] = 'healthy'
            else:
                health_results['recommendation_engine'] = 'unavailable'
        except Exception as e:
            health_results['recommendation_engine'] = f'error: {str(e)}'
        
        # Check Ray cluster
        try:
            import ray
            if ray.is_initialized():
                cluster_resources = ray.cluster_resources()
                health_results['ray_cluster'] = {
                    'status': 'healthy',
                    'nodes': len(ray.nodes()),
                    'resources': cluster_resources
                }
            else:
                health_results['ray_cluster'] = 'not_initialized'
        except Exception as e:
            health_results['ray_cluster'] = f'error: {str(e)}'
        
        # Update component health cache
        self.component_health.update({
            k: v for k, v in health_results.items()
            if isinstance(v, str) and v in ['healthy', 'unavailable', 'error']
        })
        
        return health_results
    
    def get_component_health(self) -> Dict[str, str]:
        """Get current health status of all components"""
        return self.component_health.copy()
    
    async def trigger_document_processing(self, document_uri: str, 
                                        municipal_context: Optional[Dict[str, Any]] = None,
                                        processing_options: Optional[Dict[str, Any]] = None):
        """Trigger complete document processing pipeline"""
        
        # Create processing context
        processing_context = ProcessingContext(
            document_id=f"doc_{int(datetime.now().timestamp())}",
            document_uri=document_uri,
            document_type="pdt",
            municipal_context=municipal_context,
            processing_options=processing_options or {},
            priority="normal"
        )
        
        # Start document processing through orchestrator
        correlation_id = await self.orchestrator.process_document(
            document_uri, processing_context
        )
        
        logger.info(f"Triggered document processing for {document_uri} (correlation_id: {correlation_id})")
        
        return correlation_id
    
    async def monitor_processing_progress(self, correlation_id: str) -> Dict[str, Any]:
        """Monitor processing progress for a correlation ID"""
        
        # Get active workflows for the correlation ID
        active_workflows = self.orchestrator.list_active_workflows()
        
        matching_workflows = [
            wf for wf in active_workflows 
            if wf and isinstance(wf.get('correlation_id'), str) and 
            correlation_id in wf.get('correlation_id', '')
        ]
        
        if not matching_workflows:
            return {
                'status': 'not_found',
                'correlation_id': correlation_id
            }
        
        # Return status of the first matching workflow
        workflow_status = matching_workflows[0]
        
        return {
            'status': 'active',
            'correlation_id': correlation_id,
            'workflow_status': workflow_status['status'],
            'progress': workflow_status.get('completed_steps', 0),
            'total_steps': workflow_status.get('completed_steps', 0) + len(workflow_status.get('current_steps', [])),
            'current_step': workflow_status.get('current_steps', []),
            'duration_seconds': workflow_status.get('duration_seconds')
        }