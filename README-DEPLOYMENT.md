# Deployment Guide - F.A.R.F.A.N 1.0

<div align="center">

[![Deployment](https://img.shields.io/badge/deployment-kubernetes-blue.svg)](#kubernetes-deployment)
[![Environment](https://img.shields.io/badge/environments-dev_staging_prod-green.svg)](#multi-environment-strategy)
[![Infrastructure](https://img.shields.io/badge/infrastructure-as_code-orange.svg)](#infrastructure-as-code)

*Complete environment setup and deployment procedures for all deployment scenarios*

</div>

## 🎯 Deployment Overview

This guide provides comprehensive deployment procedures for F.A.R.F.A.N across multiple environments, from local development to production-scale Kubernetes clusters. All deployments follow Infrastructure as Code principles with automated CI/CD pipelines and comprehensive monitoring.

### 🏗️ Deployment Architecture

```mermaid
graph TB
    subgraph "Development"
        A[Local Docker] --> B[Dev Database]
        A --> C[Mock Services]
    end
    
    subgraph "Staging" 
        D[GKE Staging] --> E[Cloud SQL]
        D --> F[Real Services]
    end
    
    subgraph "Production"
        G[Multi-Zone GKE] --> H[HA Database]
        G --> I[Production Services]
        G --> J[CDN & Load Balancer]
    end
    
    K[CI/CD Pipeline] --> A
    K --> D
    K --> G
    
    L[Infrastructure as Code] --> D
    L --> G
    
    style G fill:#e8f5e8
    style K fill:#e3f2fd
    style L fill:#fff3e0
```

## 🏢 Multi-Environment Strategy

### Environment Specifications

| Environment | Purpose | Infrastructure | Scaling | Monitoring |
|-------------|---------|---------------|---------|------------|
| **Development** | Local development | Docker Compose | Single instance | Basic logging |
| **Staging** | Integration testing | GKE (3 nodes) | Auto-scaling 1-5 pods | Full monitoring |
| **Production** | Live system | GKE (9+ nodes) | Auto-scaling 3-50 pods | Comprehensive monitoring |

### Environment Configuration Matrix

```yaml
environments:
  development:
    replicas: 1
    resources:
      cpu: "100m"
      memory: "256Mi"
    database: sqlite
    cache: redis-single
    storage: local
    
  staging:
    replicas: 2
    resources:
      cpu: "500m" 
      memory: "1Gi"
    database: cloud-sql
    cache: redis-cluster
    storage: gcs
    
  production:
    replicas: 3
    resources:
      cpu: "1000m"
      memory: "2Gi"
    database: cloud-sql-ha
    cache: redis-cluster-ha
    storage: gcs-multi-region
```

## 🐳 Docker Deployment

### Development Environment

#### Quick Start with Docker Compose

```bash
# Clone repository
git clone https://github.com/your-org/farfan-engine.git
cd farfan-engine

# Start all services
docker-compose up -d

# Verify deployment
curl http://localhost:8000/health
```

#### Docker Compose Configuration

```yaml
# docker-compose.yml
version: '3.8'

services:
  farfan-api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/farfan
      - REDIS_URL=redis://redis:6379/0
      - ENVIRONMENT=development
    depends_on:
      - db
      - redis
    volumes:
      - ./config:/app/config
      - ./logs:/app/logs
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  db:
    image: postgres:14
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
      - POSTGRES_DB=farfan
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./scripts/init-db.sql:/docker-entrypoint-initdb.d/init.sql

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf
      - ./nginx/ssl:/etc/nginx/ssl
    depends_on:
      - farfan-api

volumes:
  postgres_data:
  redis_data:
```

### Production Docker Configuration

#### Multi-stage Dockerfile

```dockerfile
# Multi-stage Dockerfile for production
FROM python:3.10-slim as base

# Install system dependencies
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-spa \
    tesseract-ocr-eng \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for layer caching
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-production.txt

# Development stage
FROM base as development
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# Production stage
FROM base as production
# Create non-root user
RUN groupadd -r farfan && useradd -r -g farfan farfan

# Copy application code
COPY --chown=farfan:farfan . .

# Download spacy models
RUN python -m spacy download es_core_news_sm
RUN python -m spacy download en_core_web_sm

# Switch to non-root user
USER farfan

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

CMD ["gunicorn", "main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000", "--access-logfile", "-", "--error-logfile", "-"]
```

## ☸️ Kubernetes Deployment

### Cluster Setup

#### GKE Cluster Creation

```bash
#!/bin/bash
# create-gke-cluster.sh

CLUSTER_NAME="farfan-production"
ZONE="us-central1-a"
PROJECT_ID="your-project-id"

# Create GKE cluster with auto-scaling
gcloud container clusters create $CLUSTER_NAME \
    --project=$PROJECT_ID \
    --zone=$ZONE \
    --num-nodes=3 \
    --enable-autoscaling \
    --min-nodes=1 \
    --max-nodes=10 \
    --node-locations=us-central1-a,us-central1-b,us-central1-c \
    --machine-type=e2-standard-4 \
    --disk-size=50GB \
    --disk-type=pd-ssd \
    --enable-autorepair \
    --enable-autoupgrade \
    --enable-network-policy \
    --addons=HorizontalPodAutoscaling,HttpLoadBalancing,NetworkPolicy \
    --enable-ip-alias \
    --enable-stackdriver-kubernetes

# Get cluster credentials
gcloud container clusters get-credentials $CLUSTER_NAME \
    --zone=$ZONE \
    --project=$PROJECT_ID

# Create namespaces
kubectl create namespace farfan-production
kubectl create namespace farfan-staging
kubectl create namespace monitoring

# Install Istio service mesh
curl -L https://istio.io/downloadIstio | sh -
istioctl install --set values.defaultRevision=default
kubectl label namespace farfan-production istio-injection=enabled
```

### Kubernetes Manifests

#### Deployment Configuration

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: farfan-api
  namespace: farfan-production
  labels:
    app: farfan-api
    version: v1.2.0
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: farfan-api
  template:
    metadata:
      labels:
        app: farfan-api
        version: v1.2.0
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/path: "/metrics"
        prometheus.io/port: "8000"
    spec:
      serviceAccountName: farfan-api
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
      containers:
      - name: farfan-api
        image: gcr.io/your-project/farfan-api:v1.2.0
        ports:
        - containerPort: 8000
          name: http
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: farfan-secrets
              key: database-url
        - name: REDIS_URL
          valueFrom:
            configMapKeyRef:
              name: farfan-config
              key: redis-url
        - name: ENVIRONMENT
          value: "production"
        resources:
          requests:
            cpu: "500m"
            memory: "1Gi"
          limits:
            cpu: "2000m"
            memory: "4Gi"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 2
        volumeMounts:
        - name: config
          mountPath: /app/config
          readOnly: true
        - name: logs
          mountPath: /app/logs
      volumes:
      - name: config
        configMap:
          name: farfan-config
      - name: logs
        emptyDir: {}
      imagePullSecrets:
      - name: gcr-json-key
---
apiVersion: v1
kind: Service
metadata:
  name: farfan-api-service
  namespace: farfan-production
  labels:
    app: farfan-api
spec:
  selector:
    app: farfan-api
  ports:
  - name: http
    port: 80
    targetPort: 8000
  type: ClusterIP
```

#### Horizontal Pod Autoscaler

```yaml
# k8s/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: farfan-api-hpa
  namespace: farfan-production
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: farfan-api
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
      - type: Percent
        value: 25
        periodSeconds: 60
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Pods
        value: 2
        periodSeconds: 60
```

#### Configuration Management

```yaml
# k8s/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: farfan-config
  namespace: farfan-production
data:
  redis-url: "redis://farfan-redis-service:6379/0"
  log-level: "INFO"
  max-workers: "50"
  processing-timeout: "300"
  
---
apiVersion: v1
kind: Secret
metadata:
  name: farfan-secrets
  namespace: farfan-production
type: Opaque
data:
  database-url: <base64-encoded-database-url>
  jwt-secret: <base64-encoded-jwt-secret>
  gcp-service-account: <base64-encoded-service-account-json>
```

### Ingress Configuration

```yaml
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: farfan-ingress
  namespace: farfan-production
  annotations:
    kubernetes.io/ingress.class: "nginx"
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/rate-limit: "100"
    nginx.ingress.kubernetes.io/rate-limit-window: "1m"
spec:
  tls:
  - hosts:
    - api.farfan.gov.co
    secretName: farfan-tls-secret
  rules:
  - host: api.farfan.gov.co
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: farfan-api-service
            port:
              number: 80
```

## 🛠️ Infrastructure as Code

### Terraform Configuration

#### Provider Configuration

```hcl
# terraform/main.tf
terraform {
  required_version = ">= 1.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 4.0"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.0"
    }
  }
  
  backend "gcs" {
    bucket = "farfan-terraform-state"
    prefix = "production"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

provider "kubernetes" {
  host                   = "https://${google_container_cluster.primary.endpoint}"
  token                  = data.google_client_config.default.access_token
  cluster_ca_certificate = base64decode(google_container_cluster.primary.master_auth.0.cluster_ca_certificate)
}
```

#### GKE Cluster Configuration

```hcl
# terraform/gke.tf
resource "google_container_cluster" "primary" {
  name     = "${var.cluster_name}-${var.environment}"
  location = var.region

  # Regional cluster with multiple zones
  node_locations = var.node_zones

  # Remove default node pool
  remove_default_node_pool = true
  initial_node_count       = 1

  # Network configuration
  network    = google_compute_network.vpc.name
  subnetwork = google_compute_subnetwork.subnet.name

  # IP allocation policy for VPC-native cluster
  ip_allocation_policy {
    cluster_secondary_range_name  = "k8s-pod-range"
    services_secondary_range_name = "k8s-service-range"
  }

  # Enable various addons
  addons_config {
    http_load_balancing {
      disabled = false
    }
    horizontal_pod_autoscaling {
      disabled = false
    }
    network_policy_config {
      disabled = false
    }
  }

  # Enable network policy
  network_policy {
    enabled = true
  }

  # Workload Identity
  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }

  # Master authentication
  master_auth {
    client_certificate_config {
      issue_client_certificate = false
    }
  }
}

resource "google_container_node_pool" "primary_nodes" {
  name       = "${google_container_cluster.primary.name}-node-pool"
  location   = var.region
  cluster    = google_container_cluster.primary.name
  node_count = var.node_count_per_zone

  # Auto scaling
  autoscaling {
    min_node_count = var.min_node_count
    max_node_count = var.max_node_count
  }

  # Node configuration
  node_config {
    preemptible  = var.use_preemptible_nodes
    machine_type = var.node_machine_type

    # Google service account
    service_account = google_service_account.kubernetes.email
    oauth_scopes = [
      "https://www.googleapis.com/auth/logging.write",
      "https://www.googleapis.com/auth/monitoring",
      "https://www.googleapis.com/auth/devstorage.read_only"
    ]

    # Workload Identity
    workload_metadata_config {
      mode = "GKE_METADATA"
    }

    # Disk configuration
    disk_size_gb = var.node_disk_size
    disk_type    = "pd-ssd"

    # Metadata
    metadata = {
      disable-legacy-endpoints = "true"
    }

    # Tags for network policies
    tags = ["gke-node", "${var.cluster_name}-node"]
  }

  # Node management
  management {
    auto_repair  = true
    auto_upgrade = true
  }

  # Update strategy
  upgrade_settings {
    max_surge       = 1
    max_unavailable = 0
  }
}
```

#### Database Configuration

```hcl
# terraform/database.tf
resource "google_sql_database_instance" "main" {
  name             = "${var.project_name}-${var.environment}"
  database_version = "POSTGRES_14"
  region          = var.region

  settings {
    tier              = var.db_tier
    availability_type = var.environment == "production" ? "REGIONAL" : "ZONAL"
    disk_type         = "PD_SSD"
    disk_size         = var.db_disk_size
    disk_autoresize   = true

    backup_configuration {
      enabled                        = true
      start_time                     = "02:00"
      location                       = var.region
      point_in_time_recovery_enabled = true
      transaction_log_retention_days = 7
      backup_retention_settings {
        retained_backups = 30
      }
    }

    ip_configuration {
      ipv4_enabled    = true
      private_network = google_compute_network.vpc.id
      authorized_networks {
        name  = "gke-cluster"
        value = google_container_cluster.primary.cluster_ipv4_cidr
      }
    }

    database_flags {
      name  = "log_checkpoints"
      value = "on"
    }

    database_flags {
      name  = "log_connections"
      value = "on"
    }

    database_flags {
      name  = "log_disconnections"
      value = "on"
    }

    maintenance_window {
      day          = 7
      hour         = 2
      update_track = "stable"
    }
  }

  deletion_protection = var.environment == "production" ? true : false
}

resource "google_sql_database" "database" {
  name     = var.database_name
  instance = google_sql_database_instance.main.name
}

resource "google_sql_user" "users" {
  name     = var.database_user
  instance = google_sql_database_instance.main.name
  password = var.database_password
}
```

### Deployment Pipeline

#### GitHub Actions Workflow

```yaml
# .github/workflows/deploy.yml
name: Deploy to Production

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

env:
  PROJECT_ID: ${{ secrets.GCP_PROJECT_ID }}
  GKE_CLUSTER: farfan-production
  GKE_ZONE: us-central1-a
  DEPLOYMENT_NAME: farfan-api
  IMAGE: farfan-api

jobs:
  setup-build-publish-deploy:
    name: Setup, Build, Publish, and Deploy
    runs-on: ubuntu-latest
    environment: production

    steps:
    - name: Checkout
      uses: actions/checkout@v3

    - id: 'auth'
      name: 'Authenticate to Google Cloud'
      uses: 'google-github-actions/auth@v1'
      with:
        credentials_json: '${{ secrets.GCP_SA_KEY }}'

    - name: 'Set up Cloud SDK'
      uses: 'google-github-actions/setup-gcloud@v1'

    - name: 'Configure Docker to use gcloud as a credential helper'
      run: |
        gcloud auth configure-docker

    - name: Build Docker image
      run: |
        docker build -t gcr.io/$PROJECT_ID/$IMAGE:$GITHUB_SHA .

    - name: Run tests
      run: |
        docker run --rm gcr.io/$PROJECT_ID/$IMAGE:$GITHUB_SHA python -m pytest

    - name: Push Docker image
      run: |
        docker push gcr.io/$PROJECT_ID/$IMAGE:$GITHUB_SHA

    - name: Get GKE credentials
      run: |
        gcloud container clusters get-credentials "$GKE_CLUSTER" --zone "$GKE_ZONE"

    - name: Deploy to GKE
      run: |
        kubectl set image deployment/$DEPLOYMENT_NAME \
          $DEPLOYMENT_NAME=gcr.io/$PROJECT_ID/$IMAGE:$GITHUB_SHA \
          --namespace=farfan-production
        kubectl rollout status deployment/$DEPLOYMENT_NAME --namespace=farfan-production

    - name: Verify deployment
      run: |
        kubectl get services -o wide --namespace=farfan-production
```

## 📊 Monitoring Deployment

### Prometheus Configuration

```yaml
# monitoring/prometheus.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-config
  namespace: monitoring
data:
  prometheus.yml: |
    global:
      scrape_interval: 15s
      evaluation_interval: 15s

    rule_files:
      - "/etc/prometheus/rules/*.yml"

    scrape_configs:
      - job_name: 'kubernetes-apiservers'
        kubernetes_sd_configs:
        - role: endpoints
        scheme: https
        tls_config:
          ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
        bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
        relabel_configs:
        - source_labels: [__meta_kubernetes_namespace, __meta_kubernetes_service_name, __meta_kubernetes_endpoint_port_name]
          action: keep
          regex: default;kubernetes;https

      - job_name: 'farfan-api'
        kubernetes_sd_configs:
        - role: endpoints
          namespaces:
            names:
            - farfan-production
        relabel_configs:
        - source_labels: [__meta_kubernetes_service_annotation_prometheus_io_scrape]
          action: keep
          regex: true
        - source_labels: [__meta_kubernetes_service_annotation_prometheus_io_path]
          action: replace
          target_label: __metrics_path__
          regex: (.+)

    alerting:
      alertmanagers:
      - static_configs:
        - targets:
          - alertmanager:9093
```

### Grafana Dashboard

```yaml
# monitoring/grafana-dashboard.json
{
  "dashboard": {
    "title": "F.A.R.F.A.N Production Dashboard",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "legendFormat": "{{method}} {{status}}"
          }
        ]
      },
      {
        "title": "Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, http_request_duration_seconds_bucket)",
            "legendFormat": "95th percentile"
          }
        ]
      },
      {
        "title": "Error Rate",
        "type": "stat",
        "targets": [
          {
            "expr": "rate(http_requests_total{status=~\"5..\"}[5m]) / rate(http_requests_total[5m])",
            "legendFormat": "Error Rate"
          }
        ]
      }
    ]
  }
}
```

## 🔒 Security Configuration

### Network Policies

```yaml
# k8s/network-policy.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: farfan-api-network-policy
  namespace: farfan-production
spec:
  podSelector:
    matchLabels:
      app: farfan-api
  policyTypes:
  - Ingress
  - Egress
  
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
    ports:
    - protocol: TCP
      port: 8000
  
  egress:
  - to: []
    ports:
    - protocol: TCP
      port: 5432  # PostgreSQL
    - protocol: TCP
      port: 6379  # Redis
    - protocol: TCP
      port: 443   # HTTPS
    - protocol: TCP
      port: 53    # DNS
    - protocol: UDP
      port: 53    # DNS
```

### RBAC Configuration

```yaml
# k8s/rbac.yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: farfan-api
  namespace: farfan-production
  annotations:
    iam.gke.io/gcp-service-account: farfan-api@your-project.iam.gserviceaccount.com

---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  namespace: farfan-production
  name: farfan-api-role
rules:
- apiGroups: [""]
  resources: ["configmaps", "secrets"]
  verbs: ["get", "list"]

---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: farfan-api-rolebinding
  namespace: farfan-production
subjects:
- kind: ServiceAccount
  name: farfan-api
  namespace: farfan-production
roleRef:
  kind: Role
  name: farfan-api-role
  apiGroup: rbac.authorization.k8s.io
```

## 🔄 Deployment Strategies

### Blue-Green Deployment

```bash
#!/bin/bash
# blue-green-deploy.sh

CURRENT_ENV=$(kubectl get service farfan-api-service -o jsonpath='{.spec.selector.version}')
NEW_ENV="green"

if [ "$CURRENT_ENV" = "green" ]; then
    NEW_ENV="blue"
fi

echo "Current environment: $CURRENT_ENV"
echo "Deploying to: $NEW_ENV"

# Deploy new version
kubectl set image deployment/farfan-api-$NEW_ENV \
    farfan-api=gcr.io/$PROJECT_ID/farfan-api:$NEW_VERSION

# Wait for rollout
kubectl rollout status deployment/farfan-api-$NEW_ENV

# Run smoke tests
./smoke-tests.sh $NEW_ENV

if [ $? -eq 0 ]; then
    echo "Smoke tests passed, switching traffic"
    
    # Switch service to new environment
    kubectl patch service farfan-api-service \
        -p '{"spec":{"selector":{"version":"'$NEW_ENV'"}}}'
    
    echo "Traffic switched to $NEW_ENV"
    
    # Scale down old environment
    kubectl scale deployment farfan-api-$CURRENT_ENV --replicas=0
else
    echo "Smoke tests failed, rolling back"
    kubectl scale deployment farfan-api-$NEW_ENV --replicas=0
    exit 1
fi
```

### Canary Deployment

```yaml
# k8s/canary-deployment.yaml
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata:
  name: farfan-api-rollout
  namespace: farfan-production
spec:
  replicas: 10
  strategy:
    canary:
      steps:
      - setWeight: 10
      - pause: {duration: 2m}
      - setWeight: 20
      - pause: {duration: 5m}
      - setWeight: 50
      - pause: {duration: 10m}
      analysis:
        templates:
        - templateName: success-rate
        args:
        - name: service-name
          value: farfan-api-service
      trafficRouting:
        istio:
          virtualService:
            name: farfan-api-vs
          destinationRule:
            name: farfan-api-dr
            canarySubsetName: canary
            stableSubsetName: stable
  selector:
    matchLabels:
      app: farfan-api
  template:
    metadata:
      labels:
        app: farfan-api
    spec:
      containers:
      - name: farfan-api
        image: gcr.io/your-project/farfan-api:stable
```

---

<div align="center">

**Deployment Guide Complete** 🚀

[🏠 Return to Main Documentation](README.md) • [🏛️ Architecture Guide](README-ARCHITECTURE.md) • [🔧 Troubleshooting Guide](README-TROUBLESHOOTING.md)

</div>