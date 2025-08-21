"""
Multi-criteria scoring engine implementation using AHP, TOPSIS, and fuzzy logic
"""
try:
    import numpy as np
except ImportError:
    # Fallback implementation without numpy
    import math
    
    class NumpyFallback:
        @staticmethod
        def array(data):
            return data
        
        @staticmethod
        def dot(a, b):
            return sum(x * y for x, y in zip(a, b))
        
        @staticmethod
        def mean(data):
            return sum(data) / len(data)
        
        @staticmethod
        def sum(data):
            return sum(data)
        
        @staticmethod
        def sqrt(data):
            if isinstance(data, (int, float)):
                return math.sqrt(data)
            return [math.sqrt(x) for x in data]
        
        @staticmethod
        def max(data, axis=None):
            if axis is None:
                return max(data)
            return [max(row) for row in data]
        
        @staticmethod
        def min(data, axis=None):
            if axis is None:
                return min(data)
            return [min(row) for row in data]
        
        class linalg:
            @staticmethod
            def eig(matrix):
                # Simplified eigenvalue calculation for demo
                # In production, would need proper implementation
                n = len(matrix)
                eigenvalue = sum(sum(row) for row in matrix) / n
                eigenvector = [1.0/n] * n
                return ([eigenvalue] * n, [eigenvector] * n)
    
    np = NumpyFallback()

from typing import Dict, List, Tuple, Any
from abc import ABC, abstractmethod
import logging

from .models import QualityDimension, ResponseObject, EvidenceType


logger = logging.getLogger(__name__)


class ScoringMethod(ABC):
    """Abstract base class for scoring methods"""
    
    @abstractmethod
    def calculate_score(self, criteria_scores: Dict[str, float]) -> float:
        """Calculate overall score from criteria scores"""
        pass


class AHPScorer(ScoringMethod):
    """Analytic Hierarchy Process scorer"""
    
    def __init__(self, pairwise_matrix: list):
        self.pairwise_matrix = pairwise_matrix
        self.weights = self._calculate_weights()
    
    def _calculate_weights(self) -> list:
        """Calculate criteria weights using eigenvalue method"""
        try:
            eigenvalues, eigenvectors = np.linalg.eig(self.pairwise_matrix)
            if hasattr(eigenvalues, 'real'):
                max_eigenvalue_idx = eigenvalues.real.index(max(eigenvalues.real))
                principal_eigenvector = eigenvectors[max_eigenvalue_idx]
                if hasattr(principal_eigenvector, 'real'):
                    principal_eigenvector = principal_eigenvector.real
            else:
                # Fallback for simplified implementation
                principal_eigenvector = eigenvectors[0]
            
            total = sum(abs(x) for x in principal_eigenvector)
            weights = [abs(x) / total for x in principal_eigenvector]
            return weights
        except Exception as e:
            from ingestion_engine.exception_telemetry import log_structured_exception
            log_structured_exception(
                type(e), e, e.__traceback__,
                context={
                    "pairwise_matrix_shape": (len(self.pairwise_matrix), 
                                            len(self.pairwise_matrix[0]) if self.pairwise_matrix else 0),
                    "matrix_valid": all(len(row) == len(self.pairwise_matrix) for row in self.pairwise_matrix) if self.pairwise_matrix else False
                },
                component="ahp_scorer",
                operation="calculate_weights"
            )
            # Fallback to equal weights
            n = len(self.pairwise_matrix)
            return [1.0/n] * n
    
    def calculate_score(self, criteria_scores: Dict[str, float]) -> float:
        """Calculate weighted score using AHP weights"""
        scores_array = list(criteria_scores.values())
        return np.dot(self.weights, scores_array)


class TOPSISScorer(ScoringMethod):
    """TOPSIS (Technique for Order Preference by Similarity to Ideal Solution) scorer"""
    
    def __init__(self, weights: list, benefit_criteria: List[bool]):
        self.weights = weights
        self.benefit_criteria = benefit_criteria
    
    def calculate_score(self, criteria_scores: Dict[str, float]) -> float:
        """Calculate TOPSIS score"""
        scores_list = list(criteria_scores.values())
        
        # Normalize the scores
        sum_of_squares = sum(x**2 for x in scores_list)
        if sum_of_squares == 0:
            return 0.5
        
        normalized_scores = [x / (sum_of_squares**0.5) for x in scores_list]
        
        # Calculate weighted normalized scores
        weighted_scores = [n * w for n, w in zip(normalized_scores, self.weights)]
        
        # Determine ideal and negative-ideal solutions
        ideal_solution = max(weighted_scores) if self.benefit_criteria[0] else min(weighted_scores)
        negative_ideal = min(weighted_scores) if self.benefit_criteria[0] else max(weighted_scores)
        
        # Calculate distances (simplified for single alternative)
        distance_to_ideal = sum((ws - ideal_solution)**2 for ws in weighted_scores)**0.5
        distance_to_negative_ideal = sum((ws - negative_ideal)**2 for ws in weighted_scores)**0.5
        
        # Calculate TOPSIS score
        if distance_to_ideal + distance_to_negative_ideal == 0:
            return 1.0
        return distance_to_negative_ideal / (distance_to_ideal + distance_to_negative_ideal)


class FuzzyLogicScorer(ScoringMethod):
    """Fuzzy logic based scorer"""
    
    def __init__(self, membership_functions: Dict[str, Any]):
        self.membership_functions = membership_functions
    
    def _triangular_membership(self, x: float, a: float, b: float, c: float) -> float:
        """Calculate triangular membership function value"""
        if x <= a or x >= c:
            return 0.0
        elif a < x <= b:
            return (x - a) / (b - a)
        else:
            return (c - x) / (c - b)
    
    def calculate_score(self, criteria_scores: Dict[str, float]) -> float:
        """Calculate fuzzy logic score"""
        fuzzy_scores = []
        
        for criterion, score in criteria_scores.items():
            # Apply fuzzy membership functions
            low = self._triangular_membership(score, 0, 0, 40)
            medium = self._triangular_membership(score, 20, 50, 80)
            high = self._triangular_membership(score, 60, 100, 100)
            
            # Defuzzification using centroid method
            defuzzified = (low * 20 + medium * 50 + high * 80) / (low + medium + high + 1e-8)
            fuzzy_scores.append(defuzzified)
        
        return np.mean(fuzzy_scores)


class MultiCriteriaScorer:
    """Multi-criteria scoring engine that combines different scoring methods"""
    
    def __init__(self):
        self.quality_thresholds = {
            QualityDimension.COMPLETITUD: 70.0,
            QualityDimension.COHERENCIA: 75.0,
            QualityDimension.ROBUSTEZ: 65.0,
            QualityDimension.ALINEACION_NORMATIVA: 80.0
        }
        
        # Default AHP pairwise comparison matrix (4x4 for 4 criteria)
        self.default_ahp_matrix = [
            [1.0, 0.5, 2.0, 0.33],  # Completitud
            [2.0, 1.0, 3.0, 0.5],   # Coherencia  
            [0.5, 0.33, 1.0, 0.25], # Robustez
            [3.0, 2.0, 4.0, 1.0]    # Alineacion normativa
        ]
        
        self.ahp_scorer = AHPScorer(self.default_ahp_matrix)
        self.topsis_scorer = TOPSISScorer(
            weights=[0.25, 0.30, 0.20, 0.25],
            benefit_criteria=[True, True, True, True]
        )
        self.fuzzy_scorer = FuzzyLogicScorer({})
    
    def calculate_completitud_score(self, response: ResponseObject) -> Tuple[float, Dict[str, float]]:
        """Calculate completeness score"""
        evidence_types = set(evidence.evidence_type for evidence in response.evidence)
        required_types = {EvidenceType.REGULATORY, EvidenceType.STATISTICAL, 
                         EvidenceType.PROCEDURAL, EvidenceType.CONTEXTUAL}
        
        # Evidence type coverage
        type_coverage = len(evidence_types.intersection(required_types)) / len(required_types)
        
        # Response length adequacy (basic heuristic)
        length_score = min(len(response.text) / 500.0, 1.0)  # Normalize to 500 chars
        
        # Evidence count adequacy
        evidence_count_score = min(len(response.evidence) / 5.0, 1.0)  # Normalize to 5 pieces
        
        criteria_scores = {
            "evidence_coverage": type_coverage * 100,
            "response_length": length_score * 100,
            "evidence_count": evidence_count_score * 100
        }
        
        overall_score = np.mean(list(criteria_scores.values()))
        return overall_score, criteria_scores
    
    def calculate_coherencia_score(self, response: ResponseObject) -> Tuple[float, Dict[str, float]]:
        """Calculate coherence score"""
        # Simplified coherence metrics
        sentences = response.text.split('.')
        
        # Sentence transition quality (basic heuristic)
        transition_score = 75.0  # Placeholder - would need NLP analysis
        
        # Evidence integration quality
        evidence_integration = min(len(response.evidence) / max(len(sentences), 1), 1.0) * 100
        
        # Logical flow consistency
        logical_flow = 80.0  # Placeholder - would need semantic analysis
        
        criteria_scores = {
            "transition_quality": transition_score,
            "evidence_integration": evidence_integration,
            "logical_flow": logical_flow
        }
        
        overall_score = np.mean(list(criteria_scores.values()))
        return overall_score, criteria_scores
    
    def calculate_robustez_score(self, response: ResponseObject) -> Tuple[float, Dict[str, float]]:
        """Calculate robustness score"""
        if not response.evidence:
            return 0.0, {"confidence": 0.0, "source_reliability": 0.0, "evidence_strength": 0.0}
        
        # Average evidence confidence
        avg_confidence = np.mean([evidence.confidence for evidence in response.evidence]) * 100
        
        # Source reliability (based on source metadata)
        reliable_sources = sum(1 for evidence in response.evidence 
                             if evidence.source.startswith(('official', 'regulation', 'law')))
        source_reliability = (reliable_sources / len(response.evidence)) * 100
        
        # Evidence strength based on type diversity
        unique_types = len(set(evidence.evidence_type for evidence in response.evidence))
        evidence_strength = (unique_types / len(EvidenceType)) * 100
        
        criteria_scores = {
            "confidence": avg_confidence,
            "source_reliability": source_reliability,
            "evidence_strength": evidence_strength
        }
        
        overall_score = np.mean(list(criteria_scores.values()))
        return overall_score, criteria_scores
    
    def calculate_alineacion_normativa_score(self, response: ResponseObject) -> Tuple[float, Dict[str, float]]:
        """Calculate normative alignment score"""
        # DNP standards compliance
        dnp_keywords = ['decreto', 'resolución', 'circular', 'concepto', 'normativa']
        dnp_compliance = sum(1 for keyword in dnp_keywords 
                           if keyword.lower() in response.text.lower()) / len(dnp_keywords) * 100
        
        # Decálogo requirements compliance (placeholder)
        decalogo_compliance = 85.0  # Would need specific rule checking
        
        # Regulatory evidence presence
        regulatory_evidence = sum(1 for evidence in response.evidence 
                                if evidence.evidence_type == EvidenceType.REGULATORY)
        regulatory_score = min(regulatory_evidence / max(len(response.evidence), 1), 1.0) * 100
        
        criteria_scores = {
            "dnp_compliance": dnp_compliance,
            "decalogo_compliance": decalogo_compliance,
            "regulatory_evidence": regulatory_score
        }
        
        overall_score = np.mean(list(criteria_scores.values()))
        return overall_score, criteria_scores
    
    def calculate_quality_scores(self, response: ResponseObject) -> Dict[QualityDimension, Tuple[float, Dict[str, float]]]:
        """Calculate all quality dimension scores"""
        return {
            QualityDimension.COMPLETITUD: self.calculate_completitud_score(response),
            QualityDimension.COHERENCIA: self.calculate_coherencia_score(response),
            QualityDimension.ROBUSTEZ: self.calculate_robustez_score(response),
            QualityDimension.ALINEACION_NORMATIVA: self.calculate_alineacion_normativa_score(response)
        }
    
    def apply_multi_criteria_scoring(self, quality_scores: Dict[QualityDimension, float]) -> Dict[str, float]:
        """Apply different multi-criteria scoring methods"""
        criteria_dict = {dim.value: score for dim, score in quality_scores.items()}
        
        ahp_score = self.ahp_scorer.calculate_score(criteria_dict)
        topsis_score = self.topsis_scorer.calculate_score(criteria_dict) * 100
        fuzzy_score = self.fuzzy_scorer.calculate_score(criteria_dict)
        
        return {
            "ahp": ahp_score,
            "topsis": topsis_score,
            "fuzzy": fuzzy_score,
            "average": (ahp_score + topsis_score + fuzzy_score) / 3
        }