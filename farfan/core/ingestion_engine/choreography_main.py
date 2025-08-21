"""
Main entry point for the event-driven choreography system
"""
import asyncio
import logging
import signal
import sys
from contextlib import asynccontextmanager
from typing import Optional

from .choreography_engine import ChoreographyEngine, ChoreographyConfig, choreography_engine
from .choreography_handlers import (
    PDTIngestionHandler, OCRProcessingHandler, TableExtractionHandler,
    ValidationHandler, PackagingHandler
)
from .event_schemas import EventType, BaseEvent, EventMetadata, DocumentIngestionEvent


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('/var/log/choreography.log')
    ]
)

logger = logging.getLogger(__name__)


class ChoreographyService:
    """Main choreography service orchestrating all handlers"""
    
    def __init__(self, config: Optional[ChoreographyConfig] = None):
        self.config = config or ChoreographyConfig()
        self.engine = None
        self.handlers = {}
        self.running = False
        
    async def initialize(self):
        """Initialize the choreography service"""
        try:
            logger.info("Initializing choreography service...")
            
            # Create and initialize choreography engine
            self.engine = ChoreographyEngine(self.config)
            await self.engine.initialize()
            
            # Initialize handlers
            await self._initialize_handlers()
            
            # Setup signal handlers for graceful shutdown
            self._setup_signal_handlers()
            
            self.running = True
            logger.info("Choreography service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize choreography service: {e}")
            raise
    
    async def _initialize_handlers(self):
        """Initialize all event handlers"""
        
        # Create handlers
        self.handlers = {
            'pdt_ingestion': PDTIngestionHandler(self.engine),
            'ocr_processing': OCRProcessingHandler(self.engine),
            'table_extraction': TableExtractionHandler(self.engine),
            'validation': ValidationHandler(self.engine),
            'packaging': PackagingHandler(self.engine)
        }
        
        # Subscribe handlers to their respective events
        await self.engine.pulsar_bus.subscribe_to_events(
            [EventType.DOCUMENT_INGESTION_REQUESTED],
            self.handlers['pdt_ingestion'].handle_ingestion_request,
            "pdt-ingestion-handler"
        )
        
        await self.engine.pulsar_bus.subscribe_to_events(
            [EventType.OCR_REQUESTED],
            self.handlers['ocr_processing'].handle_ocr_request,
            "ocr-processing-handler"
        )
        
        await self.engine.pulsar_bus.subscribe_to_events(
            [EventType.TABLE_EXTRACTION_REQUESTED],
            self.handlers['table_extraction'].handle_table_extraction_request,
            "table-extraction-handler"
        )
        
        await self.engine.pulsar_bus.subscribe_to_events(
            [EventType.VALIDATION_REQUESTED],
            self.handlers['validation'].handle_validation_request,
            "validation-handler"
        )
        
        await self.engine.pulsar_bus.subscribe_to_events(
            [EventType.PACKAGE_REQUESTED],
            self.handlers['packaging'].handle_packaging_request,
            "packaging-handler"
        )
        
        logger.info("All event handlers initialized and subscribed")
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, initiating graceful shutdown...")
            asyncio.create_task(self.shutdown())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def start_document_ingestion(
        self, 
        gcs_uri: str, 
        pdt_id: str, 
        force_ocr: bool = False,
        force_tables: bool = False,
        user_id: Optional[str] = None,
        tenant_id: Optional[str] = None
    ) -> str:
        """Start document ingestion process"""
        
        if not self.engine:
            raise RuntimeError("Choreography service not initialized")
        
        try:
            # Create ingestion request event
            ingestion_event = DocumentIngestionEvent(
                metadata=EventMetadata(
                    event_type=EventType.DOCUMENT_INGESTION_REQUESTED,
                    source_service="choreography-service",
                    user_id=user_id,
                    tenant_id=tenant_id,
                    custom_metadata={
                        'workflow_type': 'pdt_ingestion',
                        'priority': 'normal'
                    }
                ),
                payload={
                    'gcs_uri': gcs_uri,
                    'pdt_id': pdt_id,
                    'force_ocr': force_ocr,
                    'force_tables': force_tables
                }
            )
            
            # Set workflow and saga IDs for compensation tracking
            ingestion_event.metadata.relationships.workflow_id = f"pdt-ingestion-{pdt_id}"
            ingestion_event.metadata.relationships.saga_id = f"saga-{pdt_id}"
            
            # Publish the event
            message_id = await self.engine.publish_event(ingestion_event)
            
            logger.info(f"Started PDT ingestion for {pdt_id}, correlation_id: {ingestion_event.metadata.correlation_id}")
            
            return ingestion_event.metadata.correlation_id
            
        except Exception as e:
            logger.error(f"Failed to start document ingestion: {e}")
            raise
    
    async def run(self):
        """Run the choreography service"""
        if not self.running:
            await self.initialize()
        
        logger.info("Choreography service is running...")
        
        try:
            # Keep the service running
            while self.running:
                await asyncio.sleep(1)
                
        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
        finally:
            await self.shutdown()
    
    async def shutdown(self):
        """Shutdown the choreography service gracefully"""
        logger.info("Shutting down choreography service...")
        
        self.running = False
        
        if self.engine:
            await self.engine.close()
        
        logger.info("Choreography service shutdown complete")
    
    async def health_check(self) -> dict:
        """Health check for the service"""
        health_info = {
            'status': 'healthy' if self.running else 'unhealthy',
            'service': 'choreography-service',
            'handlers_count': len(self.handlers),
            'engine_initialized': self.engine is not None
        }
        
        if self.engine:
            # Add more detailed health info
            health_info.update({
                'active_workflows': len(self.engine.celery_orchestrator.active_workflows),
                'circuit_breakers': len(self.engine.circuit_breaker_manager.circuit_breakers)
            })
        
        return health_info


# Example usage and testing functions
async def test_choreography_system():
    """Test the choreography system with a sample document"""
    
    config = ChoreographyConfig()
    
    # For testing, use local services
    config.pulsar_service_url = "pulsar://localhost:6650"
    config.redis_url = "redis://localhost:6379"
    
    service = ChoreographyService(config)
    
    try:
        await service.initialize()
        
        # Start a test ingestion
        correlation_id = await service.start_document_ingestion(
            gcs_uri="gs://test-bucket/sample.pdf",
            pdt_id="test-pdt-001",
            force_ocr=False,
            force_tables=True,
            user_id="test-user",
            tenant_id="test-tenant"
        )
        
        logger.info(f"Test ingestion started with correlation_id: {correlation_id}")
        
        # Let it run for a while to see the choreography in action
        await asyncio.sleep(30)
        
        # Check health
        health = await service.health_check()
        logger.info(f"Service health: {health}")
        
    finally:
        await service.shutdown()


async def main():
    """Main entry point"""
    
    # Check if this is a test run
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        await test_choreography_system()
        return
    
    # Production run
    config = ChoreographyConfig()
    
    # Override config from environment variables if needed
    import os
    if os.getenv('PULSAR_SERVICE_URL'):
        config.pulsar_service_url = os.getenv('PULSAR_SERVICE_URL')
    if os.getenv('REDIS_URL'):
        config.redis_url = os.getenv('REDIS_URL')
    if os.getenv('CELERY_BROKER_URL'):
        config.celery_broker_url = os.getenv('CELERY_BROKER_URL')
    
    service = ChoreographyService(config)
    
    try:
        await service.run()
    except Exception as e:
        logger.error(f"Service failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())


# Context manager for easy integration
@asynccontextmanager
async def choreography_service(config: Optional[ChoreographyConfig] = None):
    """Context manager for choreography service lifecycle"""
    service = ChoreographyService(config)
    try:
        await service.initialize()
        yield service
    finally:
        await service.shutdown()


# FastAPI integration
async def create_choreography_app():
    """Create FastAPI app with choreography integration"""
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel
    
    app = FastAPI(title="PDT Choreography Service", version="1.0.0")
    
    # Global service instance
    choreography_svc = None
    
    class IngestionRequest(BaseModel):
        gcs_uri: str
        pdt_id: str
        force_ocr: bool = False
        force_tables: bool = False
        user_id: Optional[str] = None
        tenant_id: Optional[str] = None
    
    class IngestionResponse(BaseModel):
        correlation_id: str
        status: str
        message: str
    
    @app.on_event("startup")
    async def startup():
        nonlocal choreography_svc
        choreography_svc = ChoreographyService()
        await choreography_svc.initialize()
    
    @app.on_event("shutdown")
    async def shutdown():
        nonlocal choreography_svc
        if choreography_svc:
            await choreography_svc.shutdown()
    
    @app.post("/ingest", response_model=IngestionResponse)
    async def start_ingestion(request: IngestionRequest):
        try:
            correlation_id = await choreography_svc.start_document_ingestion(
                gcs_uri=request.gcs_uri,
                pdt_id=request.pdt_id,
                force_ocr=request.force_ocr,
                force_tables=request.force_tables,
                user_id=request.user_id,
                tenant_id=request.tenant_id
            )
            
            return IngestionResponse(
                correlation_id=correlation_id,
                status="started",
                message="Document ingestion started successfully"
            )
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/health")
    async def health():
        if choreography_svc:
            return await choreography_svc.health_check()
        return {"status": "unhealthy", "message": "Service not initialized"}
    
    return app