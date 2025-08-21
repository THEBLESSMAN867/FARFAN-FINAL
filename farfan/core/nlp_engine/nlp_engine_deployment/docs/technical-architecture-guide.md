# Technical Architecture Guide - NLP Engine Package

## Overview

The NLP Engine package is a comprehensive system for processing and analyzing documents through natural language processing, vector search, and intelligent scoring mechanisms. The system provides automated analysis of strategic plans against predefined criteria (Decálogo alignment) with detailed evidence traceability.

## System Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         Web Interface                          │
├─────────────────────────────────────────────────────────────────┤
│                      API Gateway Layer                         │
├─────────────────────────────────────────────────────────────────┤
│  Document      │  NLP         │  Vector      │  Scoring        │
│  Ingestion     │  Processing  │  Search      │  Engine         │
│                │              │              │                 │
│  • Upload      │  • Text      │  • Embedding │  • Dimension    │
│  • Parsing     │    Extract   │    Generation│    Scoring      │
│  • Validation  │  • NER       │  • Similarity│  • Decálogo     │
│  • Storage     │  • Semantic  │    Search    │    Alignment    │
│                │    Analysis  │  • Indexing  │  • Evidence     │
│                │              │              │    Linking      │
└─────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Report Generation                           │
│                                                               │
│  • Dashboard Views  • PDF Reports  • Evidence Traceability   │
└─────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Data Storage Layer                        │
│                                                               │
│  • Document Store  • Vector Database  • Metadata Store       │
│  • Results Cache   • User Sessions    • System Logs          │
└─────────────────────────────────────────────────────────────────┘
```

## Package Structure

```
nlp_engine/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── config.py           # Configuration management
│   ├── exceptions.py       # Custom exception classes
│   └── constants.py        # System constants and enums
├── ingestion/
│   ├── __init__.py
│   ├── document_parser.py  # Document parsing (PDF, DOCX, TXT)
│   ├── text_extractor.py   # Text extraction utilities
│   ├── validator.py        # Document validation
│   └── storage.py          # Document storage management
├── nlp/
│   ├── __init__.py
│   ├── text_processor.py   # Text preprocessing and cleaning
│   ├── entity_extractor.py # Named Entity Recognition
│   ├── semantic_analyzer.py# Semantic analysis and topic modeling
│   └── embeddings.py       # Text embedding generation
├── vector_search/
│   ├── __init__.py
│   ├── embedding_store.py  # Vector database interface
│   ├── similarity_search.py# Semantic similarity search
│   └── indexer.py          # Vector indexing management
├── scoring/
│   ├── __init__.py
│   ├── dimension_scorer.py # Multi-dimensional scoring logic
│   ├── decalogo_matcher.py # Decálogo alignment scoring
│   ├── evidence_linker.py  # Evidence traceability
│   └── aggregator.py       # Score aggregation and weighting
├── reporting/
│   ├── __init__.py
│   ├── dashboard.py        # Dashboard data preparation
│   ├── pdf_generator.py    # PDF report generation
│   └── visualizations.py   # Chart and graph generation
├── api/
│   ├── __init__.py
│   ├── routes.py           # API endpoint definitions
│   ├── middleware.py       # Request/response middleware
│   └── serializers.py      # Data serialization
└── utils/
    ├── __init__.py
    ├── logging.py          # Logging configuration
    ├── metrics.py          # Performance metrics
    └── helpers.py          # Common utility functions
```

## Module Interactions

### 1. Document Ingestion Flow

```python
# Simplified interaction pattern
Document Upload → Document Parser → Text Extractor → Validator → Storage
                                      ↓
                               Text Processor → NLP Analysis
```

**Key Interactions:**
- `document_parser.py` handles multiple file formats and delegates to appropriate extractors
- `text_extractor.py` normalizes extracted text and handles encoding issues
- `validator.py` ensures document quality and completeness
- `storage.py` manages both raw documents and processed text

### 2. NLP Processing Pipeline

```python
# Processing workflow
Raw Text → Text Processor → Entity Extractor → Semantic Analyzer → Embeddings
                                                      ↓
                                              Vector Search Indexing
```

**Key Interactions:**
- `text_processor.py` cleans and normalizes text for downstream processing
- `entity_extractor.py` identifies key entities and concepts
- `semantic_analyzer.py` performs topic modeling and semantic clustering
- `embeddings.py` generates vector representations for similarity search

### 3. Vector Search Architecture

```python
# Search and retrieval flow
Query → Embedding Generation → Similarity Search → Ranked Results
                                      ↓
                                Vector Database
```

**Key Interactions:**
- `embedding_store.py` interfaces with vector database (e.g., Pinecone, Weaviate)
- `similarity_search.py` performs semantic search queries
- `indexer.py` manages vector index updates and optimization

### 4. Scoring Engine Workflow

```python
# Scoring pipeline
Processed Text → Dimension Scorer → Decálogo Matcher → Evidence Linker → Aggregator
                                                            ↓
                                                    Final Scores + Evidence
```

**Key Interactions:**
- `dimension_scorer.py` evaluates content across predefined dimensions
- `decalogo_matcher.py` aligns content with Decálogo principles
- `evidence_linker.py` tracks source evidence for each score
- `aggregator.py` combines scores with configurable weights

## Data Flow Between Components

### 1. Ingestion to Processing

```
Document → [Parsing] → Raw Text → [NLP Pipeline] → Structured Data
                                                       ↓
                                              [Vector Generation]
                                                       ↓
                                               Vector Database
```

### 2. Processing to Scoring

```
Structured Data → [Dimension Analysis] → Dimension Scores
                                              ↓
Vector Database → [Similarity Search] → Relevant Context
                                              ↓
                    [Evidence Linking] → Traced Scores
                                              ↓
                      [Aggregation] → Final Assessment
```

### 3. Scoring to Reporting

```
Final Assessment → [Dashboard Preparation] → Interactive Views
                                               ↓
                    [PDF Generation] → Static Reports
                                               ↓
                  [Visualization] → Charts & Graphs
```

## Core Design Patterns

### 1. Pipeline Pattern
Each major component (ingestion, NLP, scoring) follows a pipeline pattern with clear stages and error handling.

### 2. Strategy Pattern
Different scoring strategies and NLP models can be swapped based on configuration.

### 3. Observer Pattern
Progress tracking and logging throughout the processing pipeline.

### 4. Factory Pattern
Dynamic creation of parsers, analyzers, and scorers based on document type and configuration.

## Configuration Management

The system uses hierarchical configuration:

```python
# config.py structure
class Config:
    # Database connections
    DATABASE_URL: str
    VECTOR_DB_URL: str
    
    # NLP Model settings
    NLP_MODEL: str = "default"
    EMBEDDING_MODEL: str = "sentence-transformers"
    
    # Scoring parameters
    SCORING_WEIGHTS: Dict[str, float]
    DECALOGO_THRESHOLD: float = 0.7
    
    # Processing limits
    MAX_DOCUMENT_SIZE: int = 10_000_000  # bytes
    BATCH_SIZE: int = 100
```

## Error Handling and Logging

### Exception Hierarchy
```python
class NLPEngineException(Exception):
    """Base exception for NLP Engine"""

class IngestionError(NLPEngineException):
    """Document ingestion failures"""

class ProcessingError(NLPEngineException):
    """NLP processing failures"""

class ScoringError(NLPEngineException):
    """Scoring engine failures"""

class VectorSearchError(NLPEngineException):
    """Vector search failures"""
```

### Logging Strategy
- Structured logging with JSON format for production
- Different log levels for different components
- Performance metrics and timing information
- Error traceability with request IDs

## Performance Considerations

### 1. Asynchronous Processing
- Document processing pipelines run asynchronously
- Progress tracking for long-running operations
- Queue-based task management

### 2. Caching Strategy
- Vector embeddings cached for reuse
- NLP analysis results cached
- Dashboard data cached with TTL

### 3. Scalability
- Horizontal scaling for processing workers
- Vector database sharding for large document collections
- Load balancing for API endpoints

## Security Architecture

### 1. Authentication & Authorization
- JWT-based authentication
- Role-based access control (RBAC)
- API rate limiting

### 2. Data Protection
- Encryption at rest for sensitive documents
- Secure transmission (TLS)
- Data anonymization for logs

### 3. Input Validation
- Document type validation
- Content sanitization
- SQL injection prevention

## Testing Strategy

### 1. Unit Tests
- Individual module testing
- Mock external dependencies
- Coverage >90%

### 2. Integration Tests
- End-to-end pipeline testing
- Database integration tests
- API endpoint testing

### 3. Performance Tests
- Load testing for high document volumes
- Memory usage profiling
- Vector search performance benchmarks

## Monitoring and Observability

### 1. Metrics
- Processing throughput
- Scoring accuracy metrics
- System resource usage
- API response times

### 2. Health Checks
- Database connectivity
- Vector database status
- NLP model availability
- Storage system health

### 3. Alerting
- Processing failures
- Performance degradation
- Resource exhaustion
- Security incidents