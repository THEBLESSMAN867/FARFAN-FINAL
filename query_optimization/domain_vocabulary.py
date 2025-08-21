"""Domain-specific vocabulary for policy analysis and DNP standards."""

from typing import Dict, Set, List, Optional
import json
from pathlib import Path


class DomainVocabulary:
    """Manages domain-specific vocabulary for policy analysis and DNP standards."""
    
    def __init__(self, vocabulary_path: Optional[str] = None):
        self.vocabulary_path = vocabulary_path or "data/domain_vocabulary.json"
        self._policy_terms: Dict[str, Set[str]] = {}
        self._dnp_terms: Dict[str, Set[str]] = {}
        self._evaluation_criteria: Dict[str, Set[str]] = {}
        self._conceptual_mappings: Dict[str, List[str]] = {}
        
        self._initialize_vocabulary()
    
    def _initialize_vocabulary(self):
        """Initialize domain vocabulary with policy and DNP-specific terms."""
        # Policy analysis terms
        self._policy_terms = {
            "implementation": {
                "execution", "deployment", "rollout", "enactment", 
                "operationalization", "realization", "application"
            },
            "effectiveness": {
                "efficacy", "impact", "outcomes", "results", 
                "performance", "success", "achievement"
            },
            "evaluation": {
                "assessment", "appraisal", "review", "analysis", 
                "measurement", "monitoring", "audit"
            },
            "stakeholder": {
                "participant", "actor", "party", "constituent", 
                "beneficiary", "user", "client"
            },
            "framework": {
                "model", "structure", "approach", "methodology", 
                "system", "schema", "architecture"
            }
        }
        
        # DNP-specific terms
        self._dnp_terms = {
            "doctoral": {
                "PhD", "doctorate", "terminal", "advanced", 
                "post-graduate", "research-focused"
            },
            "practice": {
                "clinical", "applied", "professional", "field-based", 
                "practical", "real-world", "hands-on"
            },
            "nursing": {
                "healthcare", "patient care", "clinical care", 
                "medical", "therapeutic", "nursing practice"
            },
            "competency": {
                "skill", "ability", "proficiency", "capability", 
                "expertise", "qualification", "standard"
            },
            "evidence-based": {
                "research-informed", "data-driven", "empirical", 
                "scientifically-grounded", "best-practice"
            }
        }
        
        # Evaluation criteria terms
        self._evaluation_criteria = {
            "quality": {
                "excellence", "standard", "benchmark", "rigor", 
                "reliability", "validity", "credibility"
            },
            "outcome": {
                "result", "effect", "consequence", "impact", 
                "achievement", "deliverable", "product"
            },
            "process": {
                "procedure", "method", "workflow", "mechanism", 
                "approach", "protocol", "pathway"
            },
            "metric": {
                "measure", "indicator", "benchmark", "criterion", 
                "parameter", "variable", "assessment tool"
            }
        }
        
        # Conceptual mappings for broader searches
        self._conceptual_mappings = {
            "policy": ["governance", "regulation", "guideline", "standard", "protocol"],
            "education": ["learning", "training", "development", "curriculum", "pedagogy"],
            "research": ["study", "investigation", "inquiry", "analysis", "examination"],
            "leadership": ["management", "administration", "supervision", "direction", "guidance"],
            "innovation": ["advancement", "improvement", "modernization", "transformation", "change"]
        }
    
    def get_synonyms(self, term: str) -> Set[str]:
        """Get synonyms for a given term from domain vocabulary."""
        term_lower = term.lower()
        synonyms = set()
        
        # Check all vocabulary categories
        for category_dict in [self._policy_terms, self._dnp_terms, self._evaluation_criteria]:
            for key, values in category_dict.items():
                if term_lower == key or term_lower in values:
                    synonyms.update(values)
                    synonyms.add(key)
        
        # Remove the original term from synonyms
        synonyms.discard(term_lower)
        return synonyms
    
    def get_related_concepts(self, term: str) -> List[str]:
        """Get related concepts for broader conceptual searches."""
        term_lower = term.lower()
        return self._conceptual_mappings.get(term_lower, [])
    
    def get_domain_context(self, query: str) -> Dict[str, List[str]]:
        """Analyze query and return relevant domain contexts."""
        query_lower = query.lower()
        context = {
            "policy_dimensions": [],
            "dnp_aspects": [],
            "evaluation_criteria": []
        }
        
        # Check for policy terms
        for term, synonyms in self._policy_terms.items():
            if term in query_lower or any(syn in query_lower for syn in synonyms):
                context["policy_dimensions"].append(term)
        
        # Check for DNP terms
        for term, synonyms in self._dnp_terms.items():
            if term in query_lower or any(syn in query_lower for syn in synonyms):
                context["dnp_aspects"].append(term)
        
        # Check for evaluation criteria
        for term, synonyms in self._evaluation_criteria.items():
            if term in query_lower or any(syn in query_lower for syn in synonyms):
                context["evaluation_criteria"].append(term)
        
        return context
    
    def expand_with_domain_terms(self, query: str) -> List[str]:
        """Expand query with domain-specific terminology."""
        expansions = []
        words = query.lower().split()
        
        for word in words:
            synonyms = self.get_synonyms(word)
            if synonyms:
                # Create variations with synonyms
                for synonym in list(synonyms)[:3]:  # Limit to top 3 synonyms
                    expanded_query = query.replace(word, synonym, 1)
                    expansions.append(expanded_query)
        
        return expansions
    
    def save_vocabulary(self, path: Optional[str] = None):
        """Save vocabulary to JSON file."""
        save_path = path or self.vocabulary_path
        vocabulary_data = {
            "policy_terms": {k: list(v) for k, v in self._policy_terms.items()},
            "dnp_terms": {k: list(v) for k, v in self._dnp_terms.items()},
            "evaluation_criteria": {k: list(v) for k, v in self._evaluation_criteria.items()},
            "conceptual_mappings": self._conceptual_mappings
        }
        
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(vocabulary_data, f, indent=2, ensure_ascii=False)
    
    def load_vocabulary(self, path: Optional[str] = None):
        """Load vocabulary from JSON file."""
        load_path = path or self.vocabulary_path
        
        try:
            with open(load_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self._policy_terms = {k: set(v) for k, v in data.get("policy_terms", {}).items()}
            self._dnp_terms = {k: set(v) for k, v in data.get("dnp_terms", {}).items()}
            self._evaluation_criteria = {k: set(v) for k, v in data.get("evaluation_criteria", {}).items()}
            self._conceptual_mappings = data.get("conceptual_mappings", {})
        except FileNotFoundError:
            # Use default vocabulary if file doesn't exist
            pass