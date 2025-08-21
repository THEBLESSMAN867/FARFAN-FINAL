"""
Predefined workflow definitions for PDT analysis system
"""

from .models import WorkflowDefinition, WorkflowStep, EventType


def create_document_upload_workflow() -> WorkflowDefinition:
    """
    Workflow triggered when a document is uploaded
    """
    return WorkflowDefinition(
        id="document_upload",
        name="Document Upload Processing",
        version="1.0",
        description="Processes newly uploaded documents through the PDT analysis pipeline",
        triggers=[EventType.DOCUMENT_UPLOADED],
        global_timeout_seconds=1800,  # 30 minutes
        max_parallel_steps=3,
        steps=[
            WorkflowStep(
                id="validate_document",
                name="Document Validation",
                handler="validate_document_handler",
                timeout_seconds=60,
                retry_attempts=2,
                compensation_handler="cleanup_validation"
            ),
            WorkflowStep(
                id="extract_content",
                name="Content Extraction",
                handler="extract_content_handler",
                dependencies=["validate_document"],
                timeout_seconds=300,
                retry_attempts=3,
                compensation_handler="cleanup_extraction"
            ),
            WorkflowStep(
                id="initial_scoring",
                name="Initial Scoring Analysis",
                handler="initial_scoring_handler",
                dependencies=["extract_content"],
                timeout_seconds=180,
                retry_attempts=2
            ),
            WorkflowStep(
                id="adaptive_scoring",
                name="Adaptive Scoring Engine",
                handler="adaptive_scoring_handler",
                dependencies=["initial_scoring"],
                timeout_seconds=240,
                retry_attempts=2,
                compensation_handler="revert_scoring"
            ),
            WorkflowStep(
                id="generate_recommendations",
                name="Intelligent Recommendations",
                handler="recommendation_handler",
                dependencies=["adaptive_scoring"],
                timeout_seconds=120,
                retry_attempts=2,
                compensation_handler="cleanup_recommendations"
            ),
            WorkflowStep(
                id="finalize_processing",
                name="Finalize Document Processing",
                handler="finalize_processing_handler",
                dependencies=["generate_recommendations"],
                timeout_seconds=60,
                retry_attempts=1
            )
        ]
    )


def create_pdt_analysis_workflow() -> WorkflowDefinition:
    """
    Comprehensive PDT analysis workflow for detailed processing
    """
    return WorkflowDefinition(
        id="pdt_analysis",
        name="Comprehensive PDT Analysis",
        version="1.0",
        description="Full PDT analysis pipeline with advanced scoring and recommendations",
        triggers=[EventType.DOCUMENT_PROCESSED],
        global_timeout_seconds=2400,  # 40 minutes
        max_parallel_steps=4,
        steps=[
            WorkflowStep(
                id="prepare_analysis",
                name="Prepare Analysis Context",
                handler="prepare_analysis_handler",
                timeout_seconds=60,
                retry_attempts=2
            ),
            WorkflowStep(
                id="structural_analysis",
                name="Structural Document Analysis",
                handler="structural_analysis_handler",
                dependencies=["prepare_analysis"],
                timeout_seconds=300,
                retry_attempts=3,
                compensation_handler="cleanup_structural_analysis"
            ),
            WorkflowStep(
                id="content_analysis",
                name="Content Analysis",
                handler="content_analysis_handler",
                dependencies=["prepare_analysis"],
                timeout_seconds=360,
                retry_attempts=3,
                compensation_handler="cleanup_content_analysis"
            ),
            WorkflowStep(
                id="municipal_context_analysis",
                name="Municipal Context Analysis",
                handler="municipal_context_handler",
                dependencies=["prepare_analysis"],
                timeout_seconds=180,
                retry_attempts=2
            ),
            WorkflowStep(
                id="dimension_evaluation",
                name="Dimension-based Evaluation",
                handler="dimension_evaluation_handler",
                dependencies=["structural_analysis", "content_analysis"],
                timeout_seconds=240,
                retry_attempts=2,
                compensation_handler="revert_dimension_scores"
            ),
            WorkflowStep(
                id="decalogo_evaluation",
                name="Decalogo Evaluation",
                handler="decalogo_evaluation_handler",
                dependencies=["structural_analysis", "content_analysis"],
                timeout_seconds=240,
                retry_attempts=2,
                compensation_handler="revert_decalogo_scores"
            ),
            WorkflowStep(
                id="adaptive_scoring_refinement",
                name="Adaptive Scoring Refinement",
                handler="adaptive_scoring_refinement_handler",
                dependencies=["dimension_evaluation", "decalogo_evaluation", "municipal_context_analysis"],
                timeout_seconds=300,
                retry_attempts=2,
                compensation_handler="revert_adaptive_refinement"
            ),
            WorkflowStep(
                id="intelligent_recommendations",
                name="Generate Intelligent Recommendations",
                handler="intelligent_recommendations_handler",
                dependencies=["adaptive_scoring_refinement"],
                timeout_seconds=180,
                retry_attempts=2,
                compensation_handler="cleanup_recommendations"
            ),
            WorkflowStep(
                id="quality_assessment",
                name="Quality Assessment",
                handler="quality_assessment_handler",
                dependencies=["intelligent_recommendations"],
                timeout_seconds=120,
                retry_attempts=2
            ),
            WorkflowStep(
                id="generate_report",
                name="Generate Analysis Report",
                handler="generate_report_handler",
                dependencies=["quality_assessment"],
                timeout_seconds=180,
                retry_attempts=2,
                compensation_handler="cleanup_report"
            )
        ]
    )


def create_system_monitoring_workflow() -> WorkflowDefinition:
    """
    System monitoring and health check workflow
    """
    return WorkflowDefinition(
        id="system_monitoring",
        name="System Health Monitoring",
        version="1.0",
        description="Monitors system health and triggers maintenance actions",
        global_timeout_seconds=300,  # 5 minutes
        max_parallel_steps=3,
        steps=[
            WorkflowStep(
                id="check_system_health",
                name="System Health Check",
                handler="system_health_check_handler",
                timeout_seconds=60,
                retry_attempts=2
            ),
            WorkflowStep(
                id="check_queue_health",
                name="Queue Health Check",
                handler="queue_health_check_handler",
                dependencies=["check_system_health"],
                timeout_seconds=30,
                retry_attempts=2
            ),
            WorkflowStep(
                id="check_service_health",
                name="Service Health Check",
                handler="service_health_check_handler",
                dependencies=["check_system_health"],
                timeout_seconds=60,
                retry_attempts=2
            ),
            WorkflowStep(
                id="performance_metrics",
                name="Collect Performance Metrics",
                handler="performance_metrics_handler",
                dependencies=["check_queue_health", "check_service_health"],
                timeout_seconds=45,
                retry_attempts=1
            ),
            WorkflowStep(
                id="alert_if_needed",
                name="Generate Alerts if Needed",
                handler="alert_handler",
                dependencies=["performance_metrics"],
                timeout_seconds=30,
                retry_attempts=2
            )
        ]
    )


def create_failure_recovery_workflow() -> WorkflowDefinition:
    """
    Workflow for handling system failures and recovery
    """
    return WorkflowDefinition(
        id="failure_recovery",
        name="System Failure Recovery",
        version="1.0",
        description="Handles system failures and attempts automated recovery",
        triggers=[EventType.SYSTEM_ERROR],
        global_timeout_seconds=600,  # 10 minutes
        max_parallel_steps=2,
        steps=[
            WorkflowStep(
                id="analyze_failure",
                name="Analyze Failure",
                handler="analyze_failure_handler",
                timeout_seconds=60,
                retry_attempts=1
            ),
            WorkflowStep(
                id="attempt_recovery",
                name="Attempt Automated Recovery",
                handler="attempt_recovery_handler",
                dependencies=["analyze_failure"],
                timeout_seconds=240,
                retry_attempts=2,
                compensation_handler="rollback_recovery_attempt"
            ),
            WorkflowStep(
                id="verify_recovery",
                name="Verify Recovery Success",
                handler="verify_recovery_handler",
                dependencies=["attempt_recovery"],
                timeout_seconds=60,
                retry_attempts=2
            ),
            WorkflowStep(
                id="notify_recovery_status",
                name="Notify Recovery Status",
                handler="notify_recovery_handler",
                dependencies=["verify_recovery"],
                timeout_seconds=30,
                retry_attempts=1
            )
        ]
    )


def create_batch_processing_workflow() -> WorkflowDefinition:
    """
    Workflow for batch processing multiple documents
    """
    return WorkflowDefinition(
        id="batch_processing",
        name="Batch Document Processing",
        version="1.0",
        description="Processes multiple documents in batch with load balancing",
        global_timeout_seconds=3600,  # 60 minutes
        max_parallel_steps=5,
        steps=[
            WorkflowStep(
                id="prepare_batch",
                name="Prepare Batch Processing",
                handler="prepare_batch_handler",
                timeout_seconds=60,
                retry_attempts=2
            ),
            WorkflowStep(
                id="validate_batch",
                name="Validate Batch Documents",
                handler="validate_batch_handler",
                dependencies=["prepare_batch"],
                timeout_seconds=180,
                retry_attempts=2,
                compensation_handler="cleanup_batch_validation"
            ),
            WorkflowStep(
                id="process_documents",
                name="Process Documents in Parallel",
                handler="process_documents_batch_handler",
                dependencies=["validate_batch"],
                timeout_seconds=2400,  # 40 minutes
                retry_attempts=1,
                compensation_handler="cleanup_batch_processing"
            ),
            WorkflowStep(
                id="aggregate_results",
                name="Aggregate Batch Results",
                handler="aggregate_results_handler",
                dependencies=["process_documents"],
                timeout_seconds=180,
                retry_attempts=2
            ),
            WorkflowStep(
                id="generate_batch_report",
                name="Generate Batch Report",
                handler="generate_batch_report_handler",
                dependencies=["aggregate_results"],
                timeout_seconds=120,
                retry_attempts=2,
                compensation_handler="cleanup_batch_report"
            )
        ]
    )


# Registry of all available workflows
WORKFLOW_REGISTRY = {
    "document_upload": create_document_upload_workflow,
    "pdt_analysis": create_pdt_analysis_workflow,
    "system_monitoring": create_system_monitoring_workflow,
    "failure_recovery": create_failure_recovery_workflow,
    "batch_processing": create_batch_processing_workflow
}


def get_workflow_definition(workflow_id: str) -> WorkflowDefinition:
    """Get a workflow definition by ID"""
    if workflow_id not in WORKFLOW_REGISTRY:
        raise ValueError(f"Unknown workflow: {workflow_id}")
    
    return WORKFLOW_REGISTRY[workflow_id]()


def list_available_workflows() -> List[Dict[str, str]]:
    """List all available workflow definitions"""
    workflows = []
    for workflow_id, factory in WORKFLOW_REGISTRY.items():
        workflow = factory()
        workflows.append({
            'id': workflow.id,
            'name': workflow.name,
            'version': workflow.version,
            'description': workflow.description
        })
    return workflows