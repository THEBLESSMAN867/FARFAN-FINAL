"""Query refinement logic for generating multiple query variations."""

from typing import List, Dict, Set, Optional, Tuple
import re
from dataclasses import dataclass
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.tag import pos_tag


@dataclass
class QueryVariation:
    """Represents a refined query variation."""
    query: str
    refinement_type: str
    confidence: float
    description: str
    transformations: List[Dict]


class QueryRefiner:
    """Generates multiple query variations for comprehensive search coverage."""
    
    def __init__(self, domain_vocabulary=None):
        self.domain_vocabulary = domain_vocabulary
        self._stop_words = set(stopwords.words('english'))
        
        # Policy-specific query patterns
        self.policy_patterns = {
            "implementation": ["implement", "deploy", "execute", "apply"],
            "evaluation": ["assess", "evaluate", "measure", "analyze"],
            "effectiveness": ["effective", "impact", "outcome", "result"],
            "framework": ["framework", "model", "approach", "method"]
        }
        
        # DNP-specific enhancement patterns
        self.dnp_enhancements = {
            "practice": ["clinical practice", "nursing practice", "evidence-based practice"],
            "competency": ["core competency", "practice competency", "clinical competency"],
            "leadership": ["nursing leadership", "clinical leadership", "practice leadership"],
            "education": ["doctoral education", "advanced practice education", "DNP education"]
        }
    
    def extract_key_concepts(self, query: str) -> List[Tuple[str, str]]:
        """Extract key concepts and their parts of speech from query."""
        tokens = word_tokenize(query)
        pos_tags = pos_tag(tokens)
        
        key_concepts = []
        for token, pos in pos_tags:
            if (pos.startswith(('NN', 'VB', 'JJ')) and  # Nouns, verbs, adjectives
                token.lower() not in self._stop_words and
                len(token) > 2):
                key_concepts.append((token, pos))
        
        return key_concepts
    
    def generate_broader_conceptual_search(self, query: str) -> QueryVariation:
        """Generate broader conceptual search by adding related concepts."""
        if not self.domain_vocabulary:
            return QueryVariation(
                query=query,
                refinement_type="broader_conceptual",
                confidence=0.5,
                description="Original query (no domain vocabulary available)",
                transformations=[]
            )
        
        key_concepts = self.extract_key_concepts(query)
        added_concepts = []
        broader_terms = []
        
        for concept, _ in key_concepts:
            related = self.domain_vocabulary.get_related_concepts(concept.lower())
            if related:
                broader_terms.extend(related[:2])  # Add top 2 related concepts
                added_concepts.append({
                    "original": concept,
                    "related": related[:2]
                })
        
        if broader_terms:
            broader_query = f"{query} OR {' OR '.join(broader_terms)}"
            transformations = [{
                "type": "conceptual_expansion",
                "added_concepts": added_concepts,
                "expansion_terms": broader_terms
            }]
        else:
            broader_query = query
            transformations = []
        
        return QueryVariation(
            query=broader_query,
            refinement_type="broader_conceptual",
            confidence=0.8 if broader_terms else 0.5,
            description=f"Expanded with {len(broader_terms)} related concepts",
            transformations=transformations
        )
    
    def generate_specific_combinations(self, query: str) -> List[QueryVariation]:
        """Generate specific term combinations and phrases."""
        variations = []
        key_concepts = [concept for concept, _ in self.extract_key_concepts(query)]
        
        if len(key_concepts) < 2:
            return variations
        
        # Generate phrase combinations
        for i, concept1 in enumerate(key_concepts):
            for concept2 in key_concepts[i+1:]:
                phrase_query = f'"{concept1} {concept2}"'
                
                variations.append(QueryVariation(
                    query=phrase_query,
                    refinement_type="specific_phrase",
                    confidence=0.9,
                    description=f"Exact phrase search for '{concept1} {concept2}'",
                    transformations=[{
                        "type": "phrase_combination",
                        "terms": [concept1, concept2],
                        "operator": "exact_phrase"
                    }]
                ))
        
        # Generate AND combinations for required terms
        if len(key_concepts) >= 2:
            and_query = " AND ".join(key_concepts[:3])  # Limit to top 3 concepts
            
            variations.append(QueryVariation(
                query=and_query,
                refinement_type="required_terms",
                confidence=0.85,
                description=f"All terms required: {', '.join(key_concepts[:3])}",
                transformations=[{
                    "type": "boolean_and",
                    "terms": key_concepts[:3],
                    "operator": "AND"
                }]
            ))
        
        return variations[:3]  # Limit to top 3 specific variations
    
    def generate_contextualized_versions(self, query: str) -> List[QueryVariation]:
        """Generate contextualized versions with policy dimensions and evaluation criteria."""
        variations = []
        
        if not self.domain_vocabulary:
            return variations
        
        domain_context = self.domain_vocabulary.get_domain_context(query)
        
        # Add policy dimension contexts
        for policy_dim in domain_context.get("policy_dimensions", []):
            contextualized_query = f"{query} AND {policy_dim}"
            
            variations.append(QueryVariation(
                query=contextualized_query,
                refinement_type="policy_contextualized",
                confidence=0.75,
                description=f"Contextualized with policy dimension: {policy_dim}",
                transformations=[{
                    "type": "policy_context",
                    "context_type": "policy_dimension",
                    "context_term": policy_dim,
                    "operator": "AND"
                }]
            ))
        
        # Add DNP-specific contexts
        for dnp_aspect in domain_context.get("dnp_aspects", []):
            contextualized_query = f"{query} AND \"{dnp_aspect}\""
            
            variations.append(QueryVariation(
                query=contextualized_query,
                refinement_type="dnp_contextualized",
                confidence=0.8,
                description=f"Contextualized with DNP aspect: {dnp_aspect}",
                transformations=[{
                    "type": "dnp_context",
                    "context_type": "dnp_aspect",
                    "context_term": dnp_aspect,
                    "operator": "AND"
                }]
            ))
        
        # Add evaluation criteria contexts
        for eval_criterion in domain_context.get("evaluation_criteria", []):
            contextualized_query = f"{query} AND ({eval_criterion} OR assessment)"
            
            variations.append(QueryVariation(
                query=contextualized_query,
                refinement_type="evaluation_contextualized",
                confidence=0.7,
                description=f"Contextualized with evaluation criterion: {eval_criterion}",
                transformations=[{
                    "type": "evaluation_context",
                    "context_type": "evaluation_criterion",
                    "context_term": eval_criterion,
                    "operator": "AND_OR"
                }]
            ))
        
        return variations[:4]  # Limit to top 4 contextualized variations
    
    def generate_field_specific_queries(self, query: str) -> List[QueryVariation]:
        """Generate field-specific query variations for policy and DNP domains."""
        variations = []
        
        # Policy-focused variations
        policy_terms = ["policy", "governance", "regulation", "standard", "guideline"]
        policy_query = f"({query}) AND ({' OR '.join(policy_terms)})"
        
        variations.append(QueryVariation(
            query=policy_query,
            refinement_type="policy_focused",
            confidence=0.8,
            description="Policy-focused search with governance terms",
            transformations=[{
                "type": "field_focus",
                "field": "policy",
                "added_terms": policy_terms,
                "operator": "AND_OR"
            }]
        ))
        
        # DNP/Nursing-focused variations
        dnp_terms = ["DNP", "doctoral nursing", "advanced practice", "clinical excellence", "nursing leadership"]
        dnp_query = f"({query}) AND ({' OR '.join(dnp_terms)})"
        
        variations.append(QueryVariation(
            query=dnp_query,
            refinement_type="dnp_focused",
            confidence=0.85,
            description="DNP-focused search with doctoral nursing terms",
            transformations=[{
                "type": "field_focus",
                "field": "dnp",
                "added_terms": dnp_terms,
                "operator": "AND_OR"
            }]
        ))
        
        # Evidence-based practice variation
        ebp_terms = ["evidence-based", "research", "empirical", "data-driven", "best practice"]
        ebp_query = f"({query}) AND ({' OR '.join(ebp_terms)})"
        
        variations.append(QueryVariation(
            query=ebp_query,
            refinement_type="evidence_based",
            confidence=0.75,
            description="Evidence-based practice focused search",
            transformations=[{
                "type": "field_focus",
                "field": "evidence_based",
                "added_terms": ebp_terms,
                "operator": "AND_OR"
            }]
        ))
        
        return variations
    
    def refine_query(self, query: str, max_variations: int = 10) -> List[QueryVariation]:
        """Generate all query refinement variations."""
        variations = []
        
        # Add original query
        variations.append(QueryVariation(
            query=query,
            refinement_type="original",
            confidence=1.0,
            description="Original query",
            transformations=[]
        ))
        
        # Generate broader conceptual search
        broader = self.generate_broader_conceptual_search(query)
        if broader.query != query:  # Only add if different from original
            variations.append(broader)
        
        # Generate specific combinations
        variations.extend(self.generate_specific_combinations(query))
        
        # Generate contextualized versions
        variations.extend(self.generate_contextualized_versions(query))
        
        # Generate field-specific queries
        variations.extend(self.generate_field_specific_queries(query))
        
        # Remove duplicates and sort by confidence
        seen_queries = set()
        unique_variations = []
        
        for variation in sorted(variations, key=lambda x: x.confidence, reverse=True):
            if variation.query not in seen_queries:
                seen_queries.add(variation.query)
                unique_variations.append(variation)
        
        return unique_variations[:max_variations]
    
    def analyze_query_structure(self, query: str) -> Dict:
        """Analyze the structure of the original query."""
        key_concepts = self.extract_key_concepts(query)
        
        structure = {
            "total_words": len(word_tokenize(query)),
            "key_concepts": len(key_concepts),
            "concept_types": {},
            "complexity": "simple" if len(key_concepts) <= 2 else "complex",
            "has_boolean": any(op in query.upper() for op in ["AND", "OR", "NOT"]),
            "has_quotes": '"' in query,
            "concepts": [concept for concept, pos in key_concepts]
        }
        
        # Count concept types
        for _, pos in key_concepts:
            pos_category = pos[:2]  # First two characters of POS tag
            structure["concept_types"][pos_category] = structure["concept_types"].get(pos_category, 0) + 1
        
        return structure