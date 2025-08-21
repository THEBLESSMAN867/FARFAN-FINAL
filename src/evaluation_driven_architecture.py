"""
Evaluation-Driven Architecture (EDA)
Bidirectional Integration Between System Modules and Evaluation Dimensions (DE1-DE4)

This module implements a foundational architectural pattern where evaluation frameworks
are not post-hoc analyses but integral components of the system design. Each operational
module is engineered to generate outputs that are semantically aligned with evaluation
criteria, ensuring rigorous assessability by design.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Type, Callable, Union
from enum import Enum
from datetime import datetime
from abc import ABC, abstractmethod
import logging
import json
import uuid
import inspect
from functools import wraps

# Import existing evaluation components
try:
    from .validation.mapping_validator import (
        MappingValidator, 
        ValidationSeverity, 
        ValidationIssue,
        ComprehensiveValidationResult
    )
    from .mapping.dnp_question_mapping import (
        DNPQuestionMappingSystem,
        QuestionMapping,
        DNPValueChainPosition,
        DecalogoPoint
    )
    MAPPING_SYSTEM_AVAILABLE = True
except ImportError:
    MAPPING_SYSTEM_AVAILABLE = False
    logging.warning("DNP mapping system not available. Using fallback implementations.")

try:
    from nlp_engine.models import QualityDimension, EvaluationResult, QualityScore
    from nlp_engine.evaluation import ResponseEvaluator
    NLP_ENGINE_AVAILABLE = True
except ImportError:
    NLP_ENGINE_AVAILABLE = False
    logging.warning("NLP engine evaluation system not available. Using fallback implementations.")

logger = logging.getLogger(__name__)

# ==================== EVALUATION DIMENSION DEFINITIONS ====================

class EvaluationDimension(Enum):
    """Core evaluation dimensions (DE1-DE4) with their specific assessment focus"""
    DE1 = "de1_intervention_logic"      # Lógica de intervención y coherencia interna
    DE2 = "de2_value_chain_coverage"    # Cobertura de cadena de valor temática
    DE3 = "de3_resource_planning"       # Planificación de recursos e implementación
    DE4 = "de4_complete_assessment"     # Evaluación integral de la cadena de valor

    @property
    def description(self) -> str:
        descriptions = {
            self.DE1: "Evalúa la lógica de intervención desde productos hasta impactos",
            self.DE2: "Verifica la cobertura completa de la cadena de valor temática",
            self.DE3: "Analiza la planificación de recursos e implementación",
            self.DE4: "Realiza evaluación integral de toda la cadena de valor"
        }
        return descriptions[self]

    @property
    def required_outputs(self) -> List[str]:
        """Define specific outputs each dimension requires from system modules"""
        outputs = {
            self.DE1: [
                "product_alignment_metrics",
                "result_coherence_indicators", 
                "impact_logic_chains",
                "intervention_completeness_scores"
            ],
            self.DE2: [
                "value_chain_coverage_maps",
                "thematic_inclusion_matrices",
                "decalogo_alignment_scores",
                "coverage_gap_analyses"
            ],
            self.DE3: [
                "resource_allocation_profiles",
                "implementation_timeline_metrics",
                "budget_coherence_indicators",
                "execution_feasibility_scores"
            ],
            self.DE4: [
                "comprehensive_chain_assessments",
                "integrated_quality_metrics",
                "holistic_coherence_scores",
                "system_completeness_indicators"
            ]
        }
        return outputs[self]


# ==================== EVALUATION-DRIVEN INTERFACES ====================

class EvaluationCapable(ABC):
    """Interface that all system modules must implement to be evaluation-driven"""
    
    @abstractmethod
    def get_evaluation_outputs(self, dimension: EvaluationDimension) -> Dict[str, Any]:
        """Generate specific outputs required by an evaluation dimension"""
        pass
    
    @abstractmethod
    def configure_for_evaluation(self, dimensions: List[EvaluationDimension]) -> None:
        """Configure module operations to optimize for specific evaluation dimensions"""
        pass
    
    @abstractmethod
    def validate_evaluation_readiness(self, dimension: EvaluationDimension) -> bool:
        """Verify if module can generate required outputs for a dimension"""
        pass


@dataclass
class EvaluationOutput:
    """Standardized output structure for evaluation-driven modules"""
    module_id: str
    dimension: EvaluationDimension
    output_type: str
    data: Any
    confidence: float
    generation_timestamp: datetime
    semantic_alignment_score: float  # How well aligned with evaluation criteria
    traceability_info: Dict[str, Any] = field(default_factory=dict)
    quality_metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EvaluationRequirement:
    """Defines specific requirements for evaluation-driven processing"""
    dimension: EvaluationDimension
    required_outputs: List[str]
    quality_thresholds: Dict[str, float]
    semantic_alignment_criteria: List[str]
    mandatory: bool = True
    weight: float = 1.0


# ==================== BIDIRECTIONAL INTEGRATION ENGINE ====================

class EvaluationDrivenEngine:
    """
    Core engine that orchestrates bidirectional relationships between 
    operational modules and evaluation dimensions
    """
    
    def __init__(self):
        self.registered_modules: Dict[str, EvaluationCapable] = {}
        self.dimension_requirements: Dict[EvaluationDimension, EvaluationRequirement] = {}
        self.evaluation_mappings: Dict[str, List[EvaluationDimension]] = {}
        self.output_cache: Dict[str, List[EvaluationOutput]] = {}
        
        # Initialize evaluation components if available
        self.mapping_system = None
        self.response_evaluator = None
        self._initialize_evaluation_components()
        
        # Load default dimension requirements
        self._load_dimension_requirements()
        
        logger.info("Evaluation-Driven Engine initialized")
    
    def _initialize_evaluation_components(self):
        """Initialize existing evaluation components for integration"""
        if MAPPING_SYSTEM_AVAILABLE:
            try:
                self.mapping_system = DNPQuestionMappingSystem()
                logger.info("Integrated with DNP mapping system")
            except Exception as e:
                logger.warning(f"Failed to initialize mapping system: {e}")
        
        if NLP_ENGINE_AVAILABLE:
            try:
                self.response_evaluator = ResponseEvaluator()
                logger.info("Integrated with NLP response evaluator")
            except Exception as e:
                logger.warning(f"Failed to initialize response evaluator: {e}")
    
    def _load_dimension_requirements(self):
        """Load evaluation requirements for each dimension"""
        for dimension in EvaluationDimension:
            self.dimension_requirements[dimension] = EvaluationRequirement(
                dimension=dimension,
                required_outputs=dimension.required_outputs,
                quality_thresholds={
                    "completeness": 0.85,
                    "coherence": 0.80,
                    "semantic_alignment": 0.75,
                    "traceability": 0.90
                },
                semantic_alignment_criteria=self._get_semantic_criteria(dimension)
            )
    
    def _get_semantic_criteria(self, dimension: EvaluationDimension) -> List[str]:
        """Get semantic alignment criteria for a dimension"""
        criteria_map = {
            EvaluationDimension.DE1: [
                "product_outcome_alignment",
                "logical_intervention_chain", 
                "causal_relationship_validity",
                "coherence_internal_consistency"
            ],
            EvaluationDimension.DE2: [
                "value_chain_completeness",
                "thematic_coverage_depth",
                "decalogo_point_alignment", 
                "systematic_inclusion_evidence"
            ],
            EvaluationDimension.DE3: [
                "resource_planning_adequacy",
                "implementation_feasibility",
                "budget_allocation_coherence",
                "timeline_realism_assessment"
            ],
            EvaluationDimension.DE4: [
                "holistic_chain_integration",
                "comprehensive_quality_assurance",
                "system_level_coherence",
                "complete_evaluability_evidence"
            ]
        }
        return criteria_map.get(dimension, [])
    
    def register_module(self, module_id: str, module: EvaluationCapable, 
                       evaluation_dimensions: List[EvaluationDimension]) -> None:
        """Register a module with its evaluation capabilities"""
        
        if not isinstance(module, EvaluationCapable):
            raise ValueError(f"Module {module_id} must implement EvaluationCapable interface")
        
        # Verify module can handle required dimensions
        for dimension in evaluation_dimensions:
            if not module.validate_evaluation_readiness(dimension):
                raise ValueError(f"Module {module_id} not ready for dimension {dimension}")
        
        self.registered_modules[module_id] = module
        self.evaluation_mappings[module_id] = evaluation_dimensions
        
        # Configure module for its assigned dimensions
        module.configure_for_evaluation(evaluation_dimensions)
        
        logger.info(f"Registered module {module_id} for dimensions: {[d.value for d in evaluation_dimensions]}")
    
    def generate_evaluation_outputs(self, module_id: str, 
                                  context: Dict[str, Any]) -> List[EvaluationOutput]:
        """Generate evaluation outputs from a specific module"""
        
        if module_id not in self.registered_modules:
            raise ValueError(f"Module {module_id} not registered")
        
        module = self.registered_modules[module_id]
        dimensions = self.evaluation_mappings[module_id]
        outputs = []
        
        for dimension in dimensions:
            try:
                # Generate outputs specifically designed for this dimension
                module_outputs = module.get_evaluation_outputs(dimension)
                
                # Convert to standardized format
                for output_type, data in module_outputs.items():
                    semantic_score = self._calculate_semantic_alignment(
                        data, dimension, output_type
                    )
                    
                    output = EvaluationOutput(
                        module_id=module_id,
                        dimension=dimension,
                        output_type=output_type,
                        data=data,
                        confidence=context.get('confidence', 0.8),
                        generation_timestamp=datetime.now(),
                        semantic_alignment_score=semantic_score,
                        traceability_info={
                            "context": context,
                            "generation_method": "evaluation_driven"
                        }
                    )
                    
                    outputs.append(output)
                    
                logger.debug(f"Generated {len(module_outputs)} outputs for {module_id}:{dimension.value}")
                
            except Exception as e:
                logger.error(f"Error generating outputs for {module_id}:{dimension.value}: {e}")
                continue
        
        # Cache outputs
        cache_key = f"{module_id}_{datetime.now().isoformat()}"
        self.output_cache[cache_key] = outputs
        
        return outputs
    
    def _calculate_semantic_alignment(self, data: Any, dimension: EvaluationDimension, 
                                    output_type: str) -> float:
        """Calculate semantic alignment score between output and dimension requirements"""
        
        try:
            # Get required criteria for this dimension
            criteria = self.dimension_requirements[dimension].semantic_alignment_criteria
            
            if not criteria:
                return 0.7  # Default alignment score
            
            # Convert data to text for analysis
            if isinstance(data, dict):
                text = json.dumps(data, ensure_ascii=False)
            elif isinstance(data, (list, tuple)):
                text = ' '.join(str(item) for item in data)
            else:
                text = str(data)
            
            # Simple keyword-based alignment scoring
            text_lower = text.lower()
            matches = 0
            
            for criterion in criteria:
                criterion_words = criterion.split('_')
                if any(word in text_lower for word in criterion_words):
                    matches += 1
            
            alignment_score = matches / len(criteria) if criteria else 0.5
            
            # Boost score for output types that match dimension requirements
            required_outputs = dimension.required_outputs
            if output_type in required_outputs:
                alignment_score = min(1.0, alignment_score + 0.2)
            
            return alignment_score
            
        except Exception as e:
            logger.error(f"Error calculating semantic alignment: {e}")
            return 0.5  # Conservative fallback
    
    def evaluate_system_performance(self, evaluation_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Comprehensive evaluation of system performance across all dimensions
        using the bidirectional architecture
        """
        
        evaluation_results = {
            "overall_score": 0.0,
            "dimension_scores": {},
            "module_performances": {},
            "integration_metrics": {},
            "recommendations": []
        }
        
        total_weighted_score = 0.0
        total_weight = 0.0
        
        # Evaluate each dimension
        for dimension in EvaluationDimension:
            dimension_score = self._evaluate_dimension(dimension, evaluation_context)
            evaluation_results["dimension_scores"][dimension.value] = dimension_score
            
            # Weight by dimension importance
            weight = self.dimension_requirements[dimension].weight
            total_weighted_score += dimension_score["score"] * weight
            total_weight += weight
        
        # Calculate overall score
        evaluation_results["overall_score"] = total_weighted_score / total_weight if total_weight > 0 else 0.0
        
        # Evaluate individual modules
        for module_id, module in self.registered_modules.items():
            module_score = self._evaluate_module_performance(module_id, evaluation_context)
            evaluation_results["module_performances"][module_id] = module_score
        
        # Calculate integration metrics
        evaluation_results["integration_metrics"] = self._calculate_integration_metrics()
        
        # Generate system-level recommendations
        evaluation_results["recommendations"] = self._generate_system_recommendations(evaluation_results)
        
        logger.info(f"System evaluation completed. Overall score: {evaluation_results['overall_score']:.2f}")
        
        return evaluation_results
    
    def _evaluate_dimension(self, dimension: EvaluationDimension, 
                          context: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate performance for a specific dimension"""
        
        dimension_result = {
            "score": 0.0,
            "completeness": 0.0,
            "quality": 0.0,
            "semantic_alignment": 0.0,
            "contributing_modules": [],
            "issues": []
        }
        
        # Find modules that contribute to this dimension
        contributing_modules = [
            module_id for module_id, dimensions in self.evaluation_mappings.items()
            if dimension in dimensions
        ]
        
        if not contributing_modules:
            dimension_result["issues"].append(f"No modules configured for {dimension.value}")
            return dimension_result
        
        dimension_result["contributing_modules"] = contributing_modules
        
        # Collect outputs from contributing modules
        all_outputs = []
        for module_id in contributing_modules:
            try:
                outputs = self.generate_evaluation_outputs(module_id, context)
                dimension_outputs = [o for o in outputs if o.dimension == dimension]
                all_outputs.extend(dimension_outputs)
            except Exception as e:
                dimension_result["issues"].append(f"Error from module {module_id}: {str(e)}")
        
        if not all_outputs:
            dimension_result["issues"].append(f"No outputs generated for {dimension.value}")
            return dimension_result
        
        # Calculate dimension metrics
        dimension_result["completeness"] = self._calculate_completeness(dimension, all_outputs)
        dimension_result["quality"] = sum(o.confidence for o in all_outputs) / len(all_outputs)
        dimension_result["semantic_alignment"] = sum(o.semantic_alignment_score for o in all_outputs) / len(all_outputs)
        
        # Overall dimension score
        dimension_result["score"] = (
            dimension_result["completeness"] * 0.4 +
            dimension_result["quality"] * 0.3 +
            dimension_result["semantic_alignment"] * 0.3
        ) * 100
        
        return dimension_result
    
    def _calculate_completeness(self, dimension: EvaluationDimension, 
                              outputs: List[EvaluationOutput]) -> float:
        """Calculate completeness score for a dimension based on required outputs"""
        
        required_outputs = set(dimension.required_outputs)
        generated_outputs = set(o.output_type for o in outputs)
        
        coverage = len(generated_outputs.intersection(required_outputs))
        total_required = len(required_outputs)
        
        return coverage / total_required if total_required > 0 else 0.0
    
    def _evaluate_module_performance(self, module_id: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate individual module performance"""
        
        module_result = {
            "overall_score": 0.0,
            "evaluation_readiness": 0.0,
            "output_quality": 0.0,
            "dimension_coverage": 0.0,
            "issues": []
        }
        
        if module_id not in self.registered_modules:
            module_result["issues"].append("Module not registered")
            return module_result
        
        module = self.registered_modules[module_id]
        assigned_dimensions = self.evaluation_mappings[module_id]
        
        # Check evaluation readiness
        readiness_scores = []
        for dimension in assigned_dimensions:
            try:
                ready = module.validate_evaluation_readiness(dimension)
                readiness_scores.append(1.0 if ready else 0.0)
            except Exception as e:
                module_result["issues"].append(f"Readiness check failed for {dimension.value}: {str(e)}")
                readiness_scores.append(0.0)
        
        module_result["evaluation_readiness"] = sum(readiness_scores) / len(readiness_scores) if readiness_scores else 0.0
        
        # Evaluate output quality
        try:
            outputs = self.generate_evaluation_outputs(module_id, context)
            if outputs:
                module_result["output_quality"] = sum(o.confidence for o in outputs) / len(outputs)
                module_result["dimension_coverage"] = len(set(o.dimension for o in outputs)) / len(assigned_dimensions)
            else:
                module_result["issues"].append("No outputs generated")
        except Exception as e:
            module_result["issues"].append(f"Output generation failed: {str(e)}")
        
        # Calculate overall module score
        module_result["overall_score"] = (
            module_result["evaluation_readiness"] * 0.3 +
            module_result["output_quality"] * 0.4 +
            module_result["dimension_coverage"] * 0.3
        ) * 100
        
        return module_result
    
    def _calculate_integration_metrics(self) -> Dict[str, float]:
        """Calculate metrics showing how well the system integrates evaluation and operation"""
        
        metrics = {
            "module_registration_coverage": 0.0,
            "dimension_assignment_balance": 0.0, 
            "bidirectional_coherence": 0.0,
            "semantic_alignment_consistency": 0.0
        }
        
        # Module registration coverage
        if self.registered_modules:
            metrics["module_registration_coverage"] = 1.0
        
        # Dimension assignment balance
        dimension_counts = {}
        for dimensions in self.evaluation_mappings.values():
            for dimension in dimensions:
                dimension_counts[dimension] = dimension_counts.get(dimension, 0) + 1
        
        if dimension_counts:
            max_count = max(dimension_counts.values())
            min_count = min(dimension_counts.values())
            metrics["dimension_assignment_balance"] = min_count / max_count if max_count > 0 else 1.0
        
        # Bidirectional coherence (simplified)
        total_mappings = sum(len(dims) for dims in self.evaluation_mappings.values())
        total_possible = len(self.registered_modules) * len(EvaluationDimension)
        metrics["bidirectional_coherence"] = total_mappings / total_possible if total_possible > 0 else 0.0
        
        # Semantic alignment consistency
        all_outputs = []
        for outputs_list in self.output_cache.values():
            all_outputs.extend(outputs_list)
        
        if all_outputs:
            alignment_scores = [o.semantic_alignment_score for o in all_outputs]
            # Calculate consistency as inverse of variance
            if len(alignment_scores) > 1:
                mean_alignment = sum(alignment_scores) / len(alignment_scores)
                variance = sum((score - mean_alignment) ** 2 for score in alignment_scores) / len(alignment_scores)
                metrics["semantic_alignment_consistency"] = max(0.0, 1.0 - variance)
            else:
                metrics["semantic_alignment_consistency"] = 1.0
        
        return metrics
    
    def _generate_system_recommendations(self, evaluation_results: Dict[str, Any]) -> List[str]:
        """Generate system-level recommendations based on evaluation results"""
        
        recommendations = []
        
        overall_score = evaluation_results.get("overall_score", 0.0)
        dimension_scores = evaluation_results.get("dimension_scores", {})
        module_performances = evaluation_results.get("module_performances", {})
        integration_metrics = evaluation_results.get("integration_metrics", {})
        
        # Overall score recommendations
        if overall_score < 60:
            recommendations.append("Sistema requiere mejoras fundamentales en arquitectura orientada a evaluación")
        elif overall_score < 80:
            recommendations.append("Sistema necesita optimizaciones para mejorar alineación evaluativa")
        
        # Dimension-specific recommendations
        for dim_name, dim_result in dimension_scores.items():
            if isinstance(dim_result, dict) and dim_result.get("score", 0) < 70:
                recommendations.append(f"Mejorar cobertura y calidad para dimensión {dim_name}")
        
        # Module performance recommendations
        low_performing_modules = [
            module_id for module_id, result in module_performances.items()
            if isinstance(result, dict) and result.get("overall_score", 0) < 70
        ]
        if low_performing_modules:
            recommendations.append(f"Optimizar módulos con bajo rendimiento: {', '.join(low_performing_modules)}")
        
        # Integration recommendations
        if integration_metrics.get("bidirectional_coherence", 0) < 0.7:
            recommendations.append("Fortalecer la coherencia bidireccional entre módulos y dimensiones evaluativas")
        
        if integration_metrics.get("semantic_alignment_consistency", 0) < 0.6:
            recommendations.append("Mejorar consistencia en alineación semántica entre módulos")
        
        # Default recommendation if system is performing well
        if not recommendations:
            recommendations.append("Sistema mantiene arquitectura sólida orientada a evaluación. Continuar monitoreo.")
        
        return recommendations
    
    def get_architecture_status(self) -> Dict[str, Any]:
        """Get current status of the evaluation-driven architecture"""
        
        return {
            "architecture_version": "1.0_evaluation_driven",
            "registered_modules": list(self.registered_modules.keys()),
            "dimension_coverage": {
                dim.value: [
                    module_id for module_id, dims in self.evaluation_mappings.items()
                    if dim in dims
                ] for dim in EvaluationDimension
            },
            "integration_status": {
                "mapping_system": self.mapping_system is not None,
                "response_evaluator": self.response_evaluator is not None
            },
            "cache_status": {
                "cached_outputs": len(self.output_cache),
                "total_cached_items": sum(len(outputs) for outputs in self.output_cache.values())
            }
        }


# ==================== DECORATOR FOR EVALUATION-DRIVEN MODULES ====================

def evaluation_driven(dimensions: List[EvaluationDimension]):
    """
    Decorator to mark and configure classes as evaluation-driven modules
    """
    def decorator(cls: Type):
        # Ensure class implements EvaluationCapable
        if not issubclass(cls, EvaluationCapable):
            raise ValueError(f"Class {cls.__name__} must implement EvaluationCapable to use @evaluation_driven")
        
        # Add dimension information to class
        cls._evaluation_dimensions = dimensions
        cls._evaluation_driven = True
        
        # Wrap methods to ensure evaluation outputs
        original_init = cls.__init__
        
        def enhanced_init(self, *args, **kwargs):
            original_init(self, *args, **kwargs)
            # Auto-configure for evaluation
            if hasattr(self, 'configure_for_evaluation'):
                self.configure_for_evaluation(dimensions)
        
        cls.__init__ = enhanced_init
        
        return cls
    
    return decorator


# ==================== EXAMPLE IMPLEMENTATIONS ====================

@evaluation_driven([EvaluationDimension.DE1, EvaluationDimension.DE2])
class ExampleProcessingModule(EvaluationCapable):
    """Example of an evaluation-driven processing module"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.evaluation_optimizations = {}
        logger.info(f"Initialized {self.__class__.__name__} as evaluation-driven module")
    
    def get_evaluation_outputs(self, dimension: EvaluationDimension) -> Dict[str, Any]:
        """Generate evaluation-specific outputs"""
        
        if dimension == EvaluationDimension.DE1:
            return {
                "product_alignment_metrics": {
                    "alignment_score": 0.85,
                    "coherence_indicators": ["high", "medium", "high"],
                    "completeness_measure": 0.90
                },
                "intervention_completeness_scores": {
                    "logic_chain_score": 0.82,
                    "causal_relationship_strength": 0.78
                }
            }
        
        elif dimension == EvaluationDimension.DE2:
            return {
                "value_chain_coverage_maps": {
                    "coverage_percentage": 0.88,
                    "gap_areas": ["productos intermedios", "seguimiento"],
                    "strength_areas": ["insumos", "actividades"]
                },
                "thematic_inclusion_matrices": {
                    "decalogo_coverage": 0.75,
                    "systematic_inclusion": True
                }
            }
        
        return {}
    
    def configure_for_evaluation(self, dimensions: List[EvaluationDimension]) -> None:
        """Configure processing to optimize for specific evaluation dimensions"""
        
        for dimension in dimensions:
            if dimension == EvaluationDimension.DE1:
                self.evaluation_optimizations[dimension] = {
                    "focus_on_coherence": True,
                    "track_intervention_logic": True,
                    "measure_completeness": True
                }
            elif dimension == EvaluationDimension.DE2:
                self.evaluation_optimizations[dimension] = {
                    "map_value_chain": True,
                    "analyze_thematic_coverage": True,
                    "assess_systematic_inclusion": True
                }
        
        logger.info(f"Configured module for {len(dimensions)} evaluation dimensions")
    
    def validate_evaluation_readiness(self, dimension: EvaluationDimension) -> bool:
        """Validate readiness to generate evaluation outputs"""
        
        if dimension in [EvaluationDimension.DE1, EvaluationDimension.DE2]:
            return dimension in self.evaluation_optimizations
        
        return False


# ==================== USAGE DEMONSTRATION ====================

def demonstrate_evaluation_driven_architecture():
    """Demonstrate the evaluation-driven architecture in action"""
    
    print("=== EVALUATION-DRIVEN ARCHITECTURE DEMONSTRATION ===")
    print()
    
    # Initialize the evaluation-driven engine
    engine = EvaluationDrivenEngine()
    
    print("✓ Evaluation-Driven Engine initialized")
    print("✓ Bidirectional integration configured")
    print("✓ Semantic alignment systems active")
    print()
    
    # Register an example module
    example_module = ExampleProcessingModule()
    engine.register_module(
        "processing_module_1",
        example_module,
        [EvaluationDimension.DE1, EvaluationDimension.DE2]
    )
    
    print("✓ Example module registered with evaluation capabilities")
    print()
    
    # Generate evaluation outputs
    context = {
        "document_type": "PDT",
        "confidence": 0.85,
        "processing_mode": "evaluation_driven"
    }
    
    outputs = engine.generate_evaluation_outputs("processing_module_1", context)
    print(f"✓ Generated {len(outputs)} evaluation-aligned outputs")
    
    for output in outputs:
        print(f"  - {output.dimension.value}: {output.output_type} (alignment: {output.semantic_alignment_score:.2f})")
    print()
    
    # Perform system evaluation
    evaluation_results = engine.evaluate_system_performance(context)
    
    print(f"✓ System evaluation completed")
    print(f"  Overall Score: {evaluation_results['overall_score']:.1f}/100")
    print(f"  Dimensions evaluated: {len(evaluation_results['dimension_scores'])}")
    print(f"  Modules assessed: {len(evaluation_results['module_performances'])}")
    print()
    
    print("Recommendations:")
    for rec in evaluation_results['recommendations']:
        print(f"  • {rec}")
    print()
    
    # Show architecture status
    status = engine.get_architecture_status()
    print("Architecture Status:")
    print(json.dumps(status, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    demonstrate_evaluation_driven_architecture()