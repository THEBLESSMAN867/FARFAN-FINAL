"""
Utility functions for the NLP engine
"""
import json
import logging
from typing import Dict, Any, List
from datetime import datetime
import hashlib

from .models import EvaluationResult, QualityDimension


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Setup logging configuration for the NLP engine"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    return logging.getLogger("nlp_engine")


def serialize_evaluation_result(result: EvaluationResult) -> Dict[str, Any]:
    """Serialize EvaluationResult to dictionary for storage"""
    return {
        "response_id": result.response_id,
        "overall_score": result.overall_score,
        "meets_threshold": result.meets_threshold,
        "quality_scores": {
            dim.value: {
                "dimension": score.dimension.value,
                "numerical_score": score.numerical_score,
                "qualitative_assessment": score.qualitative_assessment,
                "criteria_scores": score.criteria_scores,
                "justification": score.justification
            }
            for dim, score in result.quality_scores.items()
        },
        "recommendations": result.recommendations,
        "processing_metadata": result.processing_metadata
    }


def deserialize_evaluation_result(data: Dict[str, Any]) -> EvaluationResult:
    """Deserialize dictionary to EvaluationResult"""
    from .models import QualityScore
    
    quality_scores = {}
    for dim_str, score_data in data["quality_scores"].items():
        dimension = QualityDimension(dim_str)
        quality_score = QualityScore(
            dimension=dimension,
            numerical_score=score_data["numerical_score"],
            qualitative_assessment=score_data["qualitative_assessment"],
            criteria_scores=score_data.get("criteria_scores", {}),
            justification=score_data.get("justification", "")
        )
        quality_scores[dimension] = quality_score
    
    return EvaluationResult(
        response_id=data["response_id"],
        overall_score=data["overall_score"],
        quality_scores=quality_scores,
        meets_threshold=data["meets_threshold"],
        recommendations=data.get("recommendations", []),
        processing_metadata=data.get("processing_metadata", {})
    )


def calculate_content_hash(content: str) -> str:
    """Calculate SHA-256 hash of content for deduplication"""
    return hashlib.sha256(content.encode('utf-8')).hexdigest()


def export_evaluation_results(results: List[EvaluationResult], 
                            output_file: str, 
                            format: str = "json") -> None:
    """Export evaluation results to file"""
    serialized_results = [serialize_evaluation_result(result) for result in results]
    
    if format.lower() == "json":
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(serialized_results, f, indent=2, ensure_ascii=False)
    else:
        raise ValueError(f"Unsupported export format: {format}")


def import_evaluation_results(input_file: str, 
                            format: str = "json") -> List[EvaluationResult]:
    """Import evaluation results from file"""
    if format.lower() == "json":
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return [deserialize_evaluation_result(item) for item in data]
    else:
        raise ValueError(f"Unsupported import format: {format}")


def generate_evaluation_report(results: List[EvaluationResult]) -> Dict[str, Any]:
    """Generate comprehensive evaluation report"""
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
    
    if not results:
        return {"error": "No evaluation results provided"}
    
    # Overall statistics
    overall_scores = [result.overall_score for result in results]
    passed_threshold = [result.meets_threshold for result in results]
    
    # Dimension-wise statistics
    dimension_stats = {}
    for dimension in QualityDimension:
        scores = [
            result.quality_scores[dimension].numerical_score
            for result in results
            if dimension in result.quality_scores
        ]
        
        if scores:
            dimension_stats[dimension.value] = {
                "mean": np.mean(scores),
                "std": np.std(scores),
                "min": np.min(scores),
                "max": np.max(scores),
                "median": np.median(scores)
            }
    
    # Common recommendations
    all_recommendations = []
    for result in results:
        all_recommendations.extend(result.recommendations)
    
    recommendation_counts = {}
    for rec in all_recommendations:
        recommendation_counts[rec] = recommendation_counts.get(rec, 0) + 1
    
    common_recommendations = sorted(
        recommendation_counts.items(), 
        key=lambda x: x[1], 
        reverse=True
    )[:5]
    
    return {
        "summary": {
            "total_responses": len(results),
            "passed_threshold": sum(passed_threshold),
            "pass_rate": sum(passed_threshold) / len(results),
            "average_score": np.mean(overall_scores),
            "score_std": np.std(overall_scores)
        },
        "dimension_statistics": dimension_stats,
        "common_recommendations": common_recommendations,
        "generated_at": datetime.now().isoformat()
    }