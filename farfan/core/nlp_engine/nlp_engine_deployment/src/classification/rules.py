"""
Rule engine for evidence classification logic.
Contains rules for mapping evidence to dimensions, Decalogue points, and DNP standards.
"""

from typing import List, Dict, Any
import re


class ClassificationRuleEngine:
    """
    Rule-based classification engine that defines criteria for categorizing evidence.
    """
    
    def __init__(self):
        """Initialize rule engine with classification patterns."""
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile regex patterns for efficient matching."""
        # Financial patterns
        self.financial_patterns = [
            re.compile(r'\b(revenue|profit|cost|budget|financial|roi|investment|earnings)\b', re.IGNORECASE),
            re.compile(r'\b(accounting|finance|monetary|fiscal|economic)\b', re.IGNORECASE),
            re.compile(r'\$[\d,]+|[\d,]+\s*(?:million|billion|thousand)', re.IGNORECASE)
        ]
        
        # Operational patterns
        self.operational_patterns = [
            re.compile(r'\b(process|operations|efficiency|performance|workflow|production)\b', re.IGNORECASE),
            re.compile(r'\b(implementation|execution|deployment|maintenance)\b', re.IGNORECASE),
            re.compile(r'\b(quality|productivity|optimization|streamline)\b', re.IGNORECASE)
        ]
        
        # Strategic patterns
        self.strategic_patterns = [
            re.compile(r'\b(strategy|strategic|vision|mission|goals|objectives)\b', re.IGNORECASE),
            re.compile(r'\b(planning|roadmap|initiative|transformation)\b', re.IGNORECASE),
            re.compile(r'\b(competitive|market|growth|expansion)\b', re.IGNORECASE)
        ]
        
        # Compliance patterns
        self.compliance_patterns = [
            re.compile(r'\b(compliance|regulation|regulatory|legal|law)\b', re.IGNORECASE),
            re.compile(r'\b(audit|inspection|certification|standard)\b', re.IGNORECASE),
            re.compile(r'\b(requirement|mandate|policy|guideline)\b', re.IGNORECASE)
        ]
        
        # Risk patterns
        self.risk_patterns = [
            re.compile(r'\b(risk|threat|vulnerability|exposure|hazard)\b', re.IGNORECASE),
            re.compile(r'\b(mitigation|control|prevention|assessment)\b', re.IGNORECASE),
            re.compile(r'\b(security|safety|protection|incident)\b', re.IGNORECASE)
        ]
        
        # Stakeholder patterns
        self.stakeholder_patterns = [
            re.compile(r'\b(stakeholder|customer|client|community|shareholder)\b', re.IGNORECASE),
            re.compile(r'\b(engagement|relationship|communication|feedback)\b', re.IGNORECASE),
            re.compile(r'\b(public|society|social|community)\b', re.IGNORECASE)
        ]
        
        # Sustainability patterns
        self.sustainability_patterns = [
            re.compile(r'\b(sustainability|sustainable|environmental|green|eco)\b', re.IGNORECASE),
            re.compile(r'\b(carbon|emission|climate|renewable|conservation)\b', re.IGNORECASE),
            re.compile(r'\b(ESG|environment|social|governance)\b', re.IGNORECASE)
        ]
        
        # Innovation patterns
        self.innovation_patterns = [
            re.compile(r'\b(innovation|innovative|technology|digital|automation)\b', re.IGNORECASE),
            re.compile(r'\b(research|development|R&D|breakthrough|advancement)\b', re.IGNORECASE),
            re.compile(r'\b(AI|machine learning|blockchain|IoT|cloud)\b', re.IGNORECASE)
        ]
    
    # Dimension classification rules
    def matches_financial_criteria(self, text: str, keywords: List[str]) -> bool:
        """Check if evidence matches financial dimension criteria."""
        return self._matches_patterns(text, self.financial_patterns) or any(
            kw in ['revenue', 'profit', 'cost', 'budget', 'financial', 'investment', 'roi'] 
            for kw in keywords
        )
    
    def matches_operational_criteria(self, text: str, keywords: List[str]) -> bool:
        """Check if evidence matches operational dimension criteria."""
        return self._matches_patterns(text, self.operational_patterns) or any(
            kw in ['process', 'operations', 'efficiency', 'performance', 'workflow', 'production']
            for kw in keywords
        )
    
    def matches_strategic_criteria(self, text: str, keywords: List[str]) -> bool:
        """Check if evidence matches strategic dimension criteria."""
        return self._matches_patterns(text, self.strategic_patterns)
    
    def matches_compliance_criteria(self, text: str, keywords: List[str]) -> bool:
        """Check if evidence matches compliance dimension criteria."""
        return self._matches_patterns(text, self.compliance_patterns) or any(
            kw in ['compliance', 'audit'] for kw in keywords
        )
    
    def matches_risk_criteria(self, text: str, keywords: List[str]) -> bool:
        """Check if evidence matches risk management dimension criteria."""
        return self._matches_patterns(text, self.risk_patterns) or any(
            kw in ['risk', 'threat', 'vulnerability', 'mitigation'] for kw in keywords
        )
    
    def matches_stakeholder_criteria(self, text: str, keywords: List[str]) -> bool:
        """Check if evidence matches stakeholder engagement dimension criteria."""
        return self._matches_patterns(text, self.stakeholder_patterns)
    
    def matches_sustainability_criteria(self, text: str, keywords: List[str]) -> bool:
        """Check if evidence matches sustainability dimension criteria."""
        return self._matches_patterns(text, self.sustainability_patterns)
    
    def matches_innovation_criteria(self, text: str, keywords: List[str]) -> bool:
        """Check if evidence matches innovation dimension criteria."""
        return self._matches_patterns(text, self.innovation_patterns)
    
    # Decalogue point classification rules
    def matches_transparency_criteria(self, text: str) -> bool:
        """Check if evidence matches transparency Decalogue point."""
        patterns = [
            re.compile(r'\b(transparent|transparency|open|disclosure|visible)\b', re.IGNORECASE),
            re.compile(r'\b(report|reporting|publish|public|accessible)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_accountability_criteria(self, text: str) -> bool:
        """Check if evidence matches accountability Decalogue point."""
        patterns = [
            re.compile(r'\b(accountable|accountability|responsible|ownership)\b', re.IGNORECASE),
            re.compile(r'\b(oversight|governance|stewardship|duty)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_integrity_criteria(self, text: str) -> bool:
        """Check if evidence matches integrity Decalogue point."""
        patterns = [
            re.compile(r'\b(integrity|honest|honesty|truthful|authentic)\b', re.IGNORECASE),
            re.compile(r'\b(ethical|moral|principled|reliable)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_fairness_criteria(self, text: str) -> bool:
        """Check if evidence matches fairness Decalogue point."""
        patterns = [
            re.compile(r'\b(fair|fairness|equitable|equality|just|justice)\b', re.IGNORECASE),
            re.compile(r'\b(unbiased|impartial|balanced|inclusive)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_responsibility_criteria(self, text: str) -> bool:
        """Check if evidence matches responsibility Decalogue point."""
        patterns = [
            re.compile(r'\b(responsibility|responsible|duty|obligation)\b', re.IGNORECASE),
            re.compile(r'\b(care|stewardship|custodian|guardian)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_sustainability_decalogue_criteria(self, text: str) -> bool:
        """Check if evidence matches sustainability Decalogue point."""
        return self._matches_patterns(text, self.sustainability_patterns)
    
    def matches_innovation_decalogue_criteria(self, text: str) -> bool:
        """Check if evidence matches innovation Decalogue point."""
        return self._matches_patterns(text, self.innovation_patterns)
    
    def matches_collaboration_criteria(self, text: str) -> bool:
        """Check if evidence matches collaboration Decalogue point."""
        patterns = [
            re.compile(r'\b(collaboration|collaborative|partnership|teamwork)\b', re.IGNORECASE),
            re.compile(r'\b(cooperation|alliance|joint|together)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_excellence_criteria(self, text: str) -> bool:
        """Check if evidence matches excellence Decalogue point."""
        patterns = [
            re.compile(r'\b(excellence|excellent|outstanding|superior|best)\b', re.IGNORECASE),
            re.compile(r'\b(quality|premium|world-class|leading|top)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_ethical_conduct_criteria(self, text: str) -> bool:
        """Check if evidence matches ethical conduct Decalogue point."""
        patterns = [
            re.compile(r'\b(ethical|ethics|moral|conduct|behavior)\b', re.IGNORECASE),
            re.compile(r'\b(values|principles|standards|code)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    # DNP standard classification rules
    def matches_governance_criteria(self, text: str) -> bool:
        """Check if evidence matches governance DNP standard."""
        patterns = [
            re.compile(r'\b(governance|board|director|oversight|control)\b', re.IGNORECASE),
            re.compile(r'\b(leadership|management|executive|authority)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_strategy_dnp_criteria(self, text: str) -> bool:
        """Check if evidence matches strategy DNP standard."""
        return self._matches_patterns(text, self.strategic_patterns)
    
    def matches_risk_dnp_criteria(self, text: str) -> bool:
        """Check if evidence matches risk management DNP standard."""
        return self._matches_patterns(text, self.risk_patterns)
    
    def matches_metrics_criteria(self, text: str) -> bool:
        """Check if evidence matches metrics & targets DNP standard."""
        patterns = [
            re.compile(r'\b(metric|metrics|measure|measurement|KPI|target)\b', re.IGNORECASE),
            re.compile(r'\b(indicator|benchmark|goal|objective|performance)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_value_creation_criteria(self, text: str) -> bool:
        """Check if evidence matches value creation DNP standard."""
        patterns = [
            re.compile(r'\b(value|creation|generate|deliver|provide)\b', re.IGNORECASE),
            re.compile(r'\b(benefit|return|impact|outcome|result)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_stakeholder_capitalism_criteria(self, text: str) -> bool:
        """Check if evidence matches stakeholder capitalism DNP standard."""
        patterns = [
            re.compile(r'\b(stakeholder|capitalism|shareholder|investor)\b', re.IGNORECASE),
            re.compile(r'\b(purpose|social|environmental|economic)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_reporting_criteria(self, text: str) -> bool:
        """Check if evidence matches reporting & disclosure DNP standard."""
        patterns = [
            re.compile(r'\b(report|reporting|disclosure|publish|communicate)\b', re.IGNORECASE),
            re.compile(r'\b(transparency|information|data|statement)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def matches_assurance_criteria(self, text: str) -> bool:
        """Check if evidence matches assurance DNP standard."""
        patterns = [
            re.compile(r'\b(assurance|verification|validation|audit|review)\b', re.IGNORECASE),
            re.compile(r'\b(confirm|certify|guarantee|ensure|verify)\b', re.IGNORECASE)
        ]
        return self._matches_patterns(text, patterns)
    
    def _matches_patterns(self, text: str, patterns: List[re.Pattern]) -> bool:
        """Check if text matches any of the given patterns."""
        return any(pattern.search(text) for pattern in patterns)