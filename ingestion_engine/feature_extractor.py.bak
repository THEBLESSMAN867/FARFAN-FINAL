from typing import Dict, List, Optional, Any, Tuple
import re
import logging
from collections import Counter
from datetime import datetime
import numpy as np
import spacy
from textstat import flesch_reading_ease, dale_chall_readability_score

from models.predictive_features import DocumentFeatures, MunicipalContext
from nlp_engine.text_analyzer import TextAnalyzer


logger = logging.getLogger(__name__)


class DocumentFeatureExtractor:
    """
    Advanced document feature extraction for predictive modeling.
    Extracts comprehensive characteristics from PDT documents.
    """
    
    def __init__(self):
        """Initialize the feature extractor."""
        try:
            self.nlp = spacy.load("es_core_news_sm")
        except OSError:
            logger.warning("Spanish model not found, using basic features only")
            self.nlp = None
        
        self.text_analyzer = TextAnalyzer()
        self.technical_terms = self._load_technical_terms()
        self.required_sections = self._get_required_sections()
        
    def _load_technical_terms(self) -> set:
        """Load technical terms for density calculation."""
        return {
            'desarrollo', 'territorial', 'indicador', 'meta', 'objetivo', 'estrategia',
            'programa', 'proyecto', 'presupuesto', 'financiación', 'cobertura',
            'acceso', 'calidad', 'equidad', 'sostenibilidad', 'participación',
            'transparencia', 'accountability', 'gobernanza', 'institucional',
            'competitividad', 'productividad', 'innovación', 'tecnología',
            'medio ambiente', 'biodiversidad', 'cambio climático', 'riesgo',
            'vulnerabilidad', 'resiliencia', 'adaptación', 'mitigación'
        }
    
    def _get_required_sections(self) -> List[str]:
        """Get list of required PDT sections."""
        return [
            'diagnostico', 'vision', 'objetivos', 'estrategias', 'programas',
            'proyectos', 'presupuesto', 'seguimiento', 'evaluacion',
            'participacion', 'dimensiones'
        ]
    
    def extract_features(self, document_text: str, 
                        document_structure: Dict[str, Any],
                        metadata: Dict[str, Any]) -> DocumentFeatures:
        """
        Extract comprehensive document features.
        
        Args:
            document_text: Full text of the document
            document_structure: Parsed document structure
            metadata: Document metadata
            
        Returns:
            DocumentFeatures: Comprehensive feature set
        """
        logger.info("Starting comprehensive feature extraction")
        
        # Basic textual characteristics
        textual_features = self._extract_textual_features(document_text)
        
        # Complexity metrics
        complexity_features = self._extract_complexity_features(document_text)
        
        # Structural completeness
        structural_features = self._extract_structural_features(document_structure)
        
        # Evidence density
        evidence_features = self._extract_evidence_features(document_text, document_structure)
        
        # Indicator richness
        indicator_features = self._extract_indicator_features(document_text, document_structure)
        
        # Budget detail level
        budget_features = self._extract_budget_features(document_structure)
        
        # Content distribution
        distribution_features = self._extract_distribution_features(document_text, document_structure)
        
        # Temporal characteristics
        temporal_features = self._extract_temporal_features(document_text, metadata)
        
        # Combine all features
        features = DocumentFeatures(
            **textual_features,
            **complexity_features,
            **structural_features,
            **evidence_features,
            **indicator_features,
            **budget_features,
            **distribution_features,
            **temporal_features
        )
        
        logger.info(f"Feature extraction completed. Document score: {features.structural_score:.3f}")
        return features
    
    def _extract_textual_features(self, text: str) -> Dict[str, Any]:
        """Extract basic textual characteristics."""
        sentences = text.split('.')
        words = text.split()
        paragraphs = text.split('\n\n')
        
        return {
            'total_length': len(text),
            'word_count': len(words),
            'paragraph_count': len([p for p in paragraphs if p.strip()]),
            'section_count': len(re.findall(r'\n#+\s+', text))  # Markdown headers
        }
    
    def _extract_complexity_features(self, text: str) -> Dict[str, Any]:
        """Extract text complexity metrics."""
        sentences = [s.strip() for s in text.split('.') if s.strip()]
        words = text.split()
        
        # Average sentence length
        avg_sentence_length = np.mean([len(s.split()) for s in sentences]) if sentences else 0
        
        # Lexical diversity (unique words / total words)
        word_counter = Counter(words)
        lexical_diversity = len(word_counter) / len(words) if words else 0
        
        # Readability scores
        try:
            readability_score = flesch_reading_ease(text)
            # Normalize to 0-100 scale
            readability_score = max(0, min(100, readability_score))
        except Exception as e:
            from .exception_telemetry import log_structured_exception
            log_structured_exception(
                type(e), e, e.__traceback__,
                context={
                    "text_length": len(text),
                    "words_count": len(words),
                    "has_sentences": bool(sentences)
                },
                component="feature_extractor",
                operation="calculate_readability_score"
            )
            readability_score = 50.0  # Default middle value
        
        # Technical term density
        technical_count = sum(1 for word in words 
                            if word.lower() in self.technical_terms)
        technical_density = technical_count / len(words) if words else 0
        
        return {
            'avg_sentence_length': avg_sentence_length,
            'lexical_diversity': min(1.0, lexical_diversity),
            'readability_score': readability_score,
            'technical_term_density': min(1.0, technical_density)
        }
    
    def _extract_structural_features(self, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Extract structural completeness features."""
        sections = structure.get('sections', {})
        
        # Calculate completeness for each required section
        section_completeness = {}
        missing_sections = []
        
        for required_section in self.required_sections:
            if required_section in sections:
                content = sections[required_section]
                # Score based on content length and quality
                if isinstance(content, str):
                    completeness = min(1.0, len(content.strip()) / 500)  # 500 chars for full score
                elif isinstance(content, dict):
                    completeness = min(1.0, len(str(content)) / 500)
                else:
                    completeness = 0.5  # Default for present but unclear content
            else:
                completeness = 0.0
                missing_sections.append(required_section)
            
            section_completeness[required_section] = completeness
        
        # Overall structural score
        structural_score = np.mean(list(section_completeness.values()))
        
        return {
            'section_completeness': section_completeness,
            'missing_sections': missing_sections,
            'structural_score': structural_score
        }
    
    def _extract_evidence_features(self, text: str, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Extract evidence density features."""
        sections = structure.get('sections', {})
        
        # Count evidence per section
        evidence_per_section = {}
        total_citations = 0
        total_references = 0
        
        citation_patterns = [
            r'\([^)]*\d{4}[^)]*\)',  # (Author, 2020)
            r'\[[^\]]*\d+[^\]]*\]',  # [1], [Author, 2020]
            r'según\s+[A-Z][a-z]+',   # según Ministerio
            r'de\s+acuerdo\s+con',    # de acuerdo con
        ]
        
        reference_patterns = [
            r'tabla\s+\d+',
            r'gráfico\s+\d+',
            r'figura\s+\d+',
            r'anexo\s+\d+',
            r'ver\s+tabla',
            r'como\s+se\s+observa'
        ]
        
        for section_name, content in sections.items():
            if isinstance(content, str):
                # Count citations in this section
                section_citations = sum(len(re.findall(pattern, content, re.IGNORECASE)) 
                                      for pattern in citation_patterns)
                section_references = sum(len(re.findall(pattern, content, re.IGNORECASE))
                                       for pattern in reference_patterns)
                
                evidence_per_section[section_name] = section_citations + section_references
                total_citations += section_citations
                total_references += section_references
        
        # Calculate evidence density per 1000 words
        word_count = len(text.split())
        evidence_density = ((total_citations + total_references) / word_count * 1000) if word_count > 0 else 0
        
        return {
            'evidence_per_section': evidence_per_section,
            'citation_count': total_citations,
            'reference_count': total_references,
            'evidence_density': evidence_density
        }
    
    def _extract_indicator_features(self, text: str, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Extract indicator richness features."""
        # Patterns for different types of indicators
        quantitative_patterns = [
            r'\d+%',  # Percentages
            r'\d+\s*personas',  # Number of people
            r'\$\s*\d+',  # Money amounts
            r'\d+\s*(?:casos|eventos|proyectos)',  # Counts
            r'aumentar\s+en\s+\d+',  # Increase by X
            r'reducir\s+en\s+\d+',   # Reduce by X
        ]
        
        qualitative_patterns = [
            r'mejorar\s+(?:la|el)\s+\w+',
            r'fortalecer\s+(?:la|el)\s+\w+',
            r'implementar\s+\w+',
            r'desarrollar\s+\w+',
            r'garantizar\s+\w+',
        ]
        
        baseline_patterns = [
            r'línea\s+base',
            r'situación\s+actual',
            r'estado\s+inicial',
            r'punto\s+de\s+partida',
        ]
        
        target_patterns = [
            r'meta\s+\d+',
            r'objetivo\s+\d+',
            r'lograr\s+\d+',
            r'alcanzar\s+\d+',
            r'para\s+el\s+año\s+\d{4}',
        ]
        
        # Count indicators
        quantitative_count = sum(len(re.findall(pattern, text, re.IGNORECASE)) 
                               for pattern in quantitative_patterns)
        qualitative_count = sum(len(re.findall(pattern, text, re.IGNORECASE))
                              for pattern in qualitative_patterns)
        baseline_count = sum(len(re.findall(pattern, text, re.IGNORECASE))
                           for pattern in baseline_patterns)
        target_count = sum(len(re.findall(pattern, text, re.IGNORECASE))
                         for pattern in target_patterns)
        
        # Calculate richness score
        total_indicators = quantitative_count + qualitative_count
        indicator_richness = min(1.0, total_indicators / 50) if total_indicators > 0 else 0  # 50 indicators for full score
        
        return {
            'quantitative_indicators': quantitative_count,
            'qualitative_indicators': qualitative_count,
            'baseline_indicators': baseline_count,
            'target_indicators': target_count,
            'indicator_richness': indicator_richness
        }
    
    def _extract_budget_features(self, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Extract budget detail level features."""
        budget_section = structure.get('sections', {}).get('presupuesto', '')
        
        # Count budget line items
        budget_patterns = [
            r'\$\s*[\d,]+',  # Dollar amounts
            r'COP\s*[\d,]+',  # Peso amounts
            r'presupuesto\s+de\s+\$',
            r'costo\s+de\s+\$',
            r'inversión\s+de\s+\$',
        ]
        
        budget_items = sum(len(re.findall(pattern, str(budget_section), re.IGNORECASE))
                          for pattern in budget_patterns)
        
        # Assess detail level based on budget breakdown
        financing_sources_patterns = [
            r'recursos\s+propios',
            r'transferencias',
            r'regalías',
            r'cofinanciación',
            r'crédito',
            r'cooperación',
        ]
        
        financing_sources = sum(len(re.findall(pattern, str(budget_section), re.IGNORECASE))
                              for pattern in financing_sources_patterns)
        
        # Calculate detail level (0-1 scale)
        budget_detail_level = min(1.0, budget_items / 20) if budget_items > 0 else 0  # 20 items for full score
        
        # Extract cost per objective (simplified)
        cost_per_objective = {}  # Would need more sophisticated parsing
        
        return {
            'budget_items_count': budget_items,
            'budget_detail_level': budget_detail_level,
            'cost_per_objective': cost_per_objective,
            'financing_sources_count': financing_sources
        }
    
    def _extract_distribution_features(self, text: str, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Extract content distribution features."""
        sections = structure.get('sections', {})
        
        # Calculate dimension balance
        dimensions = ['social', 'económica', 'ambiental', 'institucional']
        dimension_keywords = {
            'social': ['educación', 'salud', 'vivienda', 'seguridad', 'cultura', 'deporte'],
            'económica': ['empleo', 'productividad', 'competitividad', 'turismo', 'comercio'],
            'ambiental': ['ambiente', 'biodiversidad', 'recursos', 'sostenible', 'clima'],
            'institucional': ['gobernanza', 'participación', 'transparencia', 'gestión']
        }
        
        dimension_balance = {}
        total_mentions = 0
        
        for dimension, keywords in dimension_keywords.items():
            mentions = sum(text.lower().count(keyword) for keyword in keywords)
            dimension_balance[dimension] = mentions
            total_mentions += mentions
        
        # Normalize to proportions
        if total_mentions > 0:
            dimension_balance = {dim: count / total_mentions 
                               for dim, count in dimension_balance.items()}
        
        # Calculate thematic coverage (simplified)
        thematic_clusters = {
            'governance': 0.1,
            'infrastructure': 0.1,
            'social_development': 0.1,
            'economic_development': 0.1,
            'environment': 0.1
        }
        
        # Calculate content entropy
        if dimension_balance:
            proportions = list(dimension_balance.values())
            proportions = [p for p in proportions if p > 0]
            content_entropy = -sum(p * np.log(p) for p in proportions) if proportions else 0
        else:
            content_entropy = 0
        
        return {
            'dimension_balance': dimension_balance,
            'thematic_coverage': thematic_clusters,
            'content_entropy': content_entropy
        }
    
    def _extract_temporal_features(self, text: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Extract temporal characteristics."""
        # Extract planning horizon
        year_matches = re.findall(r'20\d{2}', text)
        if year_matches:
            years = [int(year) for year in year_matches]
            planning_horizon = max(years) - min(years) + 1
        else:
            planning_horizon = 4  # Default PDT horizon
        
        # Count milestones and temporal references
        milestone_patterns = [
            r'año\s+\d+',
            r'trimestre\s+\d+',
            r'semestre\s+\d+',
            r'fase\s+\d+',
            r'etapa\s+\d+',
        ]
        
        milestone_count = sum(len(re.findall(pattern, text, re.IGNORECASE))
                            for pattern in milestone_patterns)
        
        # Assess temporal specificity
        specific_temporal_patterns = [
            r'enero\s+de\s+\d{4}',
            r'diciembre\s+de\s+\d{4}',
            r'primer\s+trimestre',
            r'segundo\s+semestre',
            r'al\s+final\s+del\s+año',
        ]
        
        specific_mentions = sum(len(re.findall(pattern, text, re.IGNORECASE))
                              for pattern in specific_temporal_patterns)
        
        # Calculate temporal specificity
        temporal_specificity = min(1.0, specific_mentions / 10) if specific_mentions > 0 else 0
        
        return {
            'planning_horizon_years': max(1, min(20, planning_horizon)),
            'milestone_count': milestone_count,
            'temporal_specificity': temporal_specificity
        }


class MunicipalContextExtractor:
    """
    Extract municipal context characteristics for predictive modeling.
    """
    
    def __init__(self):
        """Initialize the municipal context extractor."""
        self.department_regions = self._load_department_regions()
        
    def _load_department_regions(self) -> Dict[str, str]:
        """Load department to region mapping."""
        return {
            'Antioquia': 'Andina',
            'Bogotá': 'Andina',
            'Valle del Cauca': 'Pacífica',
            'Atlántico': 'Caribe',
            'Santander': 'Andina',
            # Add more mappings as needed
        }
    
    def extract_context(self, municipality_data: Dict[str, Any]) -> MunicipalContext:
        """
        Extract municipal context from available data.
        
        Args:
            municipality_data: Dictionary with municipal information
            
        Returns:
            MunicipalContext: Extracted context features
        """
        logger.info(f"Extracting context for municipality: {municipality_data.get('name', 'Unknown')}")
        
        # Extract all context features
        context = MunicipalContext(
            total_population=municipality_data.get('total_population', 0),
            urban_population=municipality_data.get('urban_population', 0),
            rural_population=municipality_data.get('rural_population', 0),
            population_density=municipality_data.get('population_density', 0.0),
            municipal_category=municipality_data.get('category', 'sexta'),
            department=municipality_data.get('department', 'Unknown'),
            region=self.department_regions.get(
                municipality_data.get('department', ''), 'Unknown'
            ),
            total_area_km2=municipality_data.get('area_km2', 0.0),
            altitude_masl=municipality_data.get('altitude', None),
            border_type=municipality_data.get('border_type', 'ninguno'),
            conflict_status=municipality_data.get('conflict_status', 'ninguno'),
            security_index=municipality_data.get('security_index', None),
            poverty_index=municipality_data.get('poverty_index', None),
            unsatisfied_basic_needs=municipality_data.get('nbi', None),
            development_index=municipality_data.get('development_index', None),
            mayor_education_level=municipality_data.get('mayor_education', None),
            planning_office_exists=municipality_data.get('has_planning_office', False),
            previous_plan_experience=municipality_data.get('previous_experience', False),
            technical_staff_count=municipality_data.get('technical_staff', None),
            main_economic_activities=municipality_data.get('economic_activities', []),
            budget_per_capita=municipality_data.get('budget_per_capita', None),
            fiscal_performance=municipality_data.get('fiscal_performance', None)
        )
        
        logger.info("Municipal context extraction completed")
        return context