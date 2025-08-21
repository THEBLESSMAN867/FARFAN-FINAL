"""Synonym expansion for query optimization."""

from typing import List, Set, Dict, Optional
import nltk
from nltk.corpus import wordnet
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
import Levenshtein
from dataclasses import dataclass


@dataclass
class SynonymMatch:
    """Represents a synonym match with confidence score."""
    original_term: str
    synonym: str
    confidence: float
    source: str  # 'wordnet', 'domain', 'similarity'


class SynonymExpander:
    """Handles synonym expansion for query terms using multiple sources."""
    
    def __init__(self, domain_vocabulary=None, similarity_threshold: float = 0.8):
        self.domain_vocabulary = domain_vocabulary
        self.similarity_threshold = similarity_threshold
        self._lemmatizer = WordNetLemmatizer()
        self._stop_words = set(stopwords.words('english'))
        
        # Download required NLTK data
        self._ensure_nltk_data()
    
    def _ensure_nltk_data(self):
        """Ensure required NLTK data is downloaded."""
        required_data = ['punkt', 'wordnet', 'stopwords', 'averaged_perceptron_tagger']
        
        for dataset in required_data:
            try:
                nltk.data.find(f'tokenizers/{dataset}')
            except LookupError:
                try:
                    nltk.download(dataset, quiet=True)
                except Exception as e:
                    from ingestion_engine.exception_telemetry import log_structured_exception
                    log_structured_exception(
                        type(e), e, e.__traceback__,
                        context={
                            "dataset": dataset,
                            "operation": "nltk_download"
                        },
                        component="synonym_expander",
                        operation="download_nltk_data"
                    )
    
    def get_wordnet_synonyms(self, term: str) -> List[SynonymMatch]:
        """Get synonyms from WordNet."""
        synonyms = []
        lemmatized_term = self._lemmatizer.lemmatize(term.lower())
        
        try:
            synsets = wordnet.synsets(lemmatized_term)
            
            for synset in synsets[:3]:  # Limit to first 3 synsets for relevance
                for lemma in synset.lemmas():
                    synonym = lemma.name().replace('_', ' ')
                    
                    if (synonym.lower() != term.lower() and 
                        synonym.lower() not in self._stop_words and
                        len(synonym) > 2):
                        
                        # Calculate confidence based on synset frequency
                        confidence = min(0.9, lemma.count() / 100.0 + 0.3)
                        
                        synonyms.append(SynonymMatch(
                            original_term=term,
                            synonym=synonym,
                            confidence=confidence,
                            source='wordnet'
                        ))
        except Exception:
            pass  # WordNet might not be available
        
        return synonyms
    
    def get_domain_synonyms(self, term: str) -> List[SynonymMatch]:
        """Get synonyms from domain vocabulary."""
        if not self.domain_vocabulary:
            return []
        
        synonyms = []
        domain_syns = self.domain_vocabulary.get_synonyms(term)
        
        for synonym in domain_syns:
            synonyms.append(SynonymMatch(
                original_term=term,
                synonym=synonym,
                confidence=0.95,  # High confidence for domain-specific terms
                source='domain'
            ))
        
        return synonyms
    
    def get_similarity_synonyms(self, term: str, candidate_terms: List[str]) -> List[SynonymMatch]:
        """Get synonyms based on string similarity."""
        synonyms = []
        
        for candidate in candidate_terms:
            if candidate.lower() == term.lower():
                continue
            
            # Calculate Levenshtein similarity
            similarity = 1 - (Levenshtein.distance(term.lower(), candidate.lower()) / 
                            max(len(term), len(candidate)))
            
            if similarity >= self.similarity_threshold:
                synonyms.append(SynonymMatch(
                    original_term=term,
                    synonym=candidate,
                    confidence=similarity,
                    source='similarity'
                ))
        
        return synonyms
    
    def expand_term(self, term: str, candidate_terms: Optional[List[str]] = None) -> List[SynonymMatch]:
        """Expand a single term with synonyms from all sources."""
        if not term or term.lower() in self._stop_words:
            return []
        
        all_synonyms = []
        
        # Get WordNet synonyms
        all_synonyms.extend(self.get_wordnet_synonyms(term))
        
        # Get domain synonyms
        all_synonyms.extend(self.get_domain_synonyms(term))
        
        # Get similarity synonyms if candidate terms provided
        if candidate_terms:
            all_synonyms.extend(self.get_similarity_synonyms(term, candidate_terms))
        
        # Remove duplicates and sort by confidence
        seen = set()
        unique_synonyms = []
        
        for syn in sorted(all_synonyms, key=lambda x: x.confidence, reverse=True):
            if syn.synonym.lower() not in seen:
                seen.add(syn.synonym.lower())
                unique_synonyms.append(syn)
        
        return unique_synonyms[:5]  # Limit to top 5 synonyms per term
    
    def expand_query(self, query: str, candidate_terms: Optional[List[str]] = None) -> Dict[str, List[SynonymMatch]]:
        """Expand all terms in a query."""
        tokens = word_tokenize(query.lower())
        
        # Filter out punctuation and stop words
        meaningful_tokens = [
            token for token in tokens 
            if token.isalpha() and token not in self._stop_words and len(token) > 2
        ]
        
        expanded_terms = {}
        for token in meaningful_tokens:
            synonyms = self.expand_term(token, candidate_terms)
            if synonyms:
                expanded_terms[token] = synonyms
        
        return expanded_terms
    
    def generate_synonym_queries(self, query: str, max_variations: int = 5) -> List[Dict]:
        """Generate query variations using synonyms."""
        expanded_terms = self.expand_query(query)
        
        if not expanded_terms:
            return [{"query": query, "transformations": []}]
        
        variations = []
        original_tokens = word_tokenize(query)
        
        # Generate single-term substitution variations
        for term, synonyms in expanded_terms.items():
            for synonym_match in synonyms[:2]:  # Top 2 synonyms per term
                modified_query = query
                
                # Replace term with synonym (case-insensitive)
                words = modified_query.split()
                for i, word in enumerate(words):
                    if word.lower() == term:
                        words[i] = synonym_match.synonym
                        break
                
                new_query = " ".join(words)
                
                variations.append({
                    "query": new_query,
                    "transformations": [{
                        "type": "synonym_substitution",
                        "original_term": term,
                        "new_term": synonym_match.synonym,
                        "confidence": synonym_match.confidence,
                        "source": synonym_match.source
                    }]
                })
        
        # Add original query
        variations.insert(0, {
            "query": query, 
            "transformations": []
        })
        
        return variations[:max_variations]
    
    def get_expansion_statistics(self, query: str) -> Dict:
        """Get statistics about synonym expansion for a query."""
        expanded_terms = self.expand_query(query)
        
        stats = {
            "total_terms": len(word_tokenize(query)),
            "expandable_terms": len(expanded_terms),
            "total_synonyms": sum(len(syns) for syns in expanded_terms.values()),
            "sources": {"wordnet": 0, "domain": 0, "similarity": 0}
        }
        
        for synonyms in expanded_terms.values():
            for syn in synonyms:
                stats["sources"][syn.source] += 1
        
        return stats