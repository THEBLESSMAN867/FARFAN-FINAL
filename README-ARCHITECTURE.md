# Architecture Documentation - F.A.R.F.A.N 1.0

<div align="center">

[![Architecture](https://img.shields.io/badge/architecture-microservices-blue.svg)](#microservices-architecture)
[![Scalability](https://img.shields.io/badge/scalability-horizontal-green.svg)](#scalability-patterns)
[![Documentation](https://img.shields.io/badge/documentation-comprehensive-brightgreen.svg)](#component-inventory)

*Complete system inventory and architectural deep-dive with component relationships and scaling patterns*

</div>

## 🏛️ Architecture Overview

F.A.R.F.A.N implements a modern microservices architecture designed for high availability, horizontal scalability, and operational excellence. The system follows domain-driven design principles with clear separation of concerns and well-defined service boundaries.

### 🎯 Architectural Principles

- **Microservices Architecture**: Loosely coupled, independently deployable services
- **Event-Driven Communication**: Asynchronous messaging with event choreography
- **Domain-Driven Design**: Service boundaries aligned with business domains  
- **API-First Design**: RESTful APIs with OpenAPI specifications
- **Cloud-Native**: Designed for containerized deployment and auto-scaling
- **Observability**: Comprehensive monitoring, logging, and distributed tracing

## 🏗️ System Architecture Diagram

```mermaid
graph TB
    subgraph "Client Layer"
        A[Web Dashboard] --> B[API Gateway]
        A1[Python Client] --> B
        A2[CLI Tools] --> B
        A3[Mobile App] --> B
    end
    
    subgraph "API Gateway Layer"
        B --> C[Authentication Service]
        B --> D[Rate Limiting]
        B --> E[Request Routing]
    end
    
    subgraph "Core Services"
        E --> F[Document Orchestrator]
        E --> G[User Management Service]
        E --> H[Notification Service]
        
        F --> I[PDF Processing Service]
        F --> J[Adaptive Scoring Service] 
        F --> K[Recommendation Engine]
        F --> L[Quality Assessment Service]
        
        I --> I1[OCR Service]
        I --> I2[Table Extraction Service]
        I --> I3[Structure Parser Service]
        
        J --> J1[Municipal Context Service]
        J --> J2[ML Scoring Models]
        
        K --> K1[Gap Analysis Engine]
        K --> K2[Priority Scoring Engine]
    end
    
    subgraph "Data Layer"
        M[(PostgreSQL Primary)]
        N[(PostgreSQL Replica)]
        O[(Redis Cache)]
        P[(Elasticsearch)]
        Q[GCS Storage]
        R[BigQuery Analytics]
    end
    
    subgraph "Infrastructure Layer"
        S[Message Queue - Redis]
        T[Service Mesh - Istio]
        U[Container Registry]
        V[Kubernetes Cluster]
    end
    
    subgraph "Monitoring & Observability"
        W[Prometheus Metrics]
        X[Grafana Dashboards]
        Y[Jaeger Tracing]
        Z[ELK Logging Stack]
        AA[Alert Manager]
    end
    
    F --> M
    I --> Q
    J --> M
    K --> P
    
    I1 --> S
    I2 --> S
    I3 --> S
    
    V --> W
    W --> X
    W --> AA
    
    classDef service fill:#e1f5fe
    classDef data fill:#f3e5f5
    classDef infra fill:#e8f5e8
    
    class F,G,H,I,J,K,L service
    class M,N,O,P,Q,R data
    class S,T,U,V infra
```

## 📦 Component Inventory

### 🌐 Client Layer Components

| Component | Purpose | Technology | Owner | Dependencies |
|-----------|---------|------------|--------|--------------|
| **Web Dashboard** | Interactive user interface | React + TypeScript | Frontend Team | API Gateway |
| **Python Client Library** | Programmatic API access | Python 3.10+ | SDK Team | HTTP Client |
| **CLI Tools** | Command-line interface | Click + Python | DevTools Team | Python Client |
| **Mobile Application** | Mobile access interface | React Native | Mobile Team | REST APIs |

#### Web Dashboard Architecture
```mermaid
graph LR
    A[React Components] --> B[Redux Store]
    A --> C[API Client]
    B --> D[State Management]
    C --> E[HTTP Interceptors]
    E --> F[Authentication]
    E --> G[Error Handling]
    E --> H[Request Caching]
```

### 🚪 API Gateway Layer

| Component | Purpose | Technology | Scalability | Monitoring |
|-----------|---------|------------|-------------|------------|
| **API Gateway** | Request routing & aggregation | Kong/Envoy Proxy | Horizontal | Metrics + Logs |
| **Authentication Service** | JWT token management | FastAPI + OAuth2 | Horizontal | Auth metrics |
| **Rate Limiting** | Request throttling | Redis-based | Horizontal | Rate metrics |
| **Request Routing** | Service discovery | Consul/K8s Discovery | N/A | Route metrics |

#### API Gateway Configuration
```yaml
# Kong Gateway Configuration
services:
  - name: document-orchestrator
    url: http://document-orchestrator:8000
    routes:
      - name: document-processing
        paths: ["/api/v1/documents"]
    plugins:
      - name: rate-limiting
        config:
          minute: 100
          hour: 1000
      - name: jwt
        config:
          secret_is_base64: false
          key_claim_name: iss
```

### ⚙️ Core Services Architecture

#### Document Orchestrator Service

**Responsibility**: Central coordination of document processing workflows

```mermaid
graph TD
    A[HTTP Request] --> B[Request Validator]
    B --> C[Workflow Engine]
    C --> D[Task Dispatcher]
    
    D --> E[PDF Processing Queue]
    D --> F[Scoring Queue] 
    D --> G[Recommendation Queue]
    
    E --> H[OCR Service]
    E --> I[Table Extraction Service]
    E --> J[Structure Parser Service]
    
    F --> K[Adaptive Scoring Service]
    G --> L[Recommendation Engine]
    
    H --> M[Results Aggregator]
    I --> M
    J --> M
    K --> M
    L --> M
    
    M --> N[Response Builder]
    N --> O[HTTP Response]
```

**Technical Specifications:**
- **Runtime**: Python 3.10+ with async/await
- **Framework**: FastAPI with Pydantic validation
- **Concurrency**: Async workers with Celery task queue
- **Persistence**: PostgreSQL with SQLAlchemy ORM
- **Caching**: Redis for workflow state management

#### PDF Processing Service Cluster

**Service Architecture:**
```mermaid
graph LR
    A[PDF Input] --> B[Format Detector]
    
    B --> C{Document Type}
    C -->|Scanned| D[OCR Service]
    C -->|Digital| E[Text Extractor]
    
    D --> F[Text Processor]
    E --> F
    
    F --> G[Table Detector]
    G -->|Tables Found| H[Table Extraction Service]
    G -->|No Tables| I[Structure Parser]
    
    H --> I
    I --> J[Semantic Analyzer]
    J --> K[Content Validator]
    K --> L[Structured Output]
```

**OCR Service Technical Details:**
| Aspect | Specification | Implementation |
|--------|---------------|----------------|
| **Engine** | Tesseract 5.0+ | Python-tesseract wrapper |
| **Languages** | Spanish (primary), English | es_core_news_sm, en_core_web_sm |
| **Image Processing** | OpenCV pipeline | Preprocessing filters |
| **Performance** | ~2 pages/second | Parallel processing |
| **Accuracy** | >95% for clean documents | Quality metrics tracking |

#### Adaptive Scoring Service

**Machine Learning Pipeline:**
```mermaid
graph TB
    A[Document Content] --> B[Feature Extractor]
    B --> C[Municipal Context Enricher]
    C --> D[ML Model Ensemble]
    
    D --> E[Dimension Scorer DE1]
    D --> F[Dimension Scorer DE2]
    D --> G[Dimension Scorer DE3]
    D --> H[Dimension Scorer DE4]
    
    E --> I[Score Aggregator]
    F --> I
    G --> I
    H --> I
    
    I --> J[Confidence Calculator]
    J --> K[Quality Metrics]
    K --> L[Scoring Response]
```

**Model Specifications:**
- **Primary Models**: Random Forest, Gradient Boosting
- **Feature Engineering**: TF-IDF, NER, Municipal indicators
- **Training Data**: 10,000+ labeled PDT documents
- **Validation**: 5-fold cross-validation with temporal splits
- **Performance**: 0.89 F1-score on test set

#### Recommendation Engine

**Recommendation Pipeline:**
```mermaid
graph LR
    A[Scoring Results] --> B[Gap Analyzer]
    A --> C[Municipal Context]
    
    B --> D[Priority Ranker]
    C --> D
    
    D --> E[Template Matcher]
    E --> F[Recommendation Generator]
    
    F --> G[Validation Engine]
    G --> H[Personalization Layer]
    H --> I[Final Recommendations]
```

## 🗄️ Data Architecture

### Database Schema Design

```mermaid
erDiagram
    DOCUMENTS ||--o{ PROCESSING_JOBS : has
    DOCUMENTS ||--o{ SCORING_RESULTS : has
    DOCUMENTS ||--o{ RECOMMENDATIONS : has
    DOCUMENTS }o--|| MUNICIPALITIES : belongs_to
    
    PROCESSING_JOBS ||--|| WORKFLOW_STATUS : has
    PROCESSING_JOBS ||--o{ TASK_EXECUTIONS : contains
    
    SCORING_RESULTS ||--o{ DIMENSION_SCORES : has
    SCORING_RESULTS ||--|| QUALITY_METRICS : has
    
    RECOMMENDATIONS ||--o{ RECOMMENDATION_ITEMS : contains
    RECOMMENDATION_ITEMS }o--|| TEMPLATES : uses
    
    MUNICIPALITIES ||--o{ CONTEXT_INDICATORS : has
    MUNICIPALITIES ||--o{ HISTORICAL_SCORES : has
    
    DOCUMENTS {
        uuid id PK
        string gcs_uri
        string filename
        integer file_size_bytes
        string content_type
        uuid municipality_id FK
        timestamp uploaded_at
        timestamp processed_at
        string processing_status
        jsonb metadata
    }
    
    PROCESSING_JOBS {
        uuid id PK
        uuid document_id FK
        string job_type
        string status
        jsonb configuration
        timestamp started_at
        timestamp completed_at
        jsonb results
        jsonb errors
    }
    
    SCORING_RESULTS {
        uuid id PK
        uuid document_id FK
        float global_score
        float confidence_score
        jsonb dimension_scores
        jsonb quality_metrics
        string model_version
        timestamp scored_at
    }
    
    RECOMMENDATIONS {
        uuid id PK
        uuid document_id FK
        integer total_recommendations
        float priority_threshold
        jsonb summary_stats
        timestamp generated_at
    }
```

### Data Storage Strategy

#### Primary Storage (PostgreSQL)

**Configuration:**
- **Version**: PostgreSQL 14+
- **Replication**: Master-replica with synchronous replication
- **Partitioning**: Time-based partitioning for large tables
- **Backup Strategy**: Point-in-time recovery with 30-day retention
- **Performance Tuning**: Connection pooling, query optimization

**Table Partitioning Strategy:**
```sql
-- Example: Documents table partitioned by month
CREATE TABLE documents_2024_01 PARTITION OF documents
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');

CREATE TABLE documents_2024_02 PARTITION OF documents
    FOR VALUES FROM ('2024-02-01') TO ('2024-03-01');
```

#### Cache Layer (Redis)

**Usage Patterns:**
- **Session Storage**: User sessions and authentication tokens
- **Workflow State**: Processing job state and progress tracking
- **Rate Limiting**: API rate limit counters and sliding windows
- **Feature Flags**: Dynamic configuration and A/B testing

**Redis Configuration:**
```yaml
redis:
  version: 7.0+
  memory_policy: allkeys-lru
  max_memory: 8GB
  persistence: RDB + AOF
  replication: Master-replica
  clustering: Redis Cluster (6 nodes)
```

#### Document Storage (Google Cloud Storage)

**Bucket Strategy:**
```mermaid
graph LR
    A[Raw Documents] --> B[gs://farfan-documents-raw]
    C[Processed Content] --> D[gs://farfan-documents-processed] 
    E[ML Models] --> F[gs://farfan-ml-models]
    G[Analytics Data] --> H[gs://farfan-analytics]
    I[Backups] --> J[gs://farfan-backups]
```

**Storage Classes & Lifecycle:**
- **Raw Documents**: Standard storage → Nearline (30 days) → Archive (1 year)
- **Processed Content**: Standard storage → Coldline (90 days)
- **ML Models**: Standard storage (active models) + versioning
- **Backups**: Archive storage with 7-year retention

#### Analytics Store (BigQuery)

**Data Warehouse Schema:**
```mermaid
graph TB
    A[Raw Events] --> B[Staging Layer]
    B --> C[Cleansing & Validation]
    C --> D[Core Facts & Dimensions]
    
    D --> E[Document Processing Facts]
    D --> F[Scoring Performance Facts]
    D --> G[User Interaction Facts]
    
    D --> H[Municipal Dimension]
    D --> I[Document Dimension]
    D --> J[Time Dimension]
    
    E --> K[Processing Analytics]
    F --> L[Quality Analytics]
    G --> M[Usage Analytics]
```

## 🌐 Network Architecture

### Service Mesh Configuration

```mermaid
graph TB
    subgraph "Kubernetes Cluster"
        A[Ingress Controller] --> B[Istio Gateway]
        
        subgraph "Istio Service Mesh"
            B --> C[Document Orchestrator Pod]
            B --> D[PDF Processing Pod]
            B --> E[Scoring Service Pod]
            
            C <--> F[Sidecar Proxy]
            D <--> G[Sidecar Proxy]
            E <--> H[Sidecar Proxy]
            
            F <--> I[Service Discovery]
            G <--> I
            H <--> I
        end
    end
    
    subgraph "External Services"
        J[GCS Storage]
        K[BigQuery]
        L[External APIs]
    end
    
    C --> J
    E --> K
    C --> L
```

**Istio Configuration:**
```yaml
apiVersion: networking.istio.io/v1alpha3
kind: ServiceEntry
metadata:
  name: google-apis
spec:
  hosts:
  - storage.googleapis.com
  - bigquery.googleapis.com
  ports:
  - number: 443
    name: https
    protocol: HTTPS
  location: MESH_EXTERNAL
  resolution: DNS
```

### Security Architecture

#### Authentication & Authorization Flow

```mermaid
sequenceDiagram
    participant Client
    participant API_Gateway
    participant Auth_Service
    participant Core_Service
    participant Database
    
    Client->>API_Gateway: Request with JWT
    API_Gateway->>Auth_Service: Validate JWT
    Auth_Service->>Auth_Service: Verify signature & claims
    Auth_Service->>API_Gateway: Validation result
    
    alt JWT Valid
        API_Gateway->>Core_Service: Forward request + user context
        Core_Service->>Database: Query with user context
        Database->>Core_Service: Data response
        Core_Service->>API_Gateway: Service response
        API_Gateway->>Client: Final response
    else JWT Invalid
        API_Gateway->>Client: 401 Unauthorized
    end
```

#### Security Controls

| Layer | Security Control | Implementation | Monitoring |
|-------|-----------------|----------------|------------|
| **Network** | TLS 1.3 encryption | Istio + Let's Encrypt | Certificate expiry alerts |
| **API** | Rate limiting | Kong plugins | Rate limit metrics |
| **Authentication** | JWT tokens | OAuth2 + PKCE | Auth failure tracking |
| **Authorization** | RBAC policies | Custom middleware | Access audit logs |
| **Data** | Encryption at rest | GCS + PostgreSQL encryption | Compliance audits |
| **Application** | Input validation | Pydantic schemas | Validation error metrics |

## 📈 Scalability Patterns

### Horizontal Scaling Architecture

```mermaid
graph TB
    subgraph "Load Balancer Layer"
        A[Cloud Load Balancer] --> B[API Gateway Cluster]
        A --> C[API Gateway Cluster]
        A --> D[API Gateway Cluster]
    end
    
    subgraph "Application Layer"
        B --> E[Service Cluster 1]
        C --> F[Service Cluster 2] 
        D --> G[Service Cluster 3]
        
        E --> E1[Pod 1]
        E --> E2[Pod 2]
        E --> E3[Pod N]
        
        F --> F1[Pod 1]
        F --> F2[Pod 2]
        F --> F3[Pod N]
    end
    
    subgraph "Data Layer"
        H[Database Master] --> I[Read Replica 1]
        H --> J[Read Replica 2]
        
        K[Redis Cluster] --> K1[Shard 1]
        K --> K2[Shard 2]
        K --> K3[Shard N]
    end
    
    E1 --> H
    E1 --> I
    E1 --> K
```

### Auto-Scaling Configuration

**Horizontal Pod Autoscaler (HPA):**
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: document-orchestrator-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: document-orchestrator
  minReplicas: 3
  maxReplicas: 50
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
      - type: Pods
        value: 5
        periodSeconds: 60
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Pods
        value: 2
        periodSeconds: 60
```

### Performance Characteristics

| Service | Baseline Performance | Scaling Limits | Bottlenecks |
|---------|---------------------|----------------|-------------|
| **Document Orchestrator** | 100 req/s per pod | 50 pods max | Database connections |
| **PDF Processing** | 5 documents/min per pod | 20 pods max | Memory usage |
| **Scoring Service** | 200 scorings/min per pod | 30 pods max | ML model loading |
| **Recommendation Engine** | 50 recommendations/min per pod | 15 pods max | Elasticsearch queries |

## 🔍 Monitoring & Observability

### Metrics Collection Architecture

```mermaid
graph LR
    A[Application Metrics] --> B[Prometheus]
    C[Infrastructure Metrics] --> B
    D[Custom Business Metrics] --> B
    
    B --> E[Grafana Dashboards]
    B --> F[AlertManager]
    
    F --> G[Slack Notifications]
    F --> H[PagerDuty]
    F --> I[Email Alerts]
    
    J[Application Logs] --> K[Fluentd]
    L[System Logs] --> K
    
    K --> M[Elasticsearch]
    M --> N[Kibana Dashboards]
    
    O[Distributed Traces] --> P[Jaeger]
    P --> Q[Trace Analysis UI]
```

### Key Performance Indicators (KPIs)

#### System Health Metrics
- **Availability**: 99.9% uptime SLA
- **Response Time**: p95 < 200ms for API calls
- **Error Rate**: < 0.1% for all service calls
- **Throughput**: 1000+ documents processed/hour

#### Business Metrics
- **Processing Success Rate**: > 99.5%
- **Scoring Accuracy**: > 90% compared to manual scoring
- **User Satisfaction**: > 4.5/5 rating
- **Document Quality Improvement**: 15% average score increase

### Alerting Configuration

```yaml
# AlertManager Configuration
groups:
- name: farfan-system-alerts
  rules:
  - alert: HighErrorRate
    expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "High error rate detected"
      description: "Error rate is {{ $value }} errors per second"
  
  - alert: HighLatency
    expr: histogram_quantile(0.95, http_request_duration_seconds_bucket) > 0.2
    for: 2m
    labels:
      severity: warning
    annotations:
      summary: "High latency detected"
      description: "95th percentile latency is {{ $value }} seconds"
  
  - alert: DatabaseConnectionsHigh
    expr: postgresql_connections_active / postgresql_connections_max > 0.8
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Database connections running high"
```

## 🔄 Deployment Architecture

### Multi-Environment Strategy

```mermaid
graph TB
    A[Development] --> B[Staging]
    B --> C[Production]
    
    subgraph "Development Environment"
        D[Local K8s/Docker]
        E[Lightweight DBs]
        F[Mock External Services]
    end
    
    subgraph "Staging Environment"
        G[GKE Cluster]
        H[Production-like DBs]
        I[Real External Services]
    end
    
    subgraph "Production Environment"
        J[Multi-zone GKE]
        K[HA Database Cluster]
        L[Production Services]
    end
    
    A --> D
    A --> E
    A --> F
    
    B --> G
    B --> H
    B --> I
    
    C --> J
    C --> K
    C --> L
```

### Continuous Deployment Pipeline

```mermaid
graph LR
    A[Git Commit] --> B[GitHub Actions]
    B --> C[Build & Test]
    C --> D[Security Scan]
    D --> E[Build Container]
    E --> F[Push to Registry]
    F --> G{Environment}
    
    G -->|Dev| H[Deploy to Dev]
    G -->|Staging| I[Deploy to Staging]
    G -->|Production| J[Blue-Green Deploy]
    
    H --> K[Smoke Tests]
    I --> L[Integration Tests]
    J --> M[Health Checks]
    
    M --> N[Traffic Switch]
    N --> O[Monitoring]
```

## 🔗 Integration Architecture

### External System Integrations

| System | Integration Type | Protocol | Authentication | SLA |
|--------|------------------|----------|----------------|-----|
| **Google Cloud Storage** | Native SDK | HTTPS/gRPC | Service Account | 99.95% |
| **BigQuery** | Native SDK | HTTPS | Service Account | 99.9% |
| **Tesseract OCR** | Process execution | Local | N/A | N/A |
| **Municipal APIs** | REST API | HTTPS | API Key | Variable |
| **Notification Services** | Webhook/SMTP | HTTPS | OAuth2/SMTP Auth | 99% |

### API Contract Management

**OpenAPI Specification Example:**
```yaml
openapi: 3.0.3
info:
  title: F.A.R.F.A.N Document Processing API
  version: 1.2.0
  description: Comprehensive PDT document processing and analysis
paths:
  /api/v1/documents:
    post:
      summary: Process PDT document
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ProcessingRequest'
      responses:
        '200':
          description: Processing initiated successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ProcessingResponse'
        '400':
          description: Invalid request
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
```

## 📊 Capacity Planning

### Resource Requirements by Component

| Component | CPU (cores) | Memory (GB) | Storage (GB) | Network (Mbps) |
|-----------|-------------|-------------|--------------|----------------|
| **API Gateway** | 2-4 | 4-8 | 10 | 1000 |
| **Document Orchestrator** | 4-8 | 8-16 | 20 | 500 |
| **PDF Processing** | 8-16 | 16-32 | 50 | 200 |
| **Scoring Service** | 4-8 | 12-24 | 30 | 100 |
| **Database (Primary)** | 8-16 | 32-64 | 500+ | 1000 |
| **Redis Cluster** | 4-8 | 16-32 | 100 | 500 |

### Growth Projections

**Traffic Growth Model:**
- **Year 1**: 1,000 documents/day (current)
- **Year 2**: 5,000 documents/day (5x growth)
- **Year 3**: 15,000 documents/day (15x growth)
- **Peak Load**: 3x daily average during campaign seasons

**Scaling Timeline:**
```mermaid
gantt
    title Capacity Planning Timeline
    dateFormat  YYYY-MM-DD
    section Infrastructure
    Baseline deployment     :done, baseline, 2024-01-01, 2024-03-01
    5x scaling preparation  :active, scale5x, 2024-06-01, 2024-09-01
    15x scaling deployment  :scale15x, 2025-01-01, 2025-06-01
    
    section Database
    Single instance         :done, db1, 2024-01-01, 2024-06-01
    Read replicas          :active, db2, 2024-06-01, 2024-12-01
    Sharding implementation :db3, 2025-01-01, 2025-12-01
```

---

<div align="center">

**Architecture Documentation Complete** 🏛️

[🏠 Return to Main Documentation](README.md) • [⚙️ Installation Guide](README-INSTALLATION.md) • [🚀 Operations Manual](README-OPERATIONS.md)

</div>