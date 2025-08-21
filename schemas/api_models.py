"""
Comprehensive Pydantic models for PDF processing API endpoints.
Provides strong typing for file uploads, processing parameters, and structured outputs.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator, HttpUrl, ConfigDict
from pydantic.types import PositiveInt, NonNegativeFloat, constr, conint

# Base Classes
class ProcessingStatus(str, Enum):
    """Status of document processing"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Priority(str, Enum):
    """Priority levels for recommendations"""
    HIGH = "high"
    MEDIUM = "medium" 
    LOW = "low"


class DifficultyLevel(str, Enum):
    """Implementation difficulty levels"""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class ComplianceStatus(str, Enum):
    """Compliance status for evaluation criteria"""
    CUMPLE = "cumple"
    CUMPLE_PARCIAL = "cumple_parcial"
    NO_CUMPLE = "no_cumple"


# File Upload and Processing Request Models

class FileUploadMetadata(BaseModel):
    """Metadata for uploaded files"""
    filename: constr(min_length=1, max_length=255) = Field(..., description="Original filename")
    content_type: str = Field(..., description="MIME type of the file")
    size_bytes: PositiveInt = Field(..., description="File size in bytes")
    upload_timestamp: datetime = Field(default_factory=datetime.utcnow, description="Upload timestamp")
    checksum: Optional[str] = Field(None, description="File checksum for integrity verification")

    @validator('content_type')
    def validate_content_type(cls, v):
        allowed_types = ['application/pdf', 'application/octet-stream']
        if v not in allowed_types:
            raise ValueError(f'Content type must be one of {allowed_types}')
        return v


class OCRConfiguration(BaseModel):
    """OCR processing configuration"""
    force_ocr: bool = Field(default=False, description="Force OCR on all pages")
    ocr_language: str = Field(default="es", description="OCR language code")
    ocr_confidence_threshold: NonNegativeFloat = Field(
        default=0.7, ge=0.0, le=1.0, description="Minimum OCR confidence threshold"
    )
    preprocessing_enabled: bool = Field(default=True, description="Enable image preprocessing for better OCR")


class TableExtractionConfig(BaseModel):
    """Table extraction configuration"""
    force_tables: bool = Field(default=False, description="Force table extraction")
    extraction_method: str = Field(default="auto", description="Table extraction method (auto, camelot, tabula)")
    quality_threshold: NonNegativeFloat = Field(
        default=0.5, ge=0.0, le=1.0, description="Minimum table quality threshold"
    )

    @validator('extraction_method')
    def validate_extraction_method(cls, v):
        allowed_methods = ['auto', 'camelot', 'tabula']
        if v not in allowed_methods:
            raise ValueError(f'Extraction method must be one of {allowed_methods}')
        return v


class EvaluationQuestion(BaseModel):
    """Individual evaluation question definition"""
    question_id: str = Field(..., description="Unique question identifier")
    dimension: str = Field(..., description="Related dimension (DE1, DE2, DE3, DE4)")
    text: str = Field(..., min_length=10, description="Question text")
    weight: NonNegativeFloat = Field(default=1.0, ge=0.0, le=1.0, description="Question weight")
    evaluation_criteria: List[str] = Field(default_factory=list, description="Evaluation criteria")
    expected_evidence_types: List[str] = Field(default_factory=list, description="Expected evidence types")


class MunicipalContext(BaseModel):
    """Municipal context for adaptive scoring"""
    municipality_code: str = Field(..., min_length=5, max_length=10, description="DANE municipality code")
    municipality_name: str = Field(..., min_length=1, max_length=100, description="Municipality name")
    department: str = Field(..., min_length=1, max_length=50, description="Department name")
    population: PositiveInt = Field(..., description="Total population")
    area_km2: NonNegativeFloat = Field(..., description="Territory area in km²")
    budget: NonNegativeFloat = Field(..., description="Annual budget in COP")
    gdp_per_capita: NonNegativeFloat = Field(..., description="GDP per capita in COP")
    urbanization_rate: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Urbanization rate (0-1)")
    
    # Development indices (0-1)
    education_index: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Education development index")
    health_index: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Health development index")
    poverty_index: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Poverty index")
    infrastructure_index: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Infrastructure index")
    governance_index: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Governance index")
    environmental_index: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Environmental index")
    
    # Historical and regional data
    previous_pdt_scores: Dict[str, float] = Field(default_factory=dict, description="Previous PDT evaluation scores")
    regional_indicators: Dict[str, float] = Field(default_factory=dict, description="Regional comparison indicators")
    temporal_features: Dict[str, Any] = Field(default_factory=dict, description="Temporal characteristics")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "municipality_code": "05001",
                "municipality_name": "Medellín", 
                "department": "Antioquia",
                "population": 2533424,
                "area_km2": 380.64,
                "budget": 7500000000000,
                "gdp_per_capita": 25000000,
                "urbanization_rate": 0.95,
                "education_index": 0.78,
                "health_index": 0.82,
                "poverty_index": 0.15,
                "infrastructure_index": 0.85,
                "governance_index": 0.72,
                "environmental_index": 0.68
            }
        }
    )


# Request Models

class PDTProcessingRequest(BaseModel):
    """Main PDT processing request"""
    gcs_uri: str = Field(..., description="GCS URI of the PDF file to process")
    file_metadata: Optional[FileUploadMetadata] = Field(None, description="File metadata information")
    
    # Processing configuration
    ocr_config: OCRConfiguration = Field(default_factory=OCRConfiguration, description="OCR configuration")
    table_config: TableExtractionConfig = Field(default_factory=TableExtractionConfig, description="Table extraction config")
    
    # Evaluation context
    municipal_context: Optional[MunicipalContext] = Field(None, description="Municipal context for adaptive analysis")
    evaluation_questions: Optional[List[EvaluationQuestion]] = Field(
        None, description="Custom evaluation questions"
    )
    
    # Processing options
    enable_adaptive_scoring: bool = Field(default=True, description="Enable adaptive scoring engine")
    enable_recommendations: bool = Field(default=True, description="Enable intelligent recommendations")
    processing_priority: Priority = Field(default=Priority.MEDIUM, description="Processing priority")
    
    # Output configuration
    output_formats: List[str] = Field(
        default=["jsonl", "parquet"], description="Desired output formats"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "gcs_uri": "gs://pdt-documents/ejemplo_pdt.pdf",
                "municipal_context": {
                    "municipality_code": "05001",
                    "municipality_name": "Medellín"
                },
                "ocr_config": {
                    "force_ocr": False,
                    "ocr_language": "es"
                }
            }
        }
    )


class ModelTrainingRequest(BaseModel):
    """Request for training adaptive models"""
    training_samples: List[Dict[str, Any]] = Field(
        ..., min_items=10, description="Historical training samples"
    )
    model_types: List[str] = Field(
        default=["dimension", "decalogo", "global"], description="Types of models to train"
    )
    validation_split: NonNegativeFloat = Field(
        default=0.2, ge=0.1, le=0.4, description="Validation split ratio"
    )
    hyperparameter_config: Optional[Dict[str, Any]] = Field(
        None, description="Custom hyperparameter configuration"
    )


# Quality and Performance Models

class QualityMetrics(BaseModel):
    """Document quality metrics"""
    completeness_index: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Document completeness (0-1)")
    coherence_score: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Logical coherence score (0-1)")
    readability_score: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Text readability score (0-1)")
    structure_quality: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Document structure quality (0-1)")
    
    # Content metrics
    tables_found: conint(ge=0) = Field(..., description="Number of tables detected")
    figures_found: conint(ge=0) = Field(..., description="Number of figures detected")
    ocr_pages_ratio: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Ratio of pages requiring OCR")
    
    # Section coverage
    mandatory_sections_present: List[str] = Field(default_factory=list, description="Present mandatory sections")
    missing_sections: List[str] = Field(default_factory=list, description="Missing mandatory sections")
    section_coverage_ratio: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Section coverage ratio")


class ProcessingMetrics(BaseModel):
    """Processing performance metrics"""
    processing_time_seconds: NonNegativeFloat = Field(..., description="Total processing time in seconds")
    pages_processed: PositiveInt = Field(..., description="Number of pages processed")
    ocr_time_seconds: Optional[NonNegativeFloat] = Field(None, description="OCR processing time")
    table_extraction_time_seconds: Optional[NonNegativeFloat] = Field(None, description="Table extraction time")
    scoring_time_seconds: Optional[NonNegativeFloat] = Field(None, description="Scoring calculation time")
    
    # Resource utilization
    memory_peak_mb: Optional[NonNegativeFloat] = Field(None, description="Peak memory usage in MB")
    cpu_time_seconds: Optional[NonNegativeFloat] = Field(None, description="CPU time consumed")


# Scoring and Analysis Models

class DimensionScore(BaseModel):
    """Score for a specific evaluation dimension"""
    dimension_id: str = Field(..., description="Dimension identifier (DE1, DE2, DE3, DE4)")
    dimension_name: str = Field(..., description="Human-readable dimension name")
    raw_score: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Raw calculated score")
    weighted_score: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Weighted score")
    predicted_score: Optional[NonNegativeFloat] = Field(
        None, ge=0.0, le=1.0, description="ML-predicted score"
    )
    compliance_status: ComplianceStatus = Field(..., description="Compliance status")
    
    # Supporting information
    contributing_questions: Dict[str, float] = Field(
        default_factory=dict, description="Question contributions to score"
    )
    evidence_count: conint(ge=0) = Field(default=0, description="Number of supporting evidence pieces")
    quality_indicators: Dict[str, float] = Field(
        default_factory=dict, description="Quality indicators for this dimension"
    )
    confidence_level: NonNegativeFloat = Field(
        default=1.0, ge=0.0, le=1.0, description="Confidence in score calculation"
    )


class DecalogoPointScore(BaseModel):
    """Score for a Decálogo development point"""
    point_id: str = Field(..., pattern=r"^P\d{1,2}$", description="Point identifier (P1-P10)")
    point_title: str = Field(..., description="Point title/description")
    raw_score: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Raw calculated score")
    weighted_score: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Weighted score")
    predicted_score: Optional[NonNegativeFloat] = Field(
        None, ge=0.0, le=1.0, description="ML-predicted score"
    )
    compliance_status: ComplianceStatus = Field(..., description="Compliance status")
    
    # Relationships
    related_dimensions: List[str] = Field(default_factory=list, description="Related evaluation dimensions")
    dimension_contributions: Dict[str, float] = Field(
        default_factory=dict, description="Contribution from each dimension"
    )
    
    # Thresholds and benchmarks
    compliance_thresholds: Dict[str, float] = Field(
        default_factory=dict, description="Compliance status thresholds"
    )
    regional_benchmark: Optional[float] = Field(None, description="Regional average for comparison")


class AdaptiveScoringResults(BaseModel):
    """Results from the adaptive scoring engine"""
    global_score: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Overall global score")
    predicted_global_score: Optional[NonNegativeFloat] = Field(
        None, ge=0.0, le=1.0, description="ML-predicted global score"
    )
    
    # Detailed scores
    dimension_scores: Dict[str, DimensionScore] = Field(
        default_factory=dict, description="Scores by evaluation dimension"
    )
    decalogo_scores: Dict[str, DecalogoPointScore] = Field(
        default_factory=dict, description="Scores by Decálogo point"
    )
    
    # Model insights
    feature_importance: Dict[str, float] = Field(
        default_factory=dict, description="Feature importance from ML models"
    )
    model_confidence: NonNegativeFloat = Field(
        default=1.0, ge=0.0, le=1.0, description="Overall model confidence"
    )
    prediction_quality_metrics: Dict[str, float] = Field(
        default_factory=dict, description="Quality metrics for predictions"
    )
    
    # Analysis metadata
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow, description="Analysis timestamp")
    model_version: str = Field(default="1.0", description="Scoring model version used")


# Recommendation Models

class ActionStep(BaseModel):
    """Individual action step for a recommendation"""
    step_id: str = Field(..., description="Unique step identifier")
    description: str = Field(..., min_length=10, description="Step description")
    estimated_time_weeks: Optional[PositiveInt] = Field(None, description="Estimated time to complete in weeks")
    required_resources: List[str] = Field(default_factory=list, description="Required resources")
    dependencies: List[str] = Field(default_factory=list, description="Dependencies on other steps")


class RecommendationItem(BaseModel):
    """Individual recommendation item"""
    recommendation_id: str = Field(..., description="Unique recommendation identifier")
    category: str = Field(..., description="Recommendation category")
    subcategory: Optional[str] = Field(None, description="Recommendation subcategory")
    
    # Content
    title: str = Field(..., min_length=5, max_length=200, description="Recommendation title")
    description: str = Field(..., min_length=20, description="Detailed description")
    rationale: str = Field(..., min_length=10, description="Rationale for the recommendation")
    
    # Prioritization
    priority: Priority = Field(..., description="Recommendation priority")
    expected_impact: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Expected impact (0-1)")
    confidence: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Recommendation confidence")
    implementation_difficulty: DifficultyLevel = Field(..., description="Implementation difficulty")
    
    # Implementation guidance
    action_steps: List[ActionStep] = Field(default_factory=list, description="Implementation steps")
    estimated_cost_range: Optional[str] = Field(None, description="Estimated cost range")
    success_indicators: List[str] = Field(default_factory=list, description="Success measurement indicators")
    
    # Relationships
    related_dimensions: List[str] = Field(default_factory=list, description="Related evaluation dimensions")
    related_decalogo_points: List[str] = Field(default_factory=list, description="Related Decálogo points")
    evidence_support: List[str] = Field(default_factory=list, description="Supporting evidence")
    
    # Context
    applicability_conditions: List[str] = Field(
        default_factory=list, description="Conditions for applicability"
    )
    risk_factors: List[str] = Field(default_factory=list, description="Associated risk factors")


class RecommendationSummary(BaseModel):
    """Summary statistics for recommendations"""
    total_recommendations: conint(ge=0) = Field(..., description="Total number of recommendations")
    by_priority: Dict[Priority, int] = Field(default_factory=dict, description="Count by priority level")
    by_category: Dict[str, int] = Field(default_factory=dict, description="Count by category")
    by_difficulty: Dict[DifficultyLevel, int] = Field(default_factory=dict, description="Count by difficulty")
    expected_total_impact: NonNegativeFloat = Field(..., description="Sum of expected impacts")
    average_confidence: NonNegativeFloat = Field(..., ge=0.0, le=1.0, description="Average confidence score")


class IntelligentRecommendations(BaseModel):
    """Complete intelligent recommendations output"""
    municipality_id: str = Field(..., description="Municipality identifier")
    municipality_name: str = Field(..., description="Municipality name")
    
    # Summary
    summary: RecommendationSummary = Field(..., description="Recommendations summary")
    
    # Detailed recommendations
    recommendations: List[RecommendationItem] = Field(
        default_factory=list, description="Detailed recommendations list"
    )
    
    # Analysis context
    gap_analysis: Dict[str, float] = Field(
        default_factory=dict, description="Performance gap analysis results"
    )
    feature_importance: Dict[str, float] = Field(
        default_factory=dict, description="Feature importance from scoring models"
    )
    
    # Generation metadata
    generation_timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Recommendations generation timestamp"
    )
    model_version: str = Field(default="1.0", description="Recommendation engine version")
    confidence_level: NonNegativeFloat = Field(
        default=1.0, ge=0.0, le=1.0, description="Overall confidence in recommendations"
    )


# Response Models

class ProcessingStatus(BaseModel):
    """Processing status information"""
    status: ProcessingStatus = Field(..., description="Current processing status")
    progress_percentage: NonNegativeFloat = Field(..., ge=0.0, le=100.0, description="Progress percentage")
    current_stage: str = Field(..., description="Current processing stage")
    estimated_completion_seconds: Optional[NonNegativeFloat] = Field(
        None, description="Estimated time to completion"
    )
    error_message: Optional[str] = Field(None, description="Error message if failed")


class PDTProcessingResponse(BaseModel):
    """PDT processing completion response"""
    # Processing identification
    pdt_id: str = Field(..., description="Unique PDT processing identifier")
    processing_timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Processing completion timestamp"
    )
    
    # Results
    package_uri: str = Field(..., description="GCS URI of the processed package")
    metadata_row_id: str = Field(..., description="BigQuery metadata row identifier")
    
    # Quality and performance
    quality_metrics: QualityMetrics = Field(..., description="Document quality metrics")
    processing_metrics: ProcessingMetrics = Field(..., description="Processing performance metrics")
    
    # Analysis results
    adaptive_scoring: Optional[AdaptiveScoringResults] = Field(
        None, description="Adaptive scoring results"
    )
    recommendations: Optional[IntelligentRecommendations] = Field(
        None, description="Intelligent recommendations"
    )
    
    # Validation
    validation_results: Dict[str, Any] = Field(
        default_factory=dict, description="Document validation results"
    )
    
    # Output artifacts
    output_artifacts: Dict[str, str] = Field(
        default_factory=dict, description="Generated output artifact URIs"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "pdt_id": "pdt_1703123456_abc123def456",
                "package_uri": "gs://pdt-packages/pdt_1703123456_abc123def456/package.jsonl",
                "metadata_row_id": "pdt_1703123456_abc123def456",
                "quality_metrics": {
                    "completeness_index": 0.85,
                    "coherence_score": 0.78,
                    "tables_found": 12,
                    "section_coverage_ratio": 0.92
                }
            }
        }
    )


class ModelTrainingResponse(BaseModel):
    """Response for model training operations"""
    training_id: str = Field(..., description="Unique training session identifier")
    status: str = Field(..., description="Training status")
    models_trained: List[str] = Field(default_factory=list, description="List of trained models")
    performance_metrics: Dict[str, Dict[str, float]] = Field(
        default_factory=dict, description="Performance metrics by model"
    )
    feature_importance: Dict[str, float] = Field(
        default_factory=dict, description="Aggregated feature importance"
    )
    training_duration_seconds: NonNegativeFloat = Field(..., description="Training duration")
    model_artifacts_uri: Optional[str] = Field(None, description="URI of saved model artifacts")


class SystemStatusResponse(BaseModel):
    """System status and health information"""
    system_status: str = Field(..., description="Overall system status")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Status timestamp")
    
    # Service health
    services: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict, description="Individual service status"
    )
    
    # Model status
    adaptive_models: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict, description="Adaptive model status"
    )
    
    # Performance metrics
    performance_stats: Dict[str, float] = Field(
        default_factory=dict, description="System performance statistics"
    )
    
    # Resource utilization
    resource_usage: Dict[str, float] = Field(
        default_factory=dict, description="Current resource utilization"
    )


# Error Response Models

class ValidationError(BaseModel):
    """Validation error detail"""
    field: str = Field(..., description="Field that failed validation")
    message: str = Field(..., description="Validation error message")
    invalid_value: Optional[Any] = Field(None, description="Invalid value provided")


class ErrorResponse(BaseModel):
    """Standardized error response"""
    error_code: str = Field(..., description="Unique error code")
    error_type: str = Field(..., description="Error type classification")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[str] = Field(None, description="Additional error details")
    validation_errors: List[ValidationError] = Field(
        default_factory=list, description="Field validation errors"
    )
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")
    request_id: Optional[str] = Field(None, description="Request identifier for tracking")


# Batch Processing Models

class BatchProcessingRequest(BaseModel):
    """Batch processing request for multiple PDTs"""
    batch_name: str = Field(..., min_length=1, max_length=100, description="Batch processing name")
    gcs_uris: List[str] = Field(..., min_items=1, max_items=100, description="List of GCS URIs to process")
    shared_config: PDTProcessingRequest = Field(..., description="Shared processing configuration")
    municipal_contexts: Optional[Dict[str, MunicipalContext]] = Field(
        None, description="Municipal contexts by GCS URI"
    )
    processing_mode: str = Field(
        default="parallel", description="Processing mode (parallel, sequential)"
    )

    @validator('processing_mode')
    def validate_processing_mode(cls, v):
        allowed_modes = ['parallel', 'sequential']
        if v not in allowed_modes:
            raise ValueError(f'Processing mode must be one of {allowed_modes}')
        return v


class BatchProcessingStatus(BaseModel):
    """Batch processing status"""
    batch_id: str = Field(..., description="Unique batch identifier")
    batch_name: str = Field(..., description="Batch name")
    total_items: PositiveInt = Field(..., description="Total items in batch")
    completed_items: conint(ge=0) = Field(..., description="Completed items count")
    failed_items: conint(ge=0) = Field(..., description="Failed items count")
    current_status: ProcessingStatus = Field(..., description="Current batch status")
    individual_results: List[PDTProcessingResponse] = Field(
        default_factory=list, description="Results for completed items"
    )
    estimated_completion_time: Optional[datetime] = Field(
        None, description="Estimated batch completion time"
    )