from typing import Dict, List, Optional, Any
from enum import Enum
from datetime import datetime
import numpy as np
from pydantic import Field, validator

from .base import BaseModel


class MunicipalCategory(str, Enum):
    """Administrative categories for municipalities."""
    SPECIAL = "especial"
    FIRST = "primera"
    SECOND = "segunda" 
    THIRD = "tercera"
    FOURTH = "cuarta"
    FIFTH = "quinta"
    SIXTH = "sexta"


class ConflictStatus(str, Enum):
    """Conflict affectation status."""
    HIGH_CONFLICT = "alto_conflicto"
    MEDIUM_CONFLICT = "conflicto_medio"
    LOW_CONFLICT = "bajo_conflicto"
    POST_CONFLICT = "postconflicto"
    NONE = "ninguno"


class BorderType(str, Enum):
    """Border type classification."""
    INTERNATIONAL = "internacional"
    DEPARTMENTAL = "departamental"
    INTERNAL = "interno"
    COASTAL = "costero"
    NONE = "ninguno"


class DocumentFeatures(BaseModel):
    """Comprehensive document-level features extracted from PDT."""
    
    # Textual characteristics
    total_length: int = Field(..., ge=0, description="Total document length in characters")
    word_count: int = Field(..., ge=0, description="Total word count")
    paragraph_count: int = Field(..., ge=0, description="Number of paragraphs")
    section_count: int = Field(..., ge=0, description="Number of sections")
    
    # Complexity metrics
    avg_sentence_length: float = Field(..., ge=0.0, description="Average sentence length")
    lexical_diversity: float = Field(..., ge=0.0, le=1.0, description="Lexical diversity ratio")
    readability_score: float = Field(..., ge=0.0, le=100.0, description="Readability score")
    technical_term_density: float = Field(..., ge=0.0, le=1.0, description="Density of technical terms")
    
    # Structural completeness
    section_completeness: Dict[str, float] = Field(default_factory=dict, 
        description="Completeness score for each required section")
    missing_sections: List[str] = Field(default_factory=list, 
        description="List of missing mandatory sections")
    structural_score: float = Field(..., ge=0.0, le=1.0, 
        description="Overall structural completeness score")
    
    # Evidence density
    evidence_per_section: Dict[str, int] = Field(default_factory=dict,
        description="Number of evidence pieces per section")
    citation_count: int = Field(default=0, ge=0, description="Total citations")
    reference_count: int = Field(default=0, ge=0, description="Total references")
    evidence_density: float = Field(..., ge=0.0, description="Evidence per 1000 words")
    
    # Indicator richness
    quantitative_indicators: int = Field(default=0, ge=0, 
        description="Number of quantitative indicators")
    qualitative_indicators: int = Field(default=0, ge=0,
        description="Number of qualitative indicators")
    baseline_indicators: int = Field(default=0, ge=0,
        description="Number of baseline indicators present")
    target_indicators: int = Field(default=0, ge=0,
        description="Number of target indicators present")
    indicator_richness: float = Field(..., ge=0.0, le=1.0,
        description="Overall indicator richness score")
    
    # Budget detail level
    budget_items_count: int = Field(default=0, ge=0, description="Number of budget line items")
    budget_detail_level: float = Field(..., ge=0.0, le=1.0,
        description="Level of budget detail (0=aggregate, 1=highly detailed)")
    cost_per_objective: Dict[str, float] = Field(default_factory=dict,
        description="Cost allocation per strategic objective")
    financing_sources_count: int = Field(default=0, ge=0,
        description="Number of different financing sources")
    
    # Content distribution
    dimension_balance: Dict[str, float] = Field(default_factory=dict,
        description="Content distribution across evaluation dimensions")
    thematic_coverage: Dict[str, float] = Field(default_factory=dict,
        description="Coverage of thematic clusters")
    content_entropy: float = Field(..., ge=0.0, description="Content distribution entropy")
    
    # Temporal characteristics
    planning_horizon_years: int = Field(..., ge=1, le=20, description="Planning horizon in years")
    milestone_count: int = Field(default=0, ge=0, description="Number of temporal milestones")
    temporal_specificity: float = Field(..., ge=0.0, le=1.0,
        description="Temporal specificity of objectives and activities")


class MunicipalContext(BaseModel):
    """Municipal context characteristics for predictive modeling."""
    
    # Basic demographics
    total_population: int = Field(..., ge=0, description="Total municipal population")
    urban_population: int = Field(..., ge=0, description="Urban population")
    rural_population: int = Field(..., ge=0, description="Rural population")
    population_density: float = Field(..., ge=0.0, description="Population per km²")
    
    # Administrative characteristics
    municipal_category: MunicipalCategory = Field(..., description="Municipal administrative category")
    department: str = Field(..., description="Department name")
    region: str = Field(..., description="Geographic region")
    
    # Geographic characteristics
    total_area_km2: float = Field(..., ge=0.0, description="Total area in km²")
    altitude_masl: Optional[int] = Field(None, ge=0, description="Altitude in meters above sea level")
    border_type: BorderType = Field(default=BorderType.NONE, description="Border classification")
    
    # Conflict and security
    conflict_status: ConflictStatus = Field(default=ConflictStatus.NONE, 
        description="Conflict affectation level")
    security_index: Optional[float] = Field(None, ge=0.0, le=10.0,
        description="Security index (0-10 scale)")
    
    # Socioeconomic indicators
    poverty_index: Optional[float] = Field(None, ge=0.0, le=100.0,
        description="Multidimensional poverty index")
    unsatisfied_basic_needs: Optional[float] = Field(None, ge=0.0, le=100.0,
        description="Percentage with unsatisfied basic needs")
    development_index: Optional[float] = Field(None, ge=0.0, le=1.0,
        description="Municipal development index")
    
    # Institutional capacity
    mayor_education_level: Optional[str] = Field(None, description="Mayor's education level")
    planning_office_exists: bool = Field(default=False, description="Has dedicated planning office")
    previous_plan_experience: bool = Field(default=False, 
        description="Has experience with previous development plans")
    technical_staff_count: Optional[int] = Field(None, ge=0,
        description="Number of technical planning staff")
    
    # Economic characteristics
    main_economic_activities: List[str] = Field(default_factory=list,
        description="Main economic sectors")
    budget_per_capita: Optional[float] = Field(None, ge=0.0,
        description="Municipal budget per capita")
    fiscal_performance: Optional[float] = Field(None, ge=0.0, le=100.0,
        description="Fiscal performance indicator")


class FeatureImportance(BaseModel):
    """Feature importance scores for predictive models."""
    
    feature_name: str = Field(..., description="Name of the feature")
    importance_score: float = Field(..., ge=0.0, le=1.0, description="Importance score (0-1)")
    feature_type: str = Field(..., description="Type of feature (document/municipal/temporal)")
    category: str = Field(..., description="Feature category")
    
    @validator('feature_name')
    def validate_feature_name(cls, v):
        if not v or not v.strip():
            raise ValueError("Feature name cannot be empty")
        return v.strip()


class PredictiveModel(BaseModel):
    """Predictive model configuration and performance metrics."""
    
    model_id: str = Field(..., description="Unique model identifier")
    model_type: str = Field(..., description="Type of predictive model")
    version: str = Field(..., description="Model version")
    
    # Training information
    training_date: datetime = Field(..., description="Model training date")
    training_samples: int = Field(..., ge=0, description="Number of training samples")
    validation_samples: int = Field(..., ge=0, description="Number of validation samples")
    
    # Performance metrics
    accuracy: float = Field(..., ge=0.0, le=1.0, description="Model accuracy")
    precision: float = Field(..., ge=0.0, le=1.0, description="Model precision")
    recall: float = Field(..., ge=0.0, le=1.0, description="Model recall")
    f1_score: float = Field(..., ge=0.0, le=1.0, description="F1 score")
    mae: float = Field(..., ge=0.0, description="Mean Absolute Error")
    rmse: float = Field(..., ge=0.0, description="Root Mean Square Error")
    r2_score: float = Field(..., ge=-1.0, le=1.0, description="R² coefficient")
    
    # Feature importance
    feature_importance: List[FeatureImportance] = Field(default_factory=list,
        description="Feature importance rankings")
    
    # Model parameters
    hyperparameters: Dict[str, Any] = Field(default_factory=dict,
        description="Model hyperparameters")
    feature_selection: List[str] = Field(default_factory=list,
        description="Selected features for the model")
    
    # Model metadata
    target_variable: str = Field(..., description="Target variable being predicted")
    evaluation_criteria: List[str] = Field(default_factory=list,
        description="Evaluation criteria the model predicts")
    cross_validation_scores: List[float] = Field(default_factory=list,
        description="Cross-validation scores")
    
    def get_top_features(self, n: int = 10) -> List[FeatureImportance]:
        """Get top N most important features."""
        return sorted(
            self.feature_importance, 
            key=lambda x: x.importance_score, 
            reverse=True
        )[:n]
    
    def get_features_by_type(self, feature_type: str) -> List[FeatureImportance]:
        """Get features filtered by type."""
        return [f for f in self.feature_importance if f.feature_type == feature_type]