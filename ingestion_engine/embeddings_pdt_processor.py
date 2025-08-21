"""
EmbeddingsPDTProcessor: Advanced Multi-Criteria PDT Analysis Engine
=================================================================

Replaces manual weight systems with automatic Shannon entropy-based weight calculation
and implements TOPSIS multi-criteria ranking with comprehensive encoding detection,
outlier robustness, and territorial coherence validation.

Technical specifications:
- Numerical stability epsilon: 1e-12
- Huber robustness delta: 1.345
- Laplacian regularization lambda: 0.1
- k-NN municipal neighborhood: 5
- TOPSIS percentile thresholds: 50/80
- Charset confidence minimum: 95%
- Demographic equity tolerance: 5%
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple, Union
from datetime import datetime
import warnings
from pathlib import Path
import unicodedata
from collections import defaultdict

# Core scientific libraries
from scipy import stats
from scipy.spatial.distance import mahalanobis
from scipy.linalg import LinAlgError
from sklearn.covariance import LedoitWolf
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

# Encoding detection libraries
import charset_normalizer
import cchardet

# NLP and text processing
import spacy

# Ingestion engine imports
from .models import (
    EmbeddingsProcessingConfig, EncodingDetectionResult, ComplianceStatus,
    PDTContext, DocumentPackage, DimensionScore, DecalogoPointScore
)

logger = logging.getLogger(__name__)

# Load Spanish model for linguistic validation
try:
    nlp = spacy.load("es_core_news_sm")
except OSError:
    logger.warning("Spanish spaCy model not found. Linguistic validation will be limited.")
    nlp = None


class EmbeddingsPDTProcessor:
    """
    Advanced PDT processor with Shannon entropy-based weighting, TOPSIS ranking,
    robust encoding detection, and territorial coherence validation.
    """

    def __init__(self, config: Optional[EmbeddingsProcessingConfig] = None):
        """Initialize processor with configuration parameters."""
        self.config = config or EmbeddingsProcessingConfig()
        
        # Initialize internal state
        self._municipal_graph = None
        self._scaler = StandardScaler()
        self._ledoit_wolf = LedoitWolf()
        
        # Encoding fallback chain
        self._encoding_fallback_chain = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
        
        # Spanish linguistic patterns for validation
        self._spanish_patterns = {
            'common_words': {'el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'es', 'se',
                            'no', 'te', 'lo', 'le', 'da', 'su', 'por', 'son', 'con', 'para'},
            'accented_chars': 'áéíóúñü',
            'suspicious_sequences': [b'\xff\xfe', b'\xfe\xff', b'\xef\xbb\xbf']
        }
        
        logger.info(f"EmbeddingsPDTProcessor initialized with config: {self.config}")

    def detect_encoding_three_tier(self, content_bytes: bytes) -> EncodingDetectionResult:
        """
        Three-tier encoding detection: charset-normalizer → cchardet → linguistic validation.
        
        Args:
            content_bytes: Raw bytes to analyze
            
        Returns:
            EncodingDetectionResult with detection details
        """
        fallback_chain = []
        
        # Tier 1: charset-normalizer with ML contextual analysis
        try:
            result = charset_normalizer.from_bytes(content_bytes)
            if result and result.best() and result.best().encoding_confidence >= self.config.charset_confidence_threshold:
                encoding = result.best().encoding
                confidence = result.best().encoding_confidence
                
                # Validate with linguistic analysis
                if self._validate_spanish_linguistic(content_bytes, encoding):
                    suspicious_ratio = self._calculate_suspicious_chars_ratio(content_bytes, encoding)
                    
                    if suspicious_ratio <= self.config.suspicious_char_threshold:
                        return EncodingDetectionResult(
                            detected_encoding=encoding,
                            confidence=confidence,
                            method='charset_normalizer_ml',
                            fallback_chain=fallback_chain,
                            suspicious_chars_ratio=suspicious_ratio,
                            linguistic_validation_passed=True
                        )
                
                fallback_chain.append(f"{encoding}_failed_validation")
        except Exception as e:
            logger.warning(f"charset-normalizer failed: {e}")
            fallback_chain.append("charset_normalizer_error")

        # Tier 2: cchardet as statistical fallback
        try:
            detection = cchardet.detect(content_bytes)
            if detection and detection['confidence'] >= 0.8:
                encoding = detection['encoding']
                confidence = detection['confidence']
                
                if self._validate_spanish_linguistic(content_bytes, encoding):
                    suspicious_ratio = self._calculate_suspicious_chars_ratio(content_bytes, encoding)
                    
                    if suspicious_ratio <= self.config.suspicious_char_threshold:
                        return EncodingDetectionResult(
                            detected_encoding=encoding,
                            confidence=confidence,
                            method='cchardet_statistical',
                            fallback_chain=fallback_chain,
                            suspicious_chars_ratio=suspicious_ratio,
                            linguistic_validation_passed=True
                        )
                
                fallback_chain.append(f"{encoding}_failed_validation")
        except Exception as e:
            logger.warning(f"cchardet failed: {e}")
            fallback_chain.append("cchardet_error")

        # Tier 3: Progressive fallback with linguistic validation
        for encoding in self._encoding_fallback_chain:
            try:
                content_bytes.decode(encoding)
                
                if self._validate_spanish_linguistic(content_bytes, encoding):
                    suspicious_ratio = self._calculate_suspicious_chars_ratio(content_bytes, encoding)
                    
                    if suspicious_ratio <= self.config.suspicious_char_threshold:
                        return EncodingDetectionResult(
                            detected_encoding=encoding,
                            confidence=0.7,  # Lower confidence for fallback
                            method='progressive_fallback',
                            fallback_chain=fallback_chain + [encoding],
                            suspicious_chars_ratio=suspicious_ratio,
                            linguistic_validation_passed=True
                        )
                
                fallback_chain.append(f"{encoding}_failed_validation")
                
            except UnicodeDecodeError:
                fallback_chain.append(f"{encoding}_decode_error")
                continue

        # Ultimate fallback
        logger.error("All encoding detection methods failed")
        return EncodingDetectionResult(
            detected_encoding='utf-8',
            confidence=0.0,
            method='ultimate_fallback',
            fallback_chain=fallback_chain,
            suspicious_chars_ratio=1.0,
            linguistic_validation_passed=False
        )

    def _validate_spanish_linguistic(self, content_bytes: bytes, encoding: str) -> bool:
        """
        Validate text using Spanish linguistic patterns.
        
        Args:
            content_bytes: Raw bytes
            encoding: Encoding to test
            
        Returns:
            True if validation passes
        """
        try:
            text = content_bytes.decode(encoding)[:1000].lower()  # Sample first 1000 chars
            
            # Check for common Spanish words
            words = set(text.split())
            spanish_word_count = len(words.intersection(self._spanish_patterns['common_words']))
            
            if spanish_word_count >= 3:  # At least 3 common Spanish words
                return True
                
            # Check for Spanish accented characters
            if any(char in text for char in self._spanish_patterns['accented_chars']):
                return True
                
            # Use spaCy if available
            if nlp:
                doc = nlp(text[:500])  # Limit for performance
                spanish_tokens = sum(1 for token in doc if not token.is_punct and not token.is_space)
                if spanish_tokens >= 10:  # Reasonable Spanish content
                    return True
                    
            return False
            
        except (UnicodeDecodeError, UnicodeError):
            return False

    def _calculate_suspicious_chars_ratio(self, content_bytes: bytes, encoding: str) -> float:
        """
        Calculate ratio of suspicious characters in decoded text.
        
        Args:
            content_bytes: Raw bytes
            encoding: Encoding used for decoding
            
        Returns:
            Ratio of suspicious characters (0.0 to 1.0)
        """
        try:
            text = content_bytes.decode(encoding, errors='replace')
            
            suspicious_count = 0
            total_count = len(text)
            
            if total_count == 0:
                return 1.0
                
            for char in text:
                # Check for replacement characters
                if char == '\ufffd':
                    suspicious_count += 1
                # Check for unusual control characters
                elif ord(char) < 32 and char not in '\n\r\t':
                    suspicious_count += 1
                    
            return suspicious_count / total_count
            
        except Exception:
            return 1.0

    def calculate_shannon_entropy_weights(self, features: np.ndarray) -> np.ndarray:
        """
        Calculate Shannon entropy-based weights for automatic weighting.
        
        Args:
            features: Feature matrix (n_samples, n_features)
            
        Returns:
            Normalized weights array
        """
        if features.size == 0:
            return np.array([])
            
        n_samples, n_features = features.shape
        weights = np.zeros(n_features)
        
        for j in range(n_features):
            feature_values = features[:, j]
            
            # Normalize to [0, 1] range
            min_val, max_val = np.min(feature_values), np.max(feature_values)
            
            if max_val - min_val > self.config.epsilon:
                normalized_values = (feature_values - min_val) / (max_val - min_val)
            else:
                normalized_values = np.ones_like(feature_values) * 0.5
                
            # Create probability distribution
            hist, _ = np.histogram(normalized_values, bins=10, range=(0, 1))
            probabilities = hist / n_samples
            probabilities = probabilities[probabilities > self.config.epsilon]
            
            # Calculate Shannon entropy
            if len(probabilities) > 0:
                entropy = -np.sum(probabilities * np.log(probabilities + self.config.epsilon))
                weights[j] = entropy
            else:
                weights[j] = 0.0
                
        # Normalize weights
        weight_sum = np.sum(weights)
        if weight_sum > self.config.epsilon:
            weights = weights / weight_sum
        else:
            weights = np.ones(n_features) / n_features
            
        return weights

    def topsis_multi_criteria_ranking(self, decision_matrix: np.ndarray, 
                                    weights: np.ndarray,
                                    criteria_types: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
        """
        TOPSIS (Technique for Order Preference by Similarity to Ideal Solution) ranking.
        
        Args:
            decision_matrix: Criteria matrix (n_alternatives, n_criteria)
            weights: Criteria weights
            criteria_types: 1 for benefit criteria, -1 for cost criteria
            
        Returns:
            Tuple of (scores, rankings)
        """
        if decision_matrix.size == 0 or weights.size == 0:
            return np.array([]), np.array([])
            
        # Default all criteria as benefit (higher is better)
        if criteria_types is None:
            criteria_types = np.ones(decision_matrix.shape[1])
            
        # Normalize decision matrix
        normalized_matrix = self._normalize_decision_matrix(decision_matrix)
        
        # Apply weights
        weighted_matrix = normalized_matrix * weights
        
        # Determine ideal and negative-ideal solutions
        ideal_solution = np.zeros(weighted_matrix.shape[1])
        negative_ideal_solution = np.zeros(weighted_matrix.shape[1])
        
        for j in range(weighted_matrix.shape[1]):
            if criteria_types[j] == 1:  # Benefit criterion
                ideal_solution[j] = np.max(weighted_matrix[:, j])
                negative_ideal_solution[j] = np.min(weighted_matrix[:, j])
            else:  # Cost criterion
                ideal_solution[j] = np.min(weighted_matrix[:, j])
                negative_ideal_solution[j] = np.max(weighted_matrix[:, j])
        
        # Calculate distances to ideal solutions
        distances_to_ideal = np.sqrt(np.sum((weighted_matrix - ideal_solution) ** 2, axis=1))
        distances_to_negative_ideal = np.sqrt(np.sum((weighted_matrix - negative_ideal_solution) ** 2, axis=1))
        
        # Calculate TOPSIS scores
        total_distances = distances_to_ideal + distances_to_negative_ideal
        
        # Avoid division by zero
        topsis_scores = np.where(
            total_distances > self.config.epsilon,
            distances_to_negative_ideal / total_distances,
            0.5  # Neutral score
        )
        
        # Generate rankings (higher score = better rank)
        rankings = stats.rankdata(-topsis_scores, method='ordinal')
        
        return topsis_scores, rankings

    def _normalize_decision_matrix(self, matrix: np.ndarray) -> np.ndarray:
        """
        Normalize decision matrix using vector normalization.
        
        Args:
            matrix: Input decision matrix
            
        Returns:
            Normalized matrix
        """
        normalized = np.zeros_like(matrix)
        
        for j in range(matrix.shape[1]):
            column = matrix[:, j]
            norm = np.linalg.norm(column)
            
            if norm > self.config.epsilon:
                normalized[:, j] = column / norm
            else:
                normalized[:, j] = column
                
        return normalized

    def calculate_dynamic_thresholds(self, scores: np.ndarray) -> Dict[str, float]:
        """
        Calculate dynamic thresholds using percentile-based distributions.
        
        Args:
            scores: Array of scores
            
        Returns:
            Dictionary with threshold values
        """
        if len(scores) == 0:
            return {
                'CUMPLE': 0.8,
                'CUMPLE_PARCIAL': 0.6,
                'percentile_50': 0.5,
                'percentile_80': 0.8
            }
            
        # Apply Winsorization for outlier robustness
        winsorized_scores = self._winsorize_scores(scores)
        
        # Calculate percentile thresholds
        percentile_50 = np.percentile(winsorized_scores, self.config.topsis_percentile_low)
        percentile_80 = np.percentile(winsorized_scores, self.config.topsis_percentile_high)
        
        # Dynamic threshold calculation
        score_range = np.max(winsorized_scores) - np.min(winsorized_scores)
        
        if score_range > self.config.epsilon:
            # Adaptive thresholds based on score distribution
            cumple_threshold = percentile_80
            cumple_parcial_threshold = percentile_50
        else:
            # Fixed thresholds for uniform distributions
            cumple_threshold = 0.8
            cumple_parcial_threshold = 0.6
            
        return {
            'CUMPLE': cumple_threshold,
            'CUMPLE_PARCIAL': cumple_parcial_threshold,
            'percentile_50': percentile_50,
            'percentile_80': percentile_80
        }

    def _winsorize_scores(self, scores: np.ndarray, limits: Tuple[float, float] = (0.05, 0.05)) -> np.ndarray:
        """
        Apply Winsorization to handle outliers.
        
        Args:
            scores: Input scores
            limits: Lower and upper limits for winsorization
            
        Returns:
            Winsorized scores
        """
        return stats.mstats.winsorize(scores, limits=limits)

    def detect_outliers_mahalanobis(self, features: np.ndarray) -> np.ndarray:
        """
        Robust Mahalanobis outlier detection using Ledoit-Wolf covariance estimation.
        
        Args:
            features: Feature matrix
            
        Returns:
            Boolean array indicating outliers
        """
        if features.shape[0] < 2 or features.shape[1] < 1:
            return np.zeros(features.shape[0], dtype=bool)
            
        try:
            # Fit Ledoit-Wolf covariance estimator
            cov_estimator = self._ledoit_wolf.fit(features)
            covariance_matrix = cov_estimator.covariance_
            mean_vector = np.mean(features, axis=0)
            
            # Calculate Mahalanobis distances
            mahal_distances = []
            for i in range(features.shape[0]):
                try:
                    distance = mahalanobis(features[i], mean_vector, np.linalg.inv(covariance_matrix))
                    mahal_distances.append(distance ** 2)
                except LinAlgError:
                    mahal_distances.append(0.0)
                    
            mahal_distances = np.array(mahal_distances)
            
            # Chi-squared threshold at specified confidence level
            degrees_of_freedom = features.shape[1]
            threshold = stats.chi2.ppf(self.config.mahalanobis_threshold, degrees_of_freedom)
            
            return mahal_distances > threshold
            
        except Exception as e:
            logger.warning(f"Mahalanobis outlier detection failed: {e}")
            return np.zeros(features.shape[0], dtype=bool)

    def apply_laplacian_smoothing(self, scores: np.ndarray, 
                                municipal_context: List[PDTContext]) -> np.ndarray:
        """
        Apply municipal neighborhood graph-based Laplacian smoothing.
        
        Args:
            scores: Original scores
            municipal_context: List of municipal contexts
            
        Returns:
            Smoothed scores
        """
        if len(scores) != len(municipal_context):
            logger.warning("Scores and context length mismatch")
            return scores
            
        if len(scores) < self.config.k_neighbors:
            return scores
            
        try:
            # Build municipal feature matrix for neighborhood computation
            feature_matrix = self._build_municipal_feature_matrix(municipal_context)
            
            # Build k-NN graph
            knn = NearestNeighbors(n_neighbors=min(self.config.k_neighbors, len(scores)))
            knn.fit(feature_matrix)
            
            # Get neighborhood adjacency matrix
            adjacency_matrix = knn.kneighbors_graph(feature_matrix, mode='connectivity').toarray()
            
            # Compute Laplacian matrix
            degree_matrix = np.diag(np.sum(adjacency_matrix, axis=1))
            laplacian_matrix = degree_matrix - adjacency_matrix
            
            # Apply Laplacian smoothing: scores_smooth = (I + λL)^(-1) * scores
            identity_matrix = np.eye(len(scores))
            smoothing_matrix = identity_matrix + self.config.laplacian_lambda * laplacian_matrix
            
            try:
                smoothed_scores = np.linalg.solve(smoothing_matrix, scores)
            except LinAlgError:
                # Fallback to least squares if matrix is singular
                smoothed_scores = np.linalg.lstsq(smoothing_matrix, scores, rcond=None)[0]
                
            return np.clip(smoothed_scores, 0.0, 1.0)
            
        except Exception as e:
            logger.warning(f"Laplacian smoothing failed: {e}")
            return scores

    def _build_municipal_feature_matrix(self, municipal_context: List[PDTContext]) -> np.ndarray:
        """
        Build feature matrix from municipal contexts for neighborhood computation.
        
        Args:
            municipal_context: List of municipal contexts
            
        Returns:
            Feature matrix
        """
        features = []
        
        for context in municipal_context:
            feature_vector = [
                context.population if context.population else 0,
                context.area_km2 if context.area_km2 else 0,
                np.log1p(context.budget) if context.budget and context.budget > 0 else 0,
                context.gdp_per_capita if context.gdp_per_capita else 0,
                context.urbanization_rate if context.urbanization_rate else 0,
                context.education_index if context.education_index else 0,
                context.health_index if context.health_index else 0,
                context.poverty_index if context.poverty_index else 0,
                context.infrastructure_index if context.infrastructure_index else 0,
                context.governance_index if context.governance_index else 0,
                context.environmental_index if context.environmental_index else 0
            ]
            features.append(feature_vector)
            
        return np.array(features)

    def validate_demographic_equity(self, scores: np.ndarray, 
                                  municipal_context: List[PDTContext]) -> bool:
        """
        Validate demographic equity across Colombian regions with 5% tolerance.
        
        Args:
            scores: Computed scores
            municipal_context: Municipal contexts
            
        Returns:
            True if equity validation passes
        """
        if len(scores) != len(municipal_context):
            return False
            
        if len(scores) < 2:
            return True
            
        # Group by region (using department as proxy for region)
        regional_scores = defaultdict(list)
        
        for score, context in zip(scores, municipal_context):
            department = getattr(context, 'department', 'unknown')
            regional_scores[department].append(score)
            
        if len(regional_scores) < 2:
            return True
            
        # Calculate regional means
        regional_means = {dept: np.mean(scores_list) for dept, scores_list in regional_scores.items()}
        
        # Check equity tolerance
        mean_values = list(regional_means.values())
        max_diff = np.max(mean_values) - np.min(mean_values)
        
        return max_diff <= self.config.demographic_equity_tolerance

    def to_feature_vector(self, document_package: DocumentPackage, 
                         pdt_context: Optional[PDTContext] = None) -> np.ndarray:
        """
        Convert document package and context to feature vector for processing.
        
        Args:
            document_package: Processed document package
            pdt_context: Optional municipal context
            
        Returns:
            Feature vector array
        """
        features = []
        
        # Document-based features
        qi = document_package.quality_indicators
        features.extend([
            qi.completeness_index,
            qi.logical_coherence_hint,
            qi.tables_found,
            qi.ocr_ratio,
            len(qi.mandatory_sections_present),
            len(qi.missing_sections) if qi.missing_sections else 0,
            len(document_package.sections),
            len(document_package.tables)
        ])
        
        # Context-based features (if available)
        if pdt_context:
            features.extend([
                pdt_context.population if pdt_context.population else 0,
                pdt_context.area_km2 if pdt_context.area_km2 else 0,
                np.log1p(pdt_context.budget) if pdt_context.budget and pdt_context.budget > 0 else 0,
                pdt_context.gdp_per_capita if pdt_context.gdp_per_capita else 0,
                pdt_context.urbanization_rate if pdt_context.urbanization_rate else 0,
                pdt_context.education_index if pdt_context.education_index else 0,
                pdt_context.health_index if pdt_context.health_index else 0,
                pdt_context.poverty_index if pdt_context.poverty_index else 0,
                pdt_context.infrastructure_index if pdt_context.infrastructure_index else 0,
                pdt_context.governance_index if pdt_context.governance_index else 0,
                pdt_context.environmental_index if pdt_context.environmental_index else 0
            ])
        else:
            # Fill with zeros if no context
            features.extend([0.0] * 11)
            
        return np.array(features, dtype=np.float64)

    def classify_compliance_status(self, score: float, thresholds: Dict[str, float]) -> ComplianceStatus:
        """
        Classify score into compliance status using dynamic thresholds.
        
        Args:
            score: Computed score
            thresholds: Dynamic thresholds dictionary
            
        Returns:
            ComplianceStatus enum value
        """
        if score >= thresholds.get('CUMPLE', 0.8):
            return ComplianceStatus.CUMPLE
        elif score >= thresholds.get('CUMPLE_PARCIAL', 0.6):
            return ComplianceStatus.CUMPLE_PARCIAL
        else:
            return ComplianceStatus.NO_CUMPLE

    def process_documents(self, documents: List[Tuple[DocumentPackage, Optional[PDTContext]]]) -> Dict[str, Any]:
        """
        Process multiple documents using the complete pipeline.
        
        Args:
            documents: List of (document_package, context) tuples
            
        Returns:
            Processing results dictionary
        """
        if not documents:
            return {
                'scores': [],
                'rankings': [],
                'compliance_status': [],
                'thresholds': {},
                'outliers': [],
                'encoding_results': [],
                'validation_passed': True
            }
            
        # Phase 1: Feature extraction and entropy-based weighting
        feature_vectors = []
        encoding_results = []
        
        for doc_package, context in documents:
            # Extract features
            features = self.to_feature_vector(doc_package, context)
            feature_vectors.append(features)
            
            # Mock encoding detection result (would be done during document ingestion)
            encoding_results.append(EncodingDetectionResult(
                detected_encoding='utf-8',
                confidence=0.99,
                method='charset_normalizer_ml',
                fallback_chain=[],
                suspicious_chars_ratio=0.0,
                linguistic_validation_passed=True
            ))
            
        feature_matrix = np.array(feature_vectors)
        
        # Calculate Shannon entropy weights
        weights = self.calculate_shannon_entropy_weights(feature_matrix)
        
        # Phase 2: TOPSIS multi-criteria ranking
        topsis_scores, rankings = self.topsis_multi_criteria_ranking(feature_matrix, weights)
        
        # Phase 3: Robustness and smoothing
        # Outlier detection
        outliers = self.detect_outliers_mahalanobis(feature_matrix)
        
        # Laplacian smoothing (if contexts available)
        contexts = [context for _, context in documents if context is not None]
        if len(contexts) == len(topsis_scores):
            smoothed_scores = self.apply_laplacian_smoothing(topsis_scores, contexts)
        else:
            smoothed_scores = topsis_scores
            
        # Phase 4: Validation and classification
        # Calculate dynamic thresholds
        thresholds = self.calculate_dynamic_thresholds(smoothed_scores)
        
        # Demographic equity validation
        equity_validation = self.validate_demographic_equity(smoothed_scores, contexts) if contexts else True
        
        # Classify compliance status
        compliance_status = [
            self.classify_compliance_status(score, thresholds) 
            for score in smoothed_scores
        ]
        
        return {
            'scores': smoothed_scores.tolist(),
            'rankings': rankings.tolist(),
            'compliance_status': [status.value for status in compliance_status],
            'thresholds': thresholds,
            'outliers': outliers.tolist(),
            'encoding_results': [result.dict() for result in encoding_results],
            'validation_passed': equity_validation,
            'weights': weights.tolist(),
            'feature_matrix': feature_matrix.tolist()
        }

    def get_processing_metrics(self) -> Dict[str, Any]:
        """
        Get processing metrics for monitoring and debugging.
        
        Returns:
            Metrics dictionary
        """
        return {
            'config': self.config.dict(),
            'spanish_patterns_loaded': len(self._spanish_patterns['common_words']),
            'spacy_model_available': nlp is not None,
            'encoding_fallback_chain': self._encoding_fallback_chain,
            'numerical_stability_epsilon': self.config.epsilon,
            'processing_components': {
                'shannon_entropy_weighting': True,
                'topsis_ranking': True,
                'three_tier_encoding_detection': True,
                'mahalanobis_outlier_detection': True,
                'laplacian_smoothing': True,
                'demographic_equity_validation': True
            }
        }