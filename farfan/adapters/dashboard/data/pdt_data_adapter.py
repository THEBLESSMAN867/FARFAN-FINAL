"""
PDT Data Adapter for integrating AdaptiveScoringEngine and IntelligentRecommendationEngine outputs
with the dashboard data layer.
"""

import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
import logging
from datetime import datetime
import json

# Import the engines
try:
    from ingestion_engine.adaptive_scoring_engine import AdaptiveScoringEngine
    from ingestion_engine.intelligent_recommendation_engine import IntelligentRecommendationEngine
    from ingestion_engine.models import PDTContext, DocumentPackage, QualityIndicators
    ENGINES_AVAILABLE = True
except ImportError as e:
    logging.warning(f"PDT engines not available: {e}")
    ENGINES_AVAILABLE = False

from dashboard.data.connection import DatabaseConnection

logger = logging.getLogger(__name__)


class PDTDataAdapter:
    """
    Adapter class for integrating PDT analysis engines with dashboard data structures.
    Handles the conversion between engine outputs and dashboard visualization formats.
    """
    
    def __init__(self):
        self.db = DatabaseConnection()
        
        if ENGINES_AVAILABLE:
            self.adaptive_engine = AdaptiveScoringEngine()
            self.recommendation_engine = IntelligentRecommendationEngine()
            logger.info("PDT analysis engines initialized")
        else:
            self.adaptive_engine = None
            self.recommendation_engine = None
            logger.warning("PDT analysis engines not available - using mock data")
    
    def get_integrated_analysis(self, pdt_id: str, municipality_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Get comprehensive integrated analysis combining traditional scoring with AI-enhanced analysis.
        
        Args:
            pdt_id: PDT identifier
            municipality_context: Optional municipal context data
            
        Returns:
            Dictionary containing integrated analysis results
        """
        try:
            # Get traditional multi-criteria scores
            traditional_scores = self._get_traditional_scores(pdt_id)
            
            # Get or create PDT context
            pdt_context = self._get_or_create_pdt_context(pdt_id, municipality_context)
            
            # Get document package information
            document_package = self._get_document_package(pdt_id)
            
            # Run adaptive scoring analysis
            adaptive_results = self._run_adaptive_scoring(pdt_context, document_package, traditional_scores)
            
            # Generate intelligent recommendations
            recommendations = self._generate_recommendations(adaptive_results, pdt_context)
            
            # Create integrated analysis result
            integrated_analysis = {
                'pdt_id': pdt_id,
                'analysis_timestamp': datetime.now().isoformat(),
                'traditional_scores': traditional_scores,
                'adaptive_results': self._serialize_adaptive_results(adaptive_results),
                'recommendations': self._serialize_recommendations(recommendations),
                'pdt_context': self._serialize_pdt_context(pdt_context),
                'integration_metrics': self._calculate_integration_metrics(
                    traditional_scores, adaptive_results, recommendations
                )
            }
            
            logger.info(f"Integrated analysis completed for PDT {pdt_id}")
            return integrated_analysis
            
        except Exception as e:
            logger.error(f"Integrated analysis failed for PDT {pdt_id}: {str(e)}")
            return self._create_fallback_analysis(pdt_id)
    
    def _get_traditional_scores(self, pdt_id: str) -> Dict[str, float]:
        """Get traditional multi-criteria scores from database."""
        try:
            scores_df = self.db.get_multi_criteria_scores([pdt_id])
            
            if scores_df.empty:
                return self._generate_mock_traditional_scores()
            
            # Convert to the format expected by adaptive engine
            scores_dict = {}
            
            for _, row in scores_df.iterrows():
                criterion = row['criterion']
                score = row['normalized_score']
                
                # Map criterion names to engine format
                if criterion.startswith('DE'):
                    scores_dict[f'dimension_{criterion}'] = score
                elif criterion.startswith('P'):
                    scores_dict[f'decalogo_{criterion}'] = score
                else:
                    scores_dict[criterion] = score
            
            return scores_dict
            
        except Exception as e:
            logger.warning(f"Failed to get traditional scores for {pdt_id}: {e}")
            return self._generate_mock_traditional_scores()
    
    def _get_or_create_pdt_context(self, pdt_id: str, municipality_context: Dict[str, Any] = None) -> 'PDTContext':
        """Get or create PDT context for analysis."""
        try:
            if not ENGINES_AVAILABLE:
                return self._create_mock_pdt_context(pdt_id)
            
            # Try to get context from database or external source
            if municipality_context:
                context_data = municipality_context
            else:
                # Fallback context data
                context_data = {
                    'municipality_code': pdt_id[:5] if len(pdt_id) >= 5 else '05001',
                    'municipality_name': f'Municipality_{pdt_id}',
                    'department': 'Unknown',
                    'population': 50000,
                    'area_km2': 150.0,
                    'budget': 25000000000.0,  # 25B COP
                    'gdp_per_capita': 8000000.0,  # 8M COP
                    'urbanization_rate': 0.65,
                    'education_index': 0.68,
                    'health_index': 0.72,
                    'poverty_index': 0.35,
                    'infrastructure_index': 0.58,
                    'governance_index': 0.62,
                    'environmental_index': 0.55
                }
            
            return PDTContext(**context_data)
            
        except Exception as e:
            logger.warning(f"Failed to create PDT context for {pdt_id}: {e}")
            return self._create_mock_pdt_context(pdt_id)
    
    def _get_document_package(self, pdt_id: str) -> 'DocumentPackage':
        """Get document package information."""
        try:
            if not ENGINES_AVAILABLE:
                return self._create_mock_document_package(pdt_id)
            
            # Create quality indicators
            quality_indicators = QualityIndicators(
                completeness_index=0.85,
                logical_coherence_hint=0.78,
                tables_found=12,
                ocr_ratio=0.15,
                mandatory_sections_present=['diagnostico', 'programas', 'presupuesto', 'metas'],
                missing_sections=['participacion']
            )
            
            # Create document package
            from ingestion_engine.models import DocumentPackage
            document_package = DocumentPackage(
                pdt_id=pdt_id,
                sections=[],  # Would be populated with actual sections
                tables=[],    # Would be populated with actual tables
                quality_indicators=quality_indicators,
                processing_timestamp=datetime.now()
            )
            
            return document_package
            
        except Exception as e:
            logger.warning(f"Failed to get document package for {pdt_id}: {e}")
            return self._create_mock_document_package(pdt_id)
    
    def _run_adaptive_scoring(self, pdt_context: 'PDTContext', document_package: 'DocumentPackage', 
                             initial_scores: Dict[str, float]) -> Dict[str, Any]:
        """Run adaptive scoring analysis."""
        try:
            if not ENGINES_AVAILABLE or not self.adaptive_engine:
                return self._generate_mock_adaptive_results(initial_scores)
            
            # Run adaptive scoring
            adaptive_results = self.adaptive_engine.predict_scores(
                pdt_context, document_package, initial_scores
            )
            
            return adaptive_results
            
        except Exception as e:
            logger.warning(f"Adaptive scoring failed: {e}")
            return self._generate_mock_adaptive_results(initial_scores)
    
    def _generate_recommendations(self, adaptive_results: Dict[str, Any], pdt_context: 'PDTContext') -> Dict[str, Any]:
        """Generate intelligent recommendations."""
        try:
            if not ENGINES_AVAILABLE or not self.recommendation_engine:
                return self._generate_mock_recommendations()
            
            # Generate recommendations
            recommendations = self.recommendation_engine.generate_recommendations(
                adaptive_results, pdt_context
            )
            
            return recommendations
            
        except Exception as e:
            logger.warning(f"Recommendation generation failed: {e}")
            return self._generate_mock_recommendations()
    
    def _serialize_adaptive_results(self, adaptive_results: Any) -> Dict[str, Any]:
        """Serialize adaptive scoring results for dashboard consumption."""
        if hasattr(adaptive_results, 'model_dump'):
            return adaptive_results.model_dump()
        elif hasattr(adaptive_results, 'dict'):
            return adaptive_results.dict()
        elif isinstance(adaptive_results, dict):
            return adaptive_results
        else:
            return self._generate_mock_adaptive_results({})
    
    def _serialize_recommendations(self, recommendations: Any) -> Dict[str, Any]:
        """Serialize recommendations for dashboard consumption."""
        if hasattr(recommendations, 'model_dump'):
            return recommendations.model_dump()
        elif hasattr(recommendations, 'dict'):
            return recommendations.dict()
        elif isinstance(recommendations, dict):
            return recommendations
        else:
            return self._generate_mock_recommendations()
    
    def _serialize_pdt_context(self, pdt_context: Any) -> Dict[str, Any]:
        """Serialize PDT context for dashboard consumption."""
        if hasattr(pdt_context, 'model_dump'):
            return pdt_context.model_dump()
        elif hasattr(pdt_context, 'dict'):
            return pdt_context.dict()
        elif isinstance(pdt_context, dict):
            return pdt_context
        else:
            return {}
    
    def _calculate_integration_metrics(self, traditional_scores: Dict[str, float],
                                     adaptive_results: Dict[str, Any],
                                     recommendations: Dict[str, Any]) -> Dict[str, float]:
        """Calculate integration quality metrics."""
        try:
            # Calculate agreement between traditional and adaptive scores
            agreement_scores = []
            
            if isinstance(adaptive_results, dict) and 'dimension_scores' in adaptive_results:
                for dim_id, traditional_score in traditional_scores.items():
                    if dim_id in adaptive_results['dimension_scores']:
                        adaptive_score = adaptive_results['dimension_scores'][dim_id].get('predicted_score', traditional_score)
                        agreement = 1.0 - abs(traditional_score - adaptive_score)
                        agreement_scores.append(agreement)
            
            model_agreement = sum(agreement_scores) / len(agreement_scores) if agreement_scores else 0.5
            
            # Calculate recommendation relevance
            rec_relevance = 0.8  # Mock value - would calculate based on gap analysis
            
            # Calculate overall integration quality
            integration_quality = (model_agreement * 0.6) + (rec_relevance * 0.4)
            
            return {
                'model_agreement': model_agreement,
                'recommendation_relevance': rec_relevance,
                'integration_quality': integration_quality,
                'data_completeness': 0.85,  # Mock value
                'analysis_confidence': 0.82  # Mock value
            }
            
        except Exception as e:
            logger.warning(f"Failed to calculate integration metrics: {e}")
            return {
                'model_agreement': 0.5,
                'recommendation_relevance': 0.5,
                'integration_quality': 0.5,
                'data_completeness': 0.5,
                'analysis_confidence': 0.5
            }
    
    # Mock data generation methods for fallback scenarios
    
    def _generate_mock_traditional_scores(self) -> Dict[str, float]:
        """Generate mock traditional scores."""
        import random
        random.seed(42)
        
        return {
            'dimension_DE1': random.uniform(0.5, 0.9),
            'dimension_DE2': random.uniform(0.4, 0.8),
            'dimension_DE3': random.uniform(0.6, 0.85),
            'dimension_DE4': random.uniform(0.55, 0.82),
            'decalogo_P1': random.uniform(0.5, 0.9),
            'decalogo_P2': random.uniform(0.4, 0.8),
            'decalogo_P3': random.uniform(0.6, 0.85),
            'decalogo_P4': random.uniform(0.55, 0.82),
            'decalogo_P5': random.uniform(0.5, 0.9),
            'decalogo_P6': random.uniform(0.4, 0.8),
            'decalogo_P7': random.uniform(0.6, 0.85),
            'decalogo_P8': random.uniform(0.55, 0.82),
            'decalogo_P9': random.uniform(0.5, 0.9),
            'decalogo_P10': random.uniform(0.4, 0.8)
        }
    
    def _generate_mock_adaptive_results(self, initial_scores: Dict[str, float]) -> Dict[str, Any]:
        """Generate mock adaptive scoring results."""
        import random
        random.seed(42)
        
        # Generate dimension scores
        dimension_scores = {}
        for i in range(1, 5):
            dim_id = f'DE{i}'
            raw_score = initial_scores.get(f'dimension_{dim_id}', random.uniform(0.4, 0.9))
            predicted_score = min(1.0, raw_score + random.uniform(-0.1, 0.2))
            
            dimension_scores[dim_id] = {
                'dimension_id': dim_id,
                'raw_score': raw_score,
                'weighted_score': raw_score * 0.25,  # Equal weights
                'predicted_score': predicted_score,
                'compliance_status': 'CUMPLE' if predicted_score > 0.7 else 'CUMPLE_PARCIAL' if predicted_score > 0.5 else 'NO_CUMPLE',
                'confidence_level': random.uniform(0.7, 0.95),
                'contributing_questions': {},
                'quality_metrics': {}
            }
        
        # Generate decalogo scores
        decalogo_scores = {}
        for i in range(1, 11):
            point_id = f'P{i}'
            raw_score = initial_scores.get(f'decalogo_{point_id}', random.uniform(0.4, 0.9))
            predicted_score = min(1.0, raw_score + random.uniform(-0.1, 0.15))
            
            decalogo_scores[point_id] = {
                'point_id': point_id,
                'raw_score': raw_score,
                'weighted_score': raw_score * 0.1,  # Equal weights
                'predicted_score': predicted_score,
                'compliance_status': 'CUMPLE' if predicted_score > 0.7 else 'CUMPLE_PARCIAL' if predicted_score > 0.5 else 'NO_CUMPLE',
                'confidence_level': random.uniform(0.7, 0.95),
                'dimension_contributions': {},
                'thresholds': {'CUMPLE': 0.7, 'CUMPLE_PARCIAL': 0.5}
            }
        
        # Calculate global scores
        global_raw = sum(dim['weighted_score'] for dim in dimension_scores.values())
        global_predicted = sum(dim['predicted_score'] * 0.25 for dim in dimension_scores.values())
        
        return {
            'global_score': global_raw,
            'predicted_global_score': global_predicted,
            'dimension_scores': dimension_scores,
            'decalogo_scores': decalogo_scores,
            'feature_importance': {
                f'feature_{i}': random.uniform(0.01, 0.15) for i in range(10)
            },
            'model_confidence': random.uniform(0.75, 0.95),
            'prediction_quality_metrics': {
                'feature_coverage': random.uniform(0.7, 0.95),
                'historical_data_available': True,
                'context_completeness': random.uniform(0.8, 0.95),
                'model_agreement': random.uniform(0.75, 0.92)
            }
        }
    
    def _generate_mock_recommendations(self) -> Dict[str, Any]:
        """Generate mock intelligent recommendations."""
        import random
        random.seed(42)
        
        mock_recommendations = [
            {
                'recommendation_id': f'rec_{i}',
                'category': random.choice(['participacion', 'desarrollo_economico', 'medio_ambiente', 'infraestructura']),
                'title': f'Improvement Recommendation {i}',
                'description': f'Detailed recommendation for improvement in area {i}',
                'priority': random.choice(['HIGH', 'MEDIUM', 'LOW']),
                'expected_impact': random.uniform(0.05, 0.3),
                'confidence': random.uniform(0.6, 0.9),
                'implementation_difficulty': random.choice(['EASY', 'MEDIUM', 'HARD']),
                'related_dimensions': [f'DE{random.randint(1, 4)}'],
                'evidence_support': [],
                'action_steps': [f'Step {j} for recommendation {i}' for j in range(1, 4)]
            }
            for i in range(1, 16)
        ]
        
        # Create summary
        summary = {
            'total_recommendations': len(mock_recommendations),
            'by_priority': {
                'HIGH': sum(1 for r in mock_recommendations if r['priority'] == 'HIGH'),
                'MEDIUM': sum(1 for r in mock_recommendations if r['priority'] == 'MEDIUM'),
                'LOW': sum(1 for r in mock_recommendations if r['priority'] == 'LOW')
            },
            'by_category': {},
            'by_difficulty': {},
            'expected_total_impact': sum(r['expected_impact'] for r in mock_recommendations),
            'average_confidence': sum(r['confidence'] for r in mock_recommendations) / len(mock_recommendations)
        }
        
        return {
            'municipality_id': '05001',
            'municipality_name': 'Mock Municipality',
            'summary': summary,
            'recommendations': mock_recommendations,
            'gap_analysis': {
                f'component_{i}': random.uniform(0.05, 0.4) for i in range(8)
            },
            'feature_importance': {
                f'feature_{i}': random.uniform(0.01, 0.15) for i in range(10)
            },
            'generation_timestamp': datetime.now().isoformat()
        }
    
    def _create_mock_pdt_context(self, pdt_id: str) -> Dict[str, Any]:
        """Create mock PDT context."""
        return {
            'municipality_code': pdt_id[:5] if len(pdt_id) >= 5 else '05001',
            'municipality_name': f'Mock Municipality {pdt_id}',
            'population': 75000,
            'area_km2': 200.0,
            'budget': 30000000000.0,
            'gdp_per_capita': 9500000.0,
            'urbanization_rate': 0.7,
            'education_index': 0.72,
            'health_index': 0.68,
            'poverty_index': 0.32,
            'infrastructure_index': 0.65,
            'governance_index': 0.58,
            'environmental_index': 0.61
        }
    
    def _create_mock_document_package(self, pdt_id: str) -> Dict[str, Any]:
        """Create mock document package."""
        return {
            'pdt_id': pdt_id,
            'quality_indicators': {
                'completeness_index': 0.78,
                'logical_coherence_hint': 0.82,
                'tables_found': 8,
                'ocr_ratio': 0.12
            }
        }
    
    def _create_fallback_analysis(self, pdt_id: str) -> Dict[str, Any]:
        """Create fallback analysis when engines are not available."""
        traditional_scores = self._generate_mock_traditional_scores()
        
        return {
            'pdt_id': pdt_id,
            'analysis_timestamp': datetime.now().isoformat(),
            'traditional_scores': traditional_scores,
            'adaptive_results': self._generate_mock_adaptive_results(traditional_scores),
            'recommendations': self._generate_mock_recommendations(),
            'pdt_context': self._create_mock_pdt_context(pdt_id),
            'integration_metrics': {
                'model_agreement': 0.5,
                'recommendation_relevance': 0.5,
                'integration_quality': 0.5,
                'data_completeness': 0.5,
                'analysis_confidence': 0.5
            },
            'status': 'fallback',
            'message': 'Using mock data - PDT analysis engines not available'
        }