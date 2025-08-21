"""
Evidence processing system for generating structured evidence objects with citation information.
Integrates with scoring and classification systems for full audit trails.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
from uuid import uuid4
from datetime import datetime
import json
from enum import Enum


class EvidenceType(Enum):
    """Types of evidence that can be processed."""
    DIRECT_QUOTE = "direct_quote"
    PARAPHRASE = "paraphrase"
    STATISTICAL = "statistical"
    EXPERT_OPINION = "expert_opinion"
    CASE_STUDY = "case_study"


class ConfidenceLevel(Enum):
    """Confidence levels for evidence scoring."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class SourceMetadata:
    """Metadata for source documents."""
    document_id: str
    title: str
    author: str = ""
    publication_date: Optional[datetime] = None
    page_number: Optional[int] = None
    section_header: Optional[str] = None
    subsection_header: Optional[str] = None
    document_type: str = "document"
    url: Optional[str] = None
    doi: Optional[str] = None
    isbn: Optional[str] = None


@dataclass
class EvidenceChunk:
    """Processed evidence chunk with context."""
    chunk_id: str
    text: str
    context_before: str = ""
    context_after: str = ""
    start_position: int = 0
    end_position: int = 0
    processing_timestamp: datetime = field(default_factory=datetime.now)
    raw_text: str = ""


@dataclass
class Citation:
    """Standardized citation information."""
    citation_id: str
    formatted_reference: str
    short_reference: str
    inline_citation: str
    metadata: SourceMetadata
    
    def to_apa_format(self) -> str:
        """Generate APA format citation."""
        author = self.metadata.author if self.metadata.author else "Unknown Author"
        title = self.metadata.title
        year = self.metadata.publication_date.year if self.metadata.publication_date else "n.d."
        
        if self.metadata.url:
            return f"{author} ({year}). {title}. Retrieved from {self.metadata.url}"
        else:
            return f"{author} ({year}). {title}."
    
    def to_mla_format(self) -> str:
        """Generate MLA format citation."""
        author = self.metadata.author if self.metadata.author else "Unknown Author"
        title = self.metadata.title
        
        if self.metadata.publication_date:
            date_str = self.metadata.publication_date.strftime("%d %b %Y")
        else:
            date_str = "n.d."
            
        if self.metadata.url:
            return f'{author}. "{title}." Web. {date_str}.'
        else:
            return f'{author}. "{title}." {date_str}.'


@dataclass
class ScoringMetrics:
    """Scoring and classification metrics for evidence."""
    relevance_score: float = 0.0
    credibility_score: float = 0.0
    recency_score: float = 0.0
    authority_score: float = 0.0
    overall_score: float = 0.0
    confidence_level: ConfidenceLevel = ConfidenceLevel.MEDIUM
    classification_labels: List[str] = field(default_factory=list)
    processing_metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StructuredEvidence:
    """Complete structured evidence object with all metadata and traceability."""
    evidence_id: str
    question_id: str
    dimension: str
    evidence_type: EvidenceType
    chunk: EvidenceChunk
    citation: Citation
    scoring: ScoringMetrics
    exact_text: str
    context_text: str
    supporting_snippets: List[str] = field(default_factory=list)
    contradicting_snippets: List[str] = field(default_factory=list)
    creation_timestamp: datetime = field(default_factory=datetime.now)
    audit_trail: List[Dict[str, Any]] = field(default_factory=list)
    
    def add_audit_entry(self, action: str, details: Dict[str, Any]):
        """Add an entry to the audit trail."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "details": details
        }
        self.audit_trail.append(entry)
    
    def get_traceability_path(self) -> Dict[str, str]:
        """Get the full traceability path from source to evidence."""
        return {
            "document_id": self.citation.metadata.document_id,
            "chunk_id": self.chunk.chunk_id,
            "evidence_id": self.evidence_id,
            "question_id": self.question_id,
            "dimension": self.dimension
        }


class EvidenceProcessor:
    """Main processor for generating structured evidence objects."""
    
    def __init__(self):
        self.citation_formatter = CitationFormatter()
        self.scoring_system = EvidenceScoringSystem()
    
    def process_evidence_chunks(
        self,
        chunks: List[EvidenceChunk],
        metadata_list: List[SourceMetadata],
        question_id: str,
        dimension: str,
        evidence_type: EvidenceType = EvidenceType.DIRECT_QUOTE
    ) -> List[StructuredEvidence]:
        """
        Process evidence chunks and generate structured evidence objects.
        
        Args:
            chunks: List of processed evidence chunks
            metadata_list: List of source metadata for each chunk
            question_id: Identifier for the question being answered
            dimension: Dimension/aspect being evaluated
            evidence_type: Type of evidence being processed
            
        Returns:
            List of structured evidence objects
        """
        if len(chunks) != len(metadata_list):
            raise ValueError("Number of chunks must match number of metadata entries")
        
        structured_evidence_list = []
        
        for chunk, metadata in zip(chunks, metadata_list):
            # Generate unique evidence ID
            evidence_id = f"ev_{uuid4().hex[:8]}"
            
            # Create citation
            citation = self.citation_formatter.create_citation(metadata)
            
            # Generate scoring metrics
            scoring = self.scoring_system.score_evidence(chunk, metadata, question_id, dimension)
            
            # Determine context text
            context_text = self._build_context_text(chunk)
            
            # Create structured evidence object
            evidence = StructuredEvidence(
                evidence_id=evidence_id,
                question_id=question_id,
                dimension=dimension,
                evidence_type=evidence_type,
                chunk=chunk,
                citation=citation,
                scoring=scoring,
                exact_text=chunk.text,
                context_text=context_text
            )
            
            # Add initial audit trail entry
            evidence.add_audit_entry("created", {
                "processor": "EvidenceProcessor",
                "source_document": metadata.document_id,
                "chunk_processed": chunk.chunk_id
            })
            
            structured_evidence_list.append(evidence)
        
        return structured_evidence_list
    
    def _build_context_text(self, chunk: EvidenceChunk) -> str:
        """Build context text with surrounding information."""
        context_parts = []
        
        if chunk.context_before:
            context_parts.append(f"...{chunk.context_before}")
        
        context_parts.append(f"**{chunk.text}**")
        
        if chunk.context_after:
            context_parts.append(f"{chunk.context_after}...")
        
        return " ".join(context_parts)
    
    def aggregate_evidence_by_dimension(
        self,
        evidence_list: List[StructuredEvidence]
    ) -> Dict[str, List[StructuredEvidence]]:
        """Aggregate evidence by dimension for analysis."""
        aggregated = {}
        
        for evidence in evidence_list:
            if evidence.dimension not in aggregated:
                aggregated[evidence.dimension] = []
            aggregated[evidence.dimension].append(evidence)
        
        return aggregated
    
    def generate_evidence_summary(
        self,
        evidence_list: List[StructuredEvidence]
    ) -> Dict[str, Any]:
        """Generate summary statistics for processed evidence."""
        if not evidence_list:
            return {"total_evidence": 0}
        
        dimensions = set(e.dimension for e in evidence_list)
        evidence_types = set(e.evidence_type.value for e in evidence_list)
        avg_score = sum(e.scoring.overall_score for e in evidence_list) / len(evidence_list)
        
        return {
            "total_evidence": len(evidence_list),
            "dimensions_covered": list(dimensions),
            "evidence_types": list(evidence_types),
            "average_overall_score": avg_score,
            "high_confidence_count": sum(1 for e in evidence_list 
                                       if e.scoring.confidence_level == ConfidenceLevel.HIGH),
            "unique_sources": len(set(e.citation.metadata.document_id for e in evidence_list))
        }


class CitationFormatter:
    """Handles creation and formatting of citations."""
    
    def create_citation(self, metadata: SourceMetadata) -> Citation:
        """Create a standardized citation from metadata."""
        citation_id = f"cite_{uuid4().hex[:8]}"
        
        # Generate formatted reference
        formatted_ref = self._generate_formatted_reference(metadata)
        short_ref = self._generate_short_reference(metadata)
        inline_citation = self._generate_inline_citation(metadata)
        
        return Citation(
            citation_id=citation_id,
            formatted_reference=formatted_ref,
            short_reference=short_ref,
            inline_citation=inline_citation,
            metadata=metadata
        )
    
    def _generate_formatted_reference(self, metadata: SourceMetadata) -> str:
        """Generate a complete formatted reference."""
        parts = []
        
        if metadata.author:
            parts.append(metadata.author)
        
        if metadata.publication_date:
            parts.append(f"({metadata.publication_date.year})")
        
        parts.append(f'"{metadata.title}"')
        
        if metadata.page_number:
            parts.append(f"p. {metadata.page_number}")
        
        if metadata.section_header:
            parts.append(f"Section: {metadata.section_header}")
        
        return ", ".join(parts)
    
    def _generate_short_reference(self, metadata: SourceMetadata) -> str:
        """Generate a short reference for inline use."""
        author = metadata.author.split()[-1] if metadata.author else "Unknown"  # Use last name
        year = metadata.publication_date.year if metadata.publication_date else "n.d."
        
        if metadata.page_number:
            return f"{author} {year}, p. {metadata.page_number}"
        else:
            return f"{author} {year}"
    
    def _generate_inline_citation(self, metadata: SourceMetadata) -> str:
        """Generate inline citation format."""
        author = metadata.author.split()[-1] if metadata.author else "Unknown"  # Use last name
        year = metadata.publication_date.year if metadata.publication_date else "n.d."
        
        if metadata.page_number:
            return f"({author}, {year}, p. {metadata.page_number})"
        else:
            return f"({author}, {year})"


class EvidenceScoringSystem:
    """System for scoring and classifying evidence."""
    
    def score_evidence(
        self,
        chunk: EvidenceChunk,
        metadata: SourceMetadata,
        question_id: str,
        dimension: str
    ) -> ScoringMetrics:
        """Score evidence across multiple dimensions."""
        
        # Calculate individual scores
        relevance_score = self._calculate_relevance_score(chunk.text, question_id, dimension)
        credibility_score = self._calculate_credibility_score(metadata)
        recency_score = self._calculate_recency_score(metadata.publication_date)
        authority_score = self._calculate_authority_score(metadata)
        
        # Calculate overall score
        weights = {"relevance": 0.4, "credibility": 0.3, "recency": 0.2, "authority": 0.1}
        overall_score = (
            relevance_score * weights["relevance"] +
            credibility_score * weights["credibility"] +
            recency_score * weights["recency"] +
            authority_score * weights["authority"]
        )
        
        # Determine confidence level
        confidence_level = self._determine_confidence_level(overall_score)
        
        # Generate classification labels
        labels = self._classify_evidence(chunk.text, dimension)
        
        return ScoringMetrics(
            relevance_score=relevance_score,
            credibility_score=credibility_score,
            recency_score=recency_score,
            authority_score=authority_score,
            overall_score=overall_score,
            confidence_level=confidence_level,
            classification_labels=labels,
            processing_metadata={
                "scoring_timestamp": datetime.now().isoformat(),
                "weights_used": weights
            }
        )
    
    def _calculate_relevance_score(self, text: str, question_id: str, dimension: str) -> float:
        """Calculate relevance score based on text content and question/dimension."""
        # Simplified relevance scoring - in practice, this would use more sophisticated NLP
        score = 0.5  # Base score
        
        # Check for keyword matches (simplified)
        if dimension.lower() in text.lower():
            score += 0.3
        
        # Check text length (optimal range)
        text_length = len(text.split())
        if 20 <= text_length <= 100:
            score += 0.2
        
        return min(score, 1.0)
    
    def _calculate_credibility_score(self, metadata: SourceMetadata) -> float:
        """Calculate credibility score based on source metadata."""
        score = 0.5  # Base score
        
        # Academic sources get higher scores
        if metadata.doi or "journal" in metadata.document_type.lower():
            score += 0.3
        
        # Known authors get higher scores
        if metadata.author and metadata.author != "Unknown Author":
            score += 0.2
        
        return min(score, 1.0)
    
    def _calculate_recency_score(self, publication_date: Optional[datetime]) -> float:
        """Calculate recency score based on publication date."""
        if not publication_date:
            return 0.3  # Default for unknown dates
        
        years_old = (datetime.now() - publication_date).days / 365.25
        
        if years_old <= 2:
            return 1.0
        elif years_old <= 5:
            return 0.8
        elif years_old <= 10:
            return 0.6
        else:
            return 0.4
    
    def _calculate_authority_score(self, metadata: SourceMetadata) -> float:
        """Calculate authority score based on source characteristics."""
        score = 0.5  # Base score
        
        # Check for authoritative indicators
        if metadata.author and len(metadata.author.split()) > 1:
            score += 0.2
        
        if metadata.isbn or metadata.doi:
            score += 0.3
        
        return min(score, 1.0)
    
    def _determine_confidence_level(self, overall_score: float) -> ConfidenceLevel:
        """Determine confidence level based on overall score."""
        if overall_score >= 0.8:
            return ConfidenceLevel.HIGH
        elif overall_score >= 0.6:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
    
    def _classify_evidence(self, text: str, dimension: str) -> List[str]:
        """Generate classification labels for evidence."""
        labels = []
        
        # Simple keyword-based classification
        if any(word in text.lower() for word in ["statistics", "data", "percent", "%"]):
            labels.append("quantitative")
        
        if any(word in text.lower() for word in ["expert", "professor", "dr.", "researcher"]):
            labels.append("expert_opinion")
        
        if any(word in text.lower() for word in ["case study", "example", "instance"]):
            labels.append("case_study")
        
        labels.append(dimension.lower().replace(" ", "_"))
        
        return labels


def create_sample_evidence() -> List[StructuredEvidence]:
    """Create sample structured evidence for demonstration."""
    processor = EvidenceProcessor()
    
    # Sample data
    sample_chunks = [
        EvidenceChunk(
            chunk_id="chunk_001",
            text="Machine learning algorithms have shown 85% accuracy in medical diagnosis applications.",
            context_before="Recent studies in healthcare technology indicate that",
            context_after="This represents a significant improvement over traditional methods.",
            start_position=150,
            end_position=250
        )
    ]
    
    sample_metadata = [
        SourceMetadata(
            document_id="doc_001",
            title="Advances in Medical AI Systems",
            author="Dr. Sarah Johnson",
            publication_date=datetime(2023, 6, 15),
            page_number=42,
            section_header="Results and Analysis",
            document_type="academic_journal"
        )
    ]
    
    return processor.process_evidence_chunks(
        chunks=sample_chunks,
        metadata_list=sample_metadata,
        question_id="q_001",
        dimension="accuracy",
        evidence_type=EvidenceType.STATISTICAL
    )


if __name__ == "__main__":
    # Demonstration
    sample_evidence = create_sample_evidence()
    
    for evidence in sample_evidence:
        print(f"Evidence ID: {evidence.evidence_id}")
        print(f"Citation: {evidence.citation.formatted_reference}")
        print(f"Score: {evidence.scoring.overall_score:.2f}")
        print(f"Confidence: {evidence.scoring.confidence_level.value}")
        print(f"Traceability: {evidence.get_traceability_path()}")
        print("-" * 50)