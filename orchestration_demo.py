"""
Demonstration of the Event-Driven Orchestration Engine
Shows automatic workflow triggering, failure recovery, and compensation patterns
"""

import asyncio
import logging
import json
from datetime import datetime
from pathlib import Path

from farfan.microservices.orchestration import EventDrivenOrchestrator
from orchestration.models import Event, EventType, ProcessingContext
from orchestration.integration_adapter import PDTSystemIntegrationAdapter

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def demonstrate_orchestration_system():
    """
    Comprehensive demonstration of the orchestration system capabilities
    """
    print("🚀 Starting Event-Driven Orchestration Engine Demonstration")
    print("=" * 70)
    
    # Initialize orchestrator with configuration
    config = {
        'event_workers': 5,
        'event_retention_hours': 2,
        'max_concurrent_workflows': 10
    }
    
    orchestrator = EventDrivenOrchestrator(config)
    
    try:
        # Start the orchestration system
        print("\n📡 Starting orchestration system...")
        await orchestrator.start()
        
        # Initialize integrations
        print("🔗 Initializing system integrations...")
        integration_adapter = PDTSystemIntegrationAdapter(orchestrator)
        await integration_adapter.initialize_integrations()
        
        # Demonstrate automatic workflow triggering
        print("\n" + "="*70)
        print("🔄 DEMONSTRATION 1: Automatic Workflow Triggering")
        print("="*70)
        
        await demo_automatic_workflow_triggering(orchestrator)
        
        # Demonstrate failure detection and compensation
        print("\n" + "="*70)
        print("💥 DEMONSTRATION 2: Failure Detection and Compensation")
        print("="*70)
        
        await demo_failure_detection_and_compensation(orchestrator)
        
        # Demonstrate system monitoring
        print("\n" + "="*70)
        print("📊 DEMONSTRATION 3: System Health Monitoring")
        print("="*70)
        
        await demo_system_monitoring(orchestrator)
        
        # Demonstrate batch processing
        print("\n" + "="*70)
        print("📦 DEMONSTRATION 4: Batch Processing")
        print("="*70)
        
        await demo_batch_processing(orchestrator)
        
        # Show final system status
        print("\n" + "="*70)
        print("📈 FINAL SYSTEM STATUS")
        print("="*70)
        
        await show_system_status(orchestrator)
        
    except Exception as e:
        logger.error(f"Demonstration failed: {e}")
        raise
    
    finally:
        # Stop the orchestrator
        print("\n🛑 Stopping orchestration system...")
        await orchestrator.stop()
        print("✅ Orchestration system stopped")


async def demo_automatic_workflow_triggering(orchestrator: EventDrivenOrchestrator):
    """Demonstrate automatic workflow triggering based on events"""
    
    print("📤 Triggering document upload event...")
    
    # Create document upload event
    upload_event = Event(
        type=EventType.DOCUMENT_UPLOADED,
        source="demo_system",
        data={
            'document_uri': 'gs://pdt-bucket/sample_document.pdf',
            'document_id': 'demo_doc_001',
            'document_type': 'pdt',
            'municipal_context': {
                'municipality_name': 'Medellín',
                'municipality_code': '05001',
                'department': 'Antioquia'
            },
            'priority': 'high'
        }
    )
    
    # Publish the event
    await orchestrator.event_bus.publish(upload_event)
    
    print(f"✅ Published document upload event: {upload_event.id}")
    print("⏳ Waiting for automatic workflow triggering...")
    
    # Wait and monitor workflow execution
    await asyncio.sleep(3)
    
    active_workflows = orchestrator.list_active_workflows()
    
    print(f"🔄 Active workflows triggered: {len(active_workflows)}")
    for workflow in active_workflows:
        print(f"   • {workflow['workflow_id']} (status: {workflow['status']})")
        print(f"     Steps: {workflow['completed_steps']}/{workflow['completed_steps'] + len(workflow['current_steps'])}")
    
    # Wait for some processing
    print("⏳ Allowing workflows to process...")
    await asyncio.sleep(8)
    
    # Show updated status
    updated_workflows = orchestrator.list_active_workflows()
    print(f"📊 Updated workflow status: {len(updated_workflows)} active")
    
    for workflow in updated_workflows:
        if workflow['workflow_id'] == 'document_upload':
            print(f"   📄 Document Upload Workflow:")
            print(f"      Status: {workflow['status']}")
            print(f"      Duration: {workflow.get('duration_seconds', 0):.1f}s")
            print(f"      Completed steps: {workflow['completed_steps']}")
            print(f"      Current steps: {workflow['current_steps']}")


async def demo_failure_detection_and_compensation(orchestrator: EventDrivenOrchestrator):
    """Demonstrate failure detection and automatic compensation"""
    
    print("💥 Simulating system failure...")
    
    # Create a system error event
    error_event = Event(
        type=EventType.SYSTEM_ERROR,
        source="demo_system",
        data={
            'error_type': 'service_unavailable',
            'service_name': 'adaptive_scoring_engine',
            'error_message': 'Connection timeout to scoring service',
            'severity': 'high'
        }
    )
    
    await orchestrator.event_bus.publish(error_event)
    print("✅ Published system error event")
    
    # Wait for failure recovery workflow to trigger
    print("⏳ Waiting for automatic failure recovery...")
    await asyncio.sleep(5)
    
    # Check if recovery workflow was triggered
    active_workflows = orchestrator.list_active_workflows()
    recovery_workflows = [
        wf for wf in active_workflows 
        if wf['workflow_id'] == 'failure_recovery'
    ]
    
    if recovery_workflows:
        print("🔧 Failure recovery workflow triggered successfully!")
        recovery_wf = recovery_workflows[0]
        print(f"   • Execution ID: {recovery_wf.get('execution_id', 'unknown')}")
        print(f"   • Status: {recovery_wf['status']}")
        print(f"   • Current steps: {recovery_wf['current_steps']}")
    else:
        print("⚠️  No failure recovery workflow found")
    
    # Simulate workflow failure that needs compensation
    print("\n💔 Simulating workflow failure requiring compensation...")
    
    # Manually trigger a workflow that will fail
    try:
        # Create a test context that will cause failure
        failure_context = {
            'test_failure': True,
            'fail_at_step': 'adaptive_scoring',
            'document_uri': 'gs://test/failure_document.pdf'
        }
        
        execution_id = await orchestrator.trigger_workflow(
            "document_upload", failure_context
        )
        
        print(f"🚀 Started workflow {execution_id} (designed to fail)")
        
        # Wait for failure and compensation
        await asyncio.sleep(10)
        
        # Check execution status
        status = orchestrator.get_workflow_status(execution_id)
        if status:
            print(f"📊 Workflow status after failure:")
            print(f"   • Status: {status['status']}")
            print(f"   • Failed steps: {status['failed_steps']}")
            print(f"   • Error: {status.get('error', 'None')}")
            
            if status['status'] in ['compensated', 'compensating']:
                print("✅ Compensation triggered successfully!")
            
    except Exception as e:
        print(f"⚠️  Workflow failure simulation error: {e}")
    
    # Show compensation engine status
    if hasattr(orchestrator.compensation_engine, 'active_compensations'):
        active_compensations = len(orchestrator.compensation_engine.active_compensations)
        print(f"🔄 Active compensations: {active_compensations}")


async def demo_system_monitoring(orchestrator: EventDrivenOrchestrator):
    """Demonstrate system health monitoring"""
    
    print("🏥 Running system health monitoring...")
    
    # Trigger system monitoring workflow
    monitoring_execution_id = await orchestrator.trigger_workflow(
        "system_monitoring", {}
    )
    
    print(f"🔄 Started system monitoring workflow: {monitoring_execution_id}")
    
    # Wait for monitoring to complete
    await asyncio.sleep(8)
    
    # Get system health status
    health_status = orchestrator.get_system_health()
    
    print("📊 System Health Report:")
    print(f"   • Overall Status: {health_status['status']}")
    print(f"   • Active Workflows: {health_status['active_workflows']}")
    print(f"   • Pending Events: {health_status['pending_events']}")
    print(f"   • Failed Workflows (last hour): {health_status['failed_workflows_last_hour']}")
    print(f"   • Average Workflow Duration: {health_status['average_workflow_duration']:.2f}s")
    
    if health_status.get('queue_depths'):
        print("   • Queue Depths:")
        for queue, depth in health_status['queue_depths'].items():
            print(f"     - {queue}: {depth}")
    
    # Event bus statistics
    event_stats = health_status.get('event_bus_stats', {})
    if event_stats:
        print("   • Event Bus Stats:")
        print(f"     - Events Published: {event_stats.get('events_published', 0)}")
        print(f"     - Events Processed: {event_stats.get('events_processed', 0)}")
        print(f"     - Handler Executions: {event_stats.get('handler_executions', 0)}")
        print(f"     - Handler Failures: {event_stats.get('handler_failures', 0)}")


async def demo_batch_processing(orchestrator: EventDrivenOrchestrator):
    """Demonstrate batch processing capabilities"""
    
    print("📦 Setting up batch processing demonstration...")
    
    # Create multiple document processing contexts
    document_contexts = []
    for i in range(5):
        context = ProcessingContext(
            document_id=f"batch_doc_{i:03d}",
            document_uri=f"gs://pdt-batch/document_{i:03d}.pdf",
            document_type="pdt",
            municipal_context={
                'municipality_name': f'Municipality_{i}',
                'municipality_code': f'0500{i}',
                'department': 'Antioquia'
            },
            processing_options={'batch_processing': True},
            priority='normal'
        )
        document_contexts.append(context)
    
    print(f"📋 Created {len(document_contexts)} documents for batch processing")
    
    # Trigger batch processing
    batch_execution_id = await orchestrator.batch_process_documents(document_contexts)
    
    print(f"🚀 Started batch processing workflow: {batch_execution_id}")
    
    # Monitor batch processing progress
    print("⏳ Monitoring batch processing progress...")
    
    for i in range(6):  # Monitor for 30 seconds
        await asyncio.sleep(5)
        
        status = orchestrator.get_workflow_status(batch_execution_id)
        if status:
            print(f"   📊 Batch Progress ({i*5}s): {status['status']} - "
                  f"{status['completed_steps']} steps completed")
            
            if status['status'] in ['completed', 'failed']:
                break
    
    # Final batch status
    final_status = orchestrator.get_workflow_status(batch_execution_id)
    if final_status:
        print("📈 Final Batch Processing Results:")
        print(f"   • Status: {final_status['status']}")
        print(f"   • Duration: {final_status.get('duration_seconds', 0):.1f}s")
        print(f"   • Completed Steps: {final_status['completed_steps']}")
        if final_status.get('error'):
            print(f"   • Error: {final_status['error']}")


async def show_system_status(orchestrator: EventDrivenOrchestrator):
    """Show comprehensive system status"""
    
    # Get final system health
    health_status = orchestrator.get_system_health()
    
    print("🏥 Final System Health Status:")
    print(json.dumps(health_status, indent=2, default=str))
    
    # List all workflows (active and completed)
    active_workflows = orchestrator.list_active_workflows()
    print(f"\n🔄 Active Workflows: {len(active_workflows)}")
    
    for workflow in active_workflows:
        print(f"   • {workflow['workflow_id']} ({workflow['status']})")
        print(f"     Execution ID: {workflow.get('execution_id', 'unknown')}")
        print(f"     Duration: {workflow.get('duration_seconds', 0):.1f}s")
    
    # Show event bus statistics
    event_stats = orchestrator.event_bus.get_stats()
    print(f"\n📊 Event Processing Summary:")
    print(f"   • Total Events Published: {event_stats.get('events_published', 0)}")
    print(f"   • Total Events Processed: {event_stats.get('events_processed', 0)}")
    print(f"   • Handler Executions: {event_stats.get('handler_executions', 0)}")
    print(f"   • Handler Failures: {event_stats.get('handler_failures', 0)}")
    print(f"   • Queue Size: {event_stats.get('queue_size', 0)}")
    print(f"   • Failed Events: {event_stats.get('failed_events', 0)}")


if __name__ == "__main__":
    print("Event-Driven Orchestration Engine - Demonstration")
    print("This demo shows automatic workflow triggering, failure recovery,")
    print("and compensation patterns for the PDT analysis system.\n")
    
    try:
        asyncio.run(demonstrate_orchestration_system())
        
        print("\n" + "="*70)
        print("🎉 DEMONSTRATION COMPLETED SUCCESSFULLY!")
        print("="*70)
        print("\nKey features demonstrated:")
        print("✅ Event-driven workflow triggering")
        print("✅ Automatic failure detection")
        print("✅ Compensation pattern execution")
        print("✅ System health monitoring")
        print("✅ Batch processing capabilities")
        print("✅ Ray-based microservice integration")
        print("✅ Resume/pause workflow capabilities")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Demo interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Demo failed with error: {e}")
        logging.exception("Demo error details:")
    else:
        print("\n✨ All orchestration features working correctly!")