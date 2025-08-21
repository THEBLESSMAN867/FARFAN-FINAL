# Technical Architecture Guide - NLP Engine Package

## Table of Contents
1. [System Overview](#system-overview)
2. [Package Structure](#package-structure)
3. [Data Models](#data-models)
4. [Processing Pipelines](#processing-pipelines)
5. [Module Integration](#module-integration)
6. [API Reference](#api-reference)
7. [Configuration](#configuration)

## System Overview

The NLP Engine is a comprehensive document analysis system designed to process PDF planning documents and generate analytical insights through advanced natural language processing techniques. The system implements a modular architecture with distinct processing stages for ingestion, analysis, vectorial search, and scoring.

### Core Components
- **Document Ingestion Engine**: Handles PDF upload, parsing, and preprocessing
- **NLP Processing Module**: Performs text analysis, entity extraction, and semantic understanding
- **Vectorial Search Engine**: Implements similarity search and document retrieval
- **Scoring Engine**: Evaluates documents across multiple criteria
- **Dashboard Interface**: Provides visualization and user interaction capabilities

## Package Structure

```
nlp_engine/
├── core/
│   ├── __init__.py
│   ├── config.py              # System configuration
│   ├── exceptions.py          # Custom exceptions
│   └── logging.py             # Logging utilities
├── ingestion/
│   ├── __init__.py
│   ├── pdf_parser.py          # PDF text extraction
│   ├── preprocessor.py        # Text cleaning and normalization
│   ├── document_validator.py  # Input validation
│   └── storage_manager.py     # Document storage operations
├── nlp/
│   ├── __init__.py
│   ├── text_analyzer.py       # Core NLP analysis
│   ├── entity_extractor.py    # Named entity recognition
│   ├── semantic_processor.py  # Semantic analysis
│   ├── embedding_generator.py # Vector embeddings
│   └── language_models.py     # Language model interfaces
├── search/
│   ├── __init__.py
│   ├── vector_store.py        # Vector database operations
│   ├── similarity_engine.py   # Similarity calculations
│   ├── query_processor.py     # Search query handling
│   └── index_manager.py       # Search index management
├── scoring/
│   ├── __init__.py
│   ├── completeness_scorer.py # Completeness evaluation
│   ├── coherence_scorer.py    # Coherence assessment
│   ├── robustness_scorer.py   # Robustness analysis
│   ├── normative_scorer.py    # Normative alignment
│   └── composite_scorer.py    # Combined scoring logic
├── dashboard/
│   ├── __init__.py
│   ├── data_providers.py      # Data access layer
│   ├── visualization.py       # Chart and graph generation
│   ├── filters.py             # Dimensional filtering
│   └── evidence_tracer.py     # Source document tracing
└── utils/
    ├── __init__.py
    ├── text_utils.py          # Text manipulation utilities
    ├── math_utils.py          # Mathematical operations
    └── validation_utils.py    # Data validation helpers
```

## Data Models

### Document Model
```python
@dataclass
class Document:
    id: str
    title: str
    content: str
    metadata: Dict[str, Any]
    upload_timestamp: datetime
    processing_status: ProcessingStatus
    file_path: str
    file_size: int
    page_count: int
    language: str
    embeddings: Optional[List[float]] = None
```

### Analysis Result Model
```python
@dataclass
class AnalysisResult:
    document_id: str
    completeness_score: float
    coherence_score: float
    robustness_score: float
    normative_alignment_score: float
    composite_score: float
    entities: List[Entity]
    key_concepts: List[Concept]
    evidence_segments: List[EvidenceSegment]
    processing_metadata: ProcessingMetadata
```

### Evidence Segment Model
```python
@dataclass
class EvidenceSegment:
    id: str
    document_id: str
    page_number: int
    text_content: str
    relevance_score: float
    position_start: int
    position_end: int
    category: str
    confidence_level: float
```

## Processing Pipelines

### Document Ingestion Pipeline

1. **Upload Validation**
   - File format verification (PDF only)
   - Size limit enforcement (configurable)
   - Content type validation
   - Malware scanning (optional)

2. **Text Extraction**
   - PDF parsing using PyMuPDF/pdfplumber
   - OCR fallback for scanned documents
   - Metadata extraction (title, author, creation date)
   - Page-level content segmentation

3. **Preprocessing**
   - Text normalization and cleaning
   - Language detection
   - Encoding standardization
   - Noise removal (headers, footers, page numbers)

4. **Storage**
   - Raw document storage
   - Processed text storage
   - Metadata indexing
   - Version control management

### NLP Processing Pipeline

1. **Text Analysis**
   - Tokenization and sentence segmentation
   - Part-of-speech tagging
   - Dependency parsing
   - Syntax tree generation

2. **Entity Extraction**
   - Named entity recognition (NER)
   - Custom entity types for planning documents
   - Entity linking and disambiguation
   - Confidence scoring

3. **Semantic Processing**
   - Semantic role labeling
   - Concept extraction
   - Relationship identification
   - Topic modeling

4. **Embedding Generation**
   - Sentence-level embeddings
   - Paragraph-level embeddings
   - Document-level embeddings
   - Multi-scale representation

### Scoring Pipeline

1. **Completeness Evaluation**
   - Required section identification
   - Content coverage analysis
   - Gap detection and quantification
   - Baseline comparison

2. **Coherence Assessment**
   - Logical flow analysis
   - Argument structure evaluation
   - Consistency checking
   - Narrative coherence scoring

3. **Robustness Analysis**
   - Evidence quality assessment
   - Source credibility evaluation
   - Assumption validation
   - Risk factor identification

4. **Normative Alignment**
   - Regulatory compliance checking
   - Best practice adherence
   - Standard framework alignment
   - Policy consistency validation

## Module Integration

### Ingestion → NLP Processing
```python
class IngestionProcessor:
    def process_document(self, document: Document) -> ProcessingResult:
        # Parse and validate document
        parsed_content = self.pdf_parser.extract_text(document.file_path)
        cleaned_content = self.preprocessor.clean_text(parsed_content)
        
        # Pass to NLP pipeline
        nlp_result = self.nlp_processor.analyze_text(cleaned_content)
        
        return ProcessingResult(document=document, nlp_analysis=nlp_result)
```

### NLP Processing → Vectorial Search
```python
class NLPSearchIntegration:
    def index_document(self, analysis_result: AnalysisResult) -> None:
        # Generate embeddings
        embeddings = self.embedding_generator.generate_embeddings(
            analysis_result.processed_text
        )
        
        # Store in vector database
        self.vector_store.store_embeddings(
            document_id=analysis_result.document_id,
            embeddings=embeddings,
            metadata=analysis_result.metadata
        )
```

### Search → Scoring Integration
```python
class SearchScoringBridge:
    def find_evidence(self, query: str, document_id: str) -> List[EvidenceSegment]:
        # Perform similarity search
        similar_segments = self.similarity_engine.search(
            query_vector=self.embedding_generator.embed_query(query),
            document_filter=document_id
        )
        
        # Score evidence relevance
        scored_evidence = self.scoring_engine.score_evidence(similar_segments)
        
        return scored_evidence
```

## API Reference

### Ingestion API
```python
class DocumentIngestionAPI:
    def upload_document(self, file: UploadFile) -> DocumentResponse:
        """Upload and process a PDF document"""
        
    def get_processing_status(self, document_id: str) -> ProcessingStatus:
        """Check document processing status"""
        
    def list_documents(self, filters: Optional[DocumentFilter]) -> List[DocumentSummary]:
        """List processed documents with optional filtering"""
```

### Analysis API
```python
class AnalysisAPI:
    def analyze_document(self, document_id: str) -> AnalysisResult:
        """Perform complete analysis on document"""
        
    def get_scores(self, document_id: str) -> ScoreBreakdown:
        """Retrieve scoring breakdown"""
        
    def search_evidence(self, query: str, document_id: str) -> List[EvidenceSegment]:
        """Search for evidence within document"""
```

### Dashboard API
```python
class DashboardAPI:
    def get_dashboard_data(self, filters: DashboardFilter) -> DashboardData:
        """Retrieve dashboard visualization data"""
        
    def get_evidence_trace(self, evidence_id: str) -> EvidenceTrace:
        """Trace evidence back to source document"""
        
    def export_report(self, document_ids: List[str], format: str) -> ReportFile:
        """Generate and export analysis report"""
```

## Configuration

### Environment Configuration
```yaml
# config/production.yaml
nlp_engine:
  ingestion:
    max_file_size: 50MB
    supported_formats: [pdf]
    ocr_enabled: true
    storage_backend: s3
  
  nlp:
    model_name: "bert-base-uncased"
    embedding_dimension: 768
    batch_size: 32
    max_sequence_length: 512
  
  search:
    vector_database: "faiss"
    similarity_threshold: 0.7
    max_results: 100
  
  scoring:
    completeness_weight: 0.25
    coherence_weight: 0.25
    robustness_weight: 0.25
    normative_weight: 0.25
```

### Model Configuration
```python
# Configuration for different analysis models
MODEL_CONFIGS = {
    "planning_documents": {
        "entity_types": ["location", "timeline", "stakeholder", "regulation"],
        "required_sections": ["executive_summary", "methodology", "recommendations"],
        "normative_frameworks": ["ISO14001", "local_planning_code"]
    },
    "policy_documents": {
        "entity_types": ["policy_area", "target_group", "implementation_date"],
        "required_sections": ["objectives", "implementation", "evaluation"],
        "normative_frameworks": ["policy_framework_v2"]
    }
}
```

This architecture provides a scalable, modular foundation for the NLP engine system with clear separation of concerns and well-defined integration points between components.