# Deployment and Configuration Manual

## Overview

This manual provides comprehensive guidance for deploying the NLP Engine system on Google Cloud Platform, managing configurations, and maintaining the production environment.

## Google Cloud Platform Setup

### 1. Project Initialization

```bash
# Create new GCP project
gcloud projects create nlp-engine-prod --name="NLP Engine Production"
gcloud config set project nlp-engine-prod

# Enable required APIs
gcloud services enable compute.googleapis.com
gcloud services enable container.googleapis.com
gcloud services enable cloudsql.googleapis.com
gcloud services enable storage.googleapis.com
gcloud services enable secretmanager.googleapis.com
gcloud services enable aiplatform.googleapis.com
```

### 2. Infrastructure Components

#### Google Kubernetes Engine (GKE) Cluster
```bash
# Create GKE cluster
gcloud container clusters create nlp-engine-cluster \
    --zone=us-central1-a \
    --machine-type=n1-standard-4 \
    --num-nodes=3 \
    --enable-autoscaling \
    --min-nodes=1 \
    --max-nodes=10 \
    --enable-autorepair \
    --enable-autoupgrade

# Get cluster credentials
gcloud container clusters get-credentials nlp-engine-cluster --zone=us-central1-a
```

#### Cloud SQL Database
```bash
# Create PostgreSQL instance
gcloud sql instances create nlp-engine-db \
    --database-version=POSTGRES_13 \
    --tier=db-custom-2-7680 \
    --region=us-central1 \
    --storage-size=100GB \
    --storage-type=SSD \
    --backup-start-time=03:00

# Create database and user
gcloud sql databases create nlp_engine_prod --instance=nlp-engine-db
gcloud sql users create nlp_user --instance=nlp-engine-db --password=SECURE_PASSWORD
```

#### Cloud Storage Buckets
```bash
# Document storage bucket
gsutil mb -p nlp-engine-prod -c STANDARD -l us-central1 gs://nlp-engine-documents

# Model artifacts bucket
gsutil mb -p nlp-engine-prod -c STANDARD -l us-central1 gs://nlp-engine-models

# Static assets bucket
gsutil mb -p nlp-engine-prod -c STANDARD -l us-central1 gs://nlp-engine-assets
```

#### Vector Database (Pinecone)
```bash
# Set up Pinecone index (via Pinecone console or API)
# Index configuration:
# - Dimension: 768 (for sentence-transformers)
# - Metric: cosine
# - Pod type: p1.x1 (starter)
```

### 3. Service Accounts and IAM

```bash
# Create service account for the application
gcloud iam service-accounts create nlp-engine-service \
    --description="NLP Engine application service account" \
    --display-name="NLP Engine Service"

# Grant necessary permissions
gcloud projects add-iam-policy-binding nlp-engine-prod \
    --member="serviceAccount:nlp-engine-service@nlp-engine-prod.iam.gserviceaccount.com" \
    --role="roles/cloudsql.client"

gcloud projects add-iam-policy-binding nlp-engine-prod \
    --member="serviceAccount:nlp-engine-service@nlp-engine-prod.iam.gserviceaccount.com" \
    --role="roles/storage.objectAdmin"

# Create service account key
gcloud iam service-accounts keys create service-account-key.json \
    --iam-account=nlp-engine-service@nlp-engine-prod.iam.gserviceaccount.com
```

## Environment Variables Configuration

### 1. Production Environment Variables

Create a `.env.production` file with the following variables:

```bash
# Application Settings
APP_ENV=production
DEBUG=false
LOG_LEVEL=info
SECRET_KEY=your-super-secret-key-here

# Database Configuration
DATABASE_URL=postgresql://nlp_user:PASSWORD@/nlp_engine_prod?host=/cloudsql/nlp-engine-prod:us-central1:nlp-engine-db
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=30

# Google Cloud Storage
GCS_BUCKET_DOCUMENTS=nlp-engine-documents
GCS_BUCKET_MODELS=nlp-engine-models
GCS_BUCKET_ASSETS=nlp-engine-assets
GOOGLE_APPLICATION_CREDENTIALS=/app/credentials/service-account-key.json

# Vector Database (Pinecone)
PINECONE_API_KEY=your-pinecone-api-key
PINECONE_ENVIRONMENT=us-west1-gcp
PINECONE_INDEX_NAME=nlp-engine-vectors

# NLP Model Configuration
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
NLP_MODEL_CACHE_DIR=/app/models
MAX_SEQUENCE_LENGTH=512

# Processing Configuration
MAX_DOCUMENT_SIZE_MB=50
BATCH_SIZE=32
MAX_CONCURRENT_JOBS=5
PROCESSING_TIMEOUT_MINUTES=30

# Scoring Configuration
DECALOGO_THRESHOLD=0.7
SCORING_WEIGHTS_JSON={"quality":0.3,"feasibility":0.2,"impact":0.3,"alignment":0.2}

# Cache Configuration
REDIS_URL=redis://redis-service:6379/0
CACHE_TTL_SECONDS=3600

# Security
JWT_SECRET_KEY=your-jwt-secret-key
JWT_EXPIRATION_HOURS=24
RATE_LIMIT_PER_MINUTE=100

# Monitoring
SENTRY_DSN=your-sentry-dsn
GOOGLE_CLOUD_PROJECT_ID=nlp-engine-prod
```

### 2. Development Environment Variables

Create a `.env.development` file:

```bash
# Application Settings
APP_ENV=development
DEBUG=true
LOG_LEVEL=debug

# Local Database
DATABASE_URL=postgresql://nlp_user:password@localhost:5432/nlp_engine_dev

# Local Storage
DOCUMENTS_PATH=/app/storage/documents
MODELS_PATH=/app/storage/models

# Vector Database (Local/Test)
PINECONE_API_KEY=test-key
PINECONE_ENVIRONMENT=test
PINECONE_INDEX_NAME=nlp-engine-test

# Reduced limits for development
MAX_DOCUMENT_SIZE_MB=10
BATCH_SIZE=8
MAX_CONCURRENT_JOBS=2
```

### 3. Environment Variable Management with Secret Manager

```bash
# Store sensitive variables in Secret Manager
echo -n "your-database-password" | gcloud secrets create db-password --data-file=-
echo -n "your-pinecone-api-key" | gcloud secrets create pinecone-api-key --data-file=-
echo -n "your-jwt-secret" | gcloud secrets create jwt-secret --data-file=-

# Grant service account access to secrets
gcloud secrets add-iam-policy-binding db-password \
    --member="serviceAccount:nlp-engine-service@nlp-engine-prod.iam.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"
```

## Dependency Management

### 1. Docker Configuration

**Dockerfile:**
```dockerfile
FROM python:3.9-slim

# System dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt /app/
WORKDIR /app
RUN pip install --no-cache-dir -r requirements.txt

# Download NLP models
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Application code
COPY . /app/
RUN pip install -e .

# Create non-root user
RUN useradd --create-home --shell /bin/bash nlp_user
USER nlp_user

EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "nlp_engine.api:app"]
```

**requirements.txt:**
```
# Core Framework
fastapi==0.104.1
uvicorn[standard]==0.24.0
gunicorn==21.2.0

# Database
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
alembic==1.12.1

# NLP and ML
sentence-transformers==2.2.2
spacy==3.7.2
transformers==4.35.2
torch==2.1.1
scikit-learn==1.3.2

# Vector Database
pinecone-client==2.2.4

# Google Cloud
google-cloud-storage==2.10.0
google-cloud-secret-manager==2.16.4

# Document Processing
PyPDF2==3.0.1
python-docx==0.8.11
python-multipart==0.0.6

# Caching and Queue
redis==5.0.1
celery==5.3.4

# Monitoring and Logging
sentry-sdk[fastapi]==1.38.0
structlog==23.2.0

# Utilities
pydantic==2.5.0
python-dotenv==1.0.0
pandas==2.1.3
```

### 2. Kubernetes Deployment Configuration

**deployment.yaml:**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nlp-engine-api
  labels:
    app: nlp-engine-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: nlp-engine-api
  template:
    metadata:
      labels:
        app: nlp-engine-api
    spec:
      serviceAccountName: nlp-engine-service
      containers:
      - name: nlp-engine-api
        image: gcr.io/nlp-engine-prod/nlp-engine:latest
        ports:
        - containerPort: 8000
        env:
        - name: APP_ENV
          value: "production"
        - name: DATABASE_PASSWORD
          valueFrom:
            secretKeyRef:
              name: db-password
              key: password
        - name: PINECONE_API_KEY
          valueFrom:
            secretKeyRef:
              name: pinecone-api-key
              key: api-key
        volumeMounts:
        - name: service-account-key
          mountPath: /app/credentials
          readOnly: true
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
      volumes:
      - name: service-account-key
        secret:
          secretName: service-account-key
```

## CI/CD Pipeline Usage

### 1. GitHub Actions Workflow

**.github/workflows/deploy.yml:**
```yaml
name: Build and Deploy

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

env:
  PROJECT_ID: nlp-engine-prod
  GKE_CLUSTER: nlp-engine-cluster
  GKE_ZONE: us-central1-a
  IMAGE: nlp-engine

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install -r requirements-dev.txt
    
    - name: Run tests
      run: |
        pytest tests/ --cov=nlp_engine --cov-report=xml
    
    - name: Run linting
      run: |
        flake8 nlp_engine/
        black --check nlp_engine/
        isort --check nlp_engine/

  build-and-deploy:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Cloud SDK
      uses: google-github-actions/setup-gcloud@v1
      with:
        service_account_key: ${{ secrets.GCP_SA_KEY }}
        project_id: ${{ env.PROJECT_ID }}
        export_default_credentials: true
    
    - name: Configure Docker
      run: gcloud auth configure-docker
    
    - name: Build Docker image
      run: |
        docker build -t gcr.io/$PROJECT_ID/$IMAGE:$GITHUB_SHA .
    
    - name: Push Docker image
      run: |
        docker push gcr.io/$PROJECT_ID/$IMAGE:$GITHUB_SHA
    
    - name: Get GKE credentials
      run: |
        gcloud container clusters get-credentials $GKE_CLUSTER --zone $GKE_ZONE
    
    - name: Deploy to GKE
      run: |
        kubectl set image deployment/nlp-engine-api nlp-engine-api=gcr.io/$PROJECT_ID/$IMAGE:$GITHUB_SHA
        kubectl rollout status deployment/nlp-engine-api
```

### 2. Database Migrations

**Migration Script:**
```bash
#!/bin/bash
# migrate.sh

set -e

echo "Running database migrations..."

# Connect to Cloud SQL via proxy
gcloud sql instances describe nlp-engine-db --format="value(connectionName)"
CONNECTION_NAME=$(gcloud sql instances describe nlp-engine-db --format="value(connectionName)")

# Start Cloud SQL Proxy
cloud_sql_proxy -instances=$CONNECTION_NAME=tcp:5432 &
PROXY_PID=$!

# Wait for proxy to start
sleep 5

# Run migrations
alembic upgrade head

# Stop proxy
kill $PROXY_PID

echo "Database migrations completed successfully!"
```

## Troubleshooting Common Issues

### 1. Database Connection Issues

**Problem**: Application cannot connect to Cloud SQL
```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Solutions**:
```bash
# Check Cloud SQL instance status
gcloud sql instances describe nlp-engine-db

# Verify service account permissions
gcloud projects get-iam-policy nlp-engine-prod

# Test connection using Cloud SQL Proxy
cloud_sql_proxy -instances=nlp-engine-prod:us-central1:nlp-engine-db=tcp:5432
psql "host=127.0.0.1 port=5432 sslmode=disable dbname=nlp_engine_prod user=nlp_user"
```

### 2. Vector Database Connection Issues

**Problem**: Pinecone connection timeouts
```
PineconeException: Request timeout
```

**Solutions**:
```bash
# Check Pinecone API status
curl -H "Api-Key: YOUR_API_KEY" https://controller.YOUR_ENVIRONMENT.pinecone.io/actions/whoami

# Verify index exists
curl -H "Api-Key: YOUR_API_KEY" https://controller.YOUR_ENVIRONMENT.pinecone.io/databases

# Test index operations
python -c "
import pinecone
pinecone.init(api_key='YOUR_KEY', environment='YOUR_ENV')
index = pinecone.Index('nlp-engine-vectors')
print(index.describe_index_stats())
"
```

### 3. Memory and Resource Issues

**Problem**: Out of memory errors during processing
```
MemoryError: Unable to allocate array
```

**Solutions**:
```yaml
# Increase Kubernetes resource limits
resources:
  requests:
    memory: "2Gi"
    cpu: "1000m"
  limits:
    memory: "4Gi"
    cpu: "2000m"

# Enable node auto-scaling
gcloud container clusters update nlp-engine-cluster \
    --enable-autoscaling \
    --min-nodes=1 \
    --max-nodes=20
```

### 4. Document Processing Failures

**Problem**: PDF parsing errors
```
PdfReadError: EOF marker not found
```

**Solutions**:
```python
# Add error handling in document_parser.py
try:
    with open(file_path, 'rb') as file:
        pdf_reader = PyPDF2.PdfReader(file)
        # ... processing logic
except PyPDF2.errors.PdfReadError:
    # Fallback to alternative parser
    return extract_with_pdfplumber(file_path)
```

### 5. Model Loading Issues

**Problem**: NLP model download failures
```
OSError: Can't load tokenizer from 'sentence-transformers/all-MiniLM-L6-v2'
```

**Solutions**:
```bash
# Pre-download models during container build
RUN python -c "
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-MiniLM-L6-v2')
model.save('/app/models/sentence-transformer')
"

# Use local model path in production
EMBEDDING_MODEL_PATH=/app/models/sentence-transformer
```

### 6. Performance Optimization

**Monitoring Commands**:
```bash
# Check pod resource usage
kubectl top pods -l app=nlp-engine-api

# Monitor database performance
gcloud sql instances describe nlp-engine-db --format="table(state,databaseVersion,settings.tier)"

# Check Cloud Storage metrics
gcloud logging read "resource.type=gcs_bucket" --limit=50
```

**Scaling Solutions**:
```bash
# Horizontal pod autoscaler
kubectl autoscale deployment nlp-engine-api --cpu-percent=70 --min=3 --max=20

# Vertical pod autoscaler (if needed)
kubectl apply -f vpa-config.yaml
```

### 7. Security Troubleshooting

**Problem**: Unauthorized API access
```
HTTP 401: Unauthorized
```

**Solutions**:
```bash
# Verify JWT token format
python -c "
import jwt
token = 'YOUR_TOKEN'
decoded = jwt.decode(token, options={'verify_signature': False})
print(decoded)
"

# Check service account permissions
gcloud iam service-accounts get-iam-policy nlp-engine-service@nlp-engine-prod.iam.gserviceaccount.com

# Rotate secrets
gcloud secrets versions add jwt-secret --data-file=new-secret.txt
```

## Monitoring and Alerting Setup

### 1. Health Check Endpoints

```python
@app.get("/health")
async def health_check():
    """Basic health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow()}

@app.get("/ready")
async def readiness_check():
    """Readiness check with dependency verification"""
    checks = {
        "database": await check_database_connection(),
        "vector_db": await check_pinecone_connection(),
        "storage": await check_gcs_access()
    }
    
    if all(checks.values()):
        return {"status": "ready", "checks": checks}
    else:
        raise HTTPException(status_code=503, detail={"status": "not ready", "checks": checks})
```

### 2. Logging Configuration

```yaml
# Fluent Bit configuration for log forwarding
apiVersion: v1
kind: ConfigMap
metadata:
  name: fluent-bit-config
data:
  fluent-bit.conf: |
    [SERVICE]
        Flush         1
        Log_Level     info
        Daemon        off
        Parsers_File  parsers.conf

    [INPUT]
        Name              tail
        Path              /var/log/containers/*nlp-engine*.log
        Parser            docker
        Tag               nlp.engine.*
        Refresh_Interval  5

    [OUTPUT]
        Name  stackdriver
        Match *
        google_service_credentials /var/secrets/google/service-account-key.json
        resource k8s_container
        k8s_cluster_name nlp-engine-cluster
        k8s_cluster_location us-central1-a
```

### 3. Alerting Rules

```yaml
# Prometheus alerting rules
groups:
- name: nlp-engine-alerts
  rules:
  - alert: HighErrorRate
    expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
    for: 2m
    labels:
      severity: warning
    annotations:
      summary: High error rate detected
      description: Error rate is {{ $value }} requests per second

  - alert: DatabaseConnectionFailure
    expr: up{job="nlp-engine-db"} == 0
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: Database connection failed
      description: Unable to connect to the database
```