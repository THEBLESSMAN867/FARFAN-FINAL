"""
Response evaluation module for assessing quality dimensions
"""
import logging
from typing import Dict, List, Optional
import uuid
from datetime import datetime

from .models import (
    ResponseObject, EvaluationResult, QualityScore, QualityDimension
)
from .scoring import MultiCriteriaScorer

logger = logging.getLogger(__name__)


class ResponseEvaluator:
    """Main evaluator class for assessing response quality across multiple dimensions"""
    
    def __init__(self, 
                 quality_threshold: float = 75.0,
                 dimension_weights: Optional[Dict[QualityDimension, float]] = None):
        """
        Initialize the response evaluator
        
        Args:
            quality_threshold: Overall quality threshold for acceptance
            dimension_weights: Custom weights for quality dimensions
        """
        self.quality_threshold = quality_threshold
        self.scorer = MultiCriteriaScorer()
        
        # Default dimension weights
        self.dimension_weights = dimension_weights or {
            QualityDimension.COMPLETITUD: 0.25,
            QualityDimension.COHERENCIA: 0.30,
            QualityDimension.ROBUSTEZ: 0.20,
            QualityDimension.ALINEACION_NORMATIVA: 0.25
        }
        
        logger.info(f"ResponseEvaluator initialized with threshold: {quality_threshold}")
    
    def _get_qualitative_assessment(self, score: float) -> str:
        """Convert numerical score to qualitative assessment"""
        if score >= 90:
            return "Excelente"
        elif score >= 80:
            return "Muy Bueno"
        elif score >= 70:
            return "Bueno"
        elif score >= 60:
            return "Regular"
        else:
            return "Deficiente"
    
    def _generate_recommendations(self, quality_scores: Dict[QualityDimension, QualityScore]) -> List[str]:
        """Generate improvement recommendations based on quality scores"""
        recommendations = []
        
        for dimension, score in quality_scores.items():
            if score.numerical_score < self.scorer.quality_thresholds[dimension]:
                if dimension == QualityDimension.COMPLETITUD:
                    recommendations.append("Incluir más tipos de evidencia para mejorar la completitud")
                elif dimension == QualityDimension.COHERENCIA:
                    recommendations.append("Mejorar la transición entre párrafos y la integración de evidencia")
                elif dimension == QualityDimension.ROBUSTEZ:
                    recommendations.append("Fortalecer la evidencia con fuentes más confiables")
                elif dimension == QualityDimension.ALINEACION_NORMATIVA:
                    recommendations.append("Verificar cumplimiento con estándares DNP y Decálogo")
        
        return recommendations
    
    def evaluate_response(self, response: ResponseObject, response_id: Optional[str] = None) -> EvaluationResult:
        """
        Evaluate a response across all quality dimensions
        
        Args:
            response: ResponseObject to evaluate
            response_id: Optional response identifier
            
        Returns:
            EvaluationResult with scores and assessments
        """
        if response_id is None:
            response_id = str(uuid.uuid4())
        
        logger.info(f"Starting evaluation for response {response_id}")
        
        try:
            # Calculate quality scores for each dimension
            dimension_scores = self.scorer.calculate_quality_scores(response)
            
            quality_scores = {}
            numerical_scores = {}
            
            for dimension, (score, criteria_scores) in dimension_scores.items():
                quality_score = QualityScore(
                    dimension=dimension,
                    numerical_score=score,
                    qualitative_assessment=self._get_qualitative_assessment(score),
                    criteria_scores=criteria_scores,
                    justification=f"Score calculated based on {len(criteria_scores)} criteria"
                )
                quality_scores[dimension] = quality_score
                numerical_scores[dimension] = score
            
            # Apply multi-criteria scoring methods
            multi_criteria_results = self.scorer.apply_multi_criteria_scoring(numerical_scores)
            
            # Calculate overall weighted score
            overall_score = sum(
                score * self.dimension_weights[dimension] 
                for dimension, score in numerical_scores.items()
            )
            
            # Check if meets quality threshold
            meets_threshold = overall_score >= self.quality_threshold
            
            # Generate recommendations
            recommendations = self._generate_recommendations(quality_scores)
            
            # Create evaluation result
            result = EvaluationResult(
                response_id=response_id,
                overall_score=overall_score,
                quality_scores=quality_scores,
                meets_threshold=meets_threshold,
                recommendations=recommendations,
                processing_metadata={
                    "evaluation_timestamp": datetime.now().isoformat(),
                    "evaluator_version": "1.0.0",
                    "multi_criteria_scores": multi_criteria_results,
                    "dimension_weights": {dim.value: weight for dim, weight in self.dimension_weights.items()},
                    "quality_threshold": self.quality_threshold
                }
            )
            
            logger.info(f"Evaluation completed for response {response_id}. Score: {overall_score:.2f}, Meets threshold: {meets_threshold}")
            return result
            
        except Exception as e:
            logger.error(f"Error evaluating response {response_id}: {str(e)}")
            raise
    
    def batch_evaluate(self, responses: List[ResponseObject]) -> List[EvaluationResult]:
        """
        Evaluate multiple responses in batch
        
        Args:
            responses: List of ResponseObjects to evaluate
            
        Returns:
            List of EvaluationResults
        """
        results = []
        
        logger.info(f"Starting batch evaluation of {len(responses)} responses")
        
        for i, response in enumerate(responses):
            try:
                result = self.evaluate_response(response, response_id=f"batch_{i}")
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to evaluate response {i}: {str(e)}")
                # Continue with other responses
                continue
        
        logger.info(f"Batch evaluation completed. {len(results)}/{len(responses)} responses evaluated successfully")
        return results
    
    def get_dimension_statistics(self, evaluation_results: List[EvaluationResult]) -> Dict[str, Dict[str, float]]:
        """
        Calculate statistics across evaluation results for each dimension
        
        Args:
            evaluation_results: List of evaluation results
            
        Returns:
            Dictionary with statistics for each dimension
        """
        try:
            import numpy as np
        except ImportError:
            # Fallback implementation
            def mean(data):
                return sum(data) / len(data)
            def std(data):
                m = mean(data)
                return (sum((x - m) ** 2 for x in data) / len(data)) ** 0.5
            def median(data):
                sorted_data = sorted(data)
                n = len(sorted_data)
                if n % 2 == 0:
                    return (sorted_data[n//2-1] + sorted_data[n//2]) / 2
                return sorted_data[n//2]
                
            np = type('numpy', (), {
                'mean': mean,
                'std': std,
                'min': min,
                'max': max,
                'median': median
            })()
        
        stats = {}
        
        for dimension in QualityDimension:
            scores = [
                result.quality_scores[dimension].numerical_score 
                for result in evaluation_results 
                if dimension in result.quality_scores
            ]
            
            if scores:
                stats[dimension.value] = {
                    "mean": np.mean(scores),
                    "std": np.std(scores),
                    "min": np.min(scores),
                    "max": np.max(scores),
                    "median": np.median(scores),
                    "count": len(scores)
                }
        
        return stats