#!/usr/bin/env python3
"""
Main entry point for the comprehensive orchestrator-choreographer system
"""

import asyncio
import logging
import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from orchestration import (
    EventDrivenOrchestrator,
    AirflowOrchestrator, 
    ProcessInventoryManager,
    ServiceDiscoveryManager,
    MonitoringStack
)
from orchestration.models import ProcessDefinition, StepGroup, AirflowStep

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ComprehensiveOrchestrator:
    """
    Main orchestrator that coordinates all orchestration components
    """
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        
        # Initialize core components
        self.service_discovery = ServiceDiscoveryManager(
            discovery_backend=self.config.get('discovery_backend', 'etcd'),
            etcd_config=self.config.get('etcd', {}),
            consul_config=self.config.get('consul', {}),
            kubernetes_config=self.config.get('kubernetes', {})
        )
        
        self.process_inventory = ProcessInventoryManager(
            storage_backend=self.config.get('storage_backend', 'etcd'),
            git_repo_path=self.config.get('git_repo_path', '.')
        )
        
        self.monitoring_stack = MonitoringStack(
            service_name=self.config.get('service_name', 'orchestration-system'),
            jaeger_endpoint=self.config.get('jaeger_endpoint', 'localhost:14268'),
            prometheus_port=self.config.get('prometheus_port', 8000)
        )
        
        self.event_orchestrator = EventDrivenOrchestrator(
            config=self.config.get('event_orchestrator', {})
        )
        
        self.airflow_orchestrator = AirflowOrchestrator(
            process_inventory=self.process_inventory,
            service_discovery=self.service_discovery,
            airflow_config=self.config.get('airflow', {})
        )
        
        # Circuit breakers and dead letter queues
        self.workflow_circuit_breaker = self.monitoring_stack.create_circuit_breaker(
            'workflow_execution', 
            failure_threshold=5, 
            recovery_timeout=60
        )
        
        self.workflow_dlq = self.monitoring_stack.create_dead_letter_queue(
            'workflow_failures',
            max_retries=3
        )
        
        logger.info("Comprehensive orchestrator initialized")
    
    async def start(self):
        """Start all orchestration components"""
        logger.info("Starting comprehensive orchestration system...")
        
        # Start core components
        await self.event_orchestrator.start()
        
        # Register sample process definitions
        await self._register_sample_processes()
        
        # Generate Airflow DAGs
        self.airflow_orchestrator.regenerate_all_dags()
        
        logger.info("Orchestration system started successfully")
    
    async def stop(self):
        """Stop all orchestration components"""
        logger.info("Stopping orchestration system...")
        
        await self.event_orchestrator.stop()
        
        logger.info("Orchestration system stopped")
    
    async def _register_sample_processes(self):
        """Register sample process definitions for demonstration"""
        
        # Document processing workflow
        doc_processing = ProcessDefinition(
            id="pdt_document_processing",
            name="PDT Document Processing Pipeline",
            description="Complete pipeline for processing PDT documents",
            version="1.0.0",
            schedule="0 */6 * * *",  # Every 6 hours
            execution_plan=[
                StepGroup(
                    id="document_ingestion",
                    steps=[
                        AirflowStep(
                            id="validate_document",
                            name="Document Validation",
                            operator_type="python",
                            config={
                                'module': 'ingestion_engine.document_validator',
                                'function': 'validate_document',
                                'kwargs': {'validation_level': 'strict'}
                            }
                        )
                    ],
                    parallel=False
                ),
                StepGroup(
                    id="parallel_processing",
                    steps=[
                        AirflowStep(
                            id="extract_text",
                            name="Text Extraction",
                            operator_type="kubernetes",
                            config={
                                'image': 'pdt-processor:latest',
                                'namespace': 'default',
                                'commands': ['python', '-m', 'ingestion_engine.text_extractor'],
                                'env_vars': {'EXTRACTION_MODE': 'comprehensive'}
                            },
                            depends_on=["validate_document"]
                        ),
                        AirflowStep(
                            id="extract_tables",
                            name="Table Extraction",
                            operator_type="kubernetes",
                            config={
                                'image': 'pdt-processor:latest',
                                'namespace': 'default',
                                'commands': ['python', '-m', 'ingestion_engine.table_extractor']
                            },
                            depends_on=["validate_document"]
                        )
                    ],
                    parallel=True
                ),
                StepGroup(
                    id="analysis_and_scoring",
                    steps=[
                        AirflowStep(
                            id="semantic_analysis",
                            name="Semantic Analysis",
                            operator_type="celery",
                            config={
                                'task_name': 'nlp_engine.semantic_analyzer.analyze',
                                'queue': 'nlp_tasks'
                            },
                            depends_on=["extract_text", "extract_tables"]
                        ),
                        AirflowStep(
                            id="publish_results",
                            name="Publish Results to Kafka",
                            operator_type="kafka",
                            config={
                                'topic': 'pdt_analysis_results',
                                'producer_config': {
                                    'bootstrap.servers': 'kafka:9092'
                                }
                            },
                            depends_on=["semantic_analysis"]
                        )
                    ],
                    parallel=False
                )
            ],
            dependencies=[
                {'id': 'text_extraction_service', 'version': '>=1.0.0'},
                {'id': 'nlp_analysis_service', 'version': '>=2.0.0'}
            ],
            tags=['pdt', 'document_processing', 'production'],
            source_files=[
                'ingestion_engine/document_validator.py',
                'ingestion_engine/text_extractor.py',
                'ingestion_engine/table_extractor.py',
                'nlp_engine/semantic_analyzer.py'
            ]
        )
        
        # Batch processing workflow
        batch_processing = ProcessDefinition(
            id="batch_document_processing",
            name="Batch Document Processing",
            description="Process multiple documents in batch",
            version="1.0.0",
            schedule="0 2 * * *",  # Daily at 2 AM
            execution_plan=[
                StepGroup(
                    id="batch_preparation",
                    steps=[
                        AirflowStep(
                            id="discover_documents",
                            name="Discover New Documents",
                            operator_type="python",
                            config={
                                'module': 'batch_processor.discovery',
                                'function': 'discover_new_documents'
                            }
                        )
                    ]
                ),
                StepGroup(
                    id="parallel_batch_processing",
                    steps=[
                        AirflowStep(
                            id=f"process_batch_{i}",
                            name=f"Process Batch {i}",
                            operator_type="kubernetes",
                            config={
                                'image': 'pdt-batch-processor:latest',
                                'namespace': 'batch-processing',
                                'args': [f'--batch-id={i}'],
                                'resources': {
                                    'requests': {'cpu': '500m', 'memory': '1Gi'},
                                    'limits': {'cpu': '2', 'memory': '4Gi'}
                                }
                            },
                            depends_on=["discover_documents"]
                        ) for i in range(5)  # 5 parallel batch processors
                    ],
                    parallel=True
                )
            ],
            dependencies=[
                {'id': 'pdt_document_processing', 'version': '1.0.0'}
            ],
            tags=['batch', 'parallel', 'scheduled']
        )
        
        # System monitoring workflow
        monitoring_workflow = ProcessDefinition(
            id="system_monitoring",
            name="System Health Monitoring",
            description="Monitor system health and perform maintenance",
            version="1.0.0",
            schedule="*/15 * * * *",  # Every 15 minutes
            execution_plan=[
                StepGroup(
                    id="health_checks",
                    steps=[
                        AirflowStep(
                            id="check_service_health",
                            name="Service Health Check",
                            operator_type="python",
                            config={
                                'module': 'monitoring.health_checker',
                                'function': 'check_all_services'
                            }
                        ),
                        AirflowStep(
                            id="check_dependencies",
                            name="Dependency Analysis",
                            operator_type="python",
                            config={
                                'module': 'orchestration.process_inventory',
                                'function': 'analyze_dependencies'
                            }
                        )
                    ],
                    parallel=True
                ),
                StepGroup(
                    id="maintenance_actions",
                    steps=[
                        AirflowStep(
                            id="cleanup_old_data",
                            name="Data Cleanup",
                            operator_type="bash",
                            config={
                                'command': 'find /tmp -name "*.tmp" -mtime +1 -delete'
                            },
                            depends_on=["check_service_health"]
                        )
                    ]
                )
            ],
            tags=['monitoring', 'maintenance', 'system']
        )
        
        # Register processes
        for process_def in [doc_processing, batch_processing, monitoring_workflow]:
            try:
                process_key = self.process_inventory.register_process(process_def)
                dag_id = self.airflow_orchestrator.register_process_definition(process_def)
                
                logger.info(f"Registered process {process_key} -> DAG {dag_id}")
                
            except Exception as e:
                logger.error(f"Failed to register process {process_def.id}: {e}")
    
    async def process_document_workflow(self, document_path: str, options: dict = None):
        """Process a single document through the orchestrated workflow"""
        options = options or {}
        
        with self.monitoring_stack.trace_workflow("pdt_document_processing", 
                                                 f"doc_{int(asyncio.get_event_loop().time())}"):
            
            try:
                # Execute with circuit breaker protection
                result = self.workflow_circuit_breaker.call(
                    self._execute_document_workflow,
                    document_path,
                    options
                )
                
                logger.info(f"Document workflow completed: {result}")
                return result
                
            except Exception as e:
                # Send to dead letter queue for retry
                await self.workflow_dlq.send_to_dlq(
                    {'document_path': document_path, 'options': options},
                    f"Workflow execution failed: {e}"
                )
                raise
    
    def _execute_document_workflow(self, document_path: str, options: dict):
        """Execute document processing workflow"""
        # Trigger the Airflow DAG
        dag_run_id = self.airflow_orchestrator.trigger_workflow(
            "pdt_document_processing",
            execution_context={
                'document_path': document_path,
                'options': options,
                'timestamp': asyncio.get_event_loop().time()
            }
        )
        
        return {'dag_run_id': dag_run_id, 'status': 'triggered'}
    
    def get_system_status(self) -> dict:
        """Get comprehensive system status"""
        return {
            'orchestrator': {
                'event_driven': self.event_orchestrator.get_system_health(),
                'airflow': 'operational',  # Would query Airflow API
                'monitoring': self.monitoring_stack.get_system_health_status()
            },
            'service_discovery': 'operational',  # Would check service registry
            'process_inventory': {
                'total_processes': len(self.process_inventory.get_all_processes()),
                'dependency_analysis': self.process_inventory.analyze_dependencies()
            }
        }


async def main():
    """Main entry point"""
    # Configuration
    config = {
        'service_name': 'comprehensive-orchestrator',
        'discovery_backend': 'etcd',
        'storage_backend': 'etcd',
        'etcd': {
            'host': os.getenv('ETCD_HOST', 'localhost'),
            'port': int(os.getenv('ETCD_PORT', '2379'))
        },
        'jaeger_endpoint': os.getenv('JAEGER_ENDPOINT', 'localhost:14268'),
        'prometheus_port': int(os.getenv('PROMETHEUS_PORT', '8000')),
        'git_repo_path': os.getenv('GIT_REPO_PATH', '.'),
        'airflow': {
            'dag_storage_path': '/opt/airflow/dags'
        }
    }
    
    # Initialize orchestrator
    orchestrator = ComprehensiveOrchestrator(config)
    
    try:
        # Start the system
        await orchestrator.start()
        
        # Example: Process a document
        if len(sys.argv) > 1:
            document_path = sys.argv[1]
            logger.info(f"Processing document: {document_path}")
            
            result = await orchestrator.process_document_workflow(
                document_path,
                {'extraction_mode': 'comprehensive', 'quality_level': 'high'}
            )
            
            logger.info(f"Processing result: {result}")
        
        # Keep running
        logger.info("Orchestrator running. Press Ctrl+C to stop.")
        
        while True:
            await asyncio.sleep(10)
            
            # Print system status periodically
            status = orchestrator.get_system_status()
            logger.debug(f"System status: {status}")
    
    except KeyboardInterrupt:
        logger.info("Shutdown requested")
    
    except Exception as e:
        logger.error(f"Orchestrator error: {e}")
    
    finally:
        # Clean shutdown
        await orchestrator.stop()


if __name__ == "__main__":
    asyncio.run(main())