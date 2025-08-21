# Google Cloud NLP Policy Analysis Infrastructure

This Terraform configuration deploys a comprehensive Google Cloud Platform infrastructure for document processing and NLP analysis, specifically designed for policy document analysis and institutional capacity assessment.

## Architecture Overview

The infrastructure includes:

- **Storage Layer**: Cloud Storage buckets with lifecycle policies for document ingestion, processing, and archival
- **Database Layer**: Cloud SQL (PostgreSQL) for metadata and Firestore for real-time processing state
- **Analytics Layer**: BigQuery for data warehousing and advanced analytics
- **ML/AI Layer**: Vertex AI endpoints, feature store, and model registry for NLP processing
- **Compute Layer**: GKE cluster and Cloud Run services for scalable processing
- **Security Layer**: IAM roles, VPC controls, KMS encryption, and binary authorization
- **Observability Layer**: Cloud Monitoring dashboards, alerting, and comprehensive logging

## Prerequisites

1. **Google Cloud Project**: Create a new GCP project or use an existing one
2. **Terraform**: Install Terraform >= 1.0
3. **gcloud CLI**: Install and configure the Google Cloud CLI
4. **Permissions**: Ensure your user account has the following roles:
   - Project Editor
   - Security Admin
   - Compute Admin
   - Storage Admin
   - BigQuery Admin
   - Vertex AI Admin
   - Service Account Admin

## Quick Start

1. **Clone and navigate to the terraform directory**:
   ```bash
   cd terraform
   ```

2. **Copy and configure variables**:
   ```bash
   cp terraform.tfvars.example terraform.tfvars
   # Edit terraform.tfvars with your project details
   ```

3. **Initialize Terraform**:
   ```bash
   terraform init
   ```

4. **Review the plan**:
   ```bash
   terraform plan
   ```

5. **Apply the configuration**:
   ```bash
   terraform apply
   ```

## Configuration

### Required Variables

- `project_id`: Your Google Cloud Project ID
- `project_name`: Name prefix for all resources (default: "nlp-policy-analysis")
- `region`: Primary GCP region (default: "us-central1")
- `zone`: Primary GCP zone (default: "us-central1-a")

### Optional Variables

- `env`: Environment name (default: "prod")
- `gke_node_count`: Number of GKE nodes (default: 3)
- `cloud_run_cpu_limit`: CPU limit for Cloud Run (default: "2")
- `cloud_run_memory_limit`: Memory limit for Cloud Run (default: "4Gi")
- `database_tier`: Cloud SQL instance tier (default: "db-n1-standard-2")
- `bigquery_location`: BigQuery location (default: "US")

## Components

### Storage Infrastructure

- **Document Ingestion Bucket**: Stores raw uploaded documents
  - 90-day lifecycle to delete old files
  - 30-day transition to Nearline storage
  - CORS configuration for web uploads

- **Processed Documents Bucket**: Stores processed and analyzed documents
  - 365-day lifecycle for long-term retention
  - Multi-tier storage transitions (Standard → Nearline → Coldline)

- **Model Artifacts Bucket**: Stores ML model files and versions
  - 180-day transition to Nearline storage
  - Versioning enabled for model tracking

### Database Layer

- **Cloud SQL (PostgreSQL)**: Metadata storage with regional availability
  - Automated backups with 30-day retention
  - Private IP configuration for security
  - Query insights and performance monitoring
  - Connection pooling and SSL encryption

- **Firestore**: Real-time document processing state
  - Optimized indexes for status tracking
  - Institution and policy domain indexing
  - Processing pipeline job management

### Analytics Platform

- **BigQuery Dataset**: Structured analytics storage
  - Document metadata tracking
  - NLP analysis results storage
  - Performance metrics collection
  - Institutional capacity indicators

### Vertex AI Platform

- **Model Registry**: Versioned ML models for different analysis types
  - Sentiment analysis model
  - Entity extraction model
  - Institutional capacity assessment model

- **Prediction Endpoints**: Real-time inference endpoints
  - Auto-scaling based on demand
  - Regional deployment for low latency

- **Feature Store**: Centralized feature management
  - Document feature engineering
  - Monitoring and drift detection

### Compute Infrastructure

- **GKE Cluster**: Kubernetes cluster for batch processing
  - Primary node pool for general workloads
  - GPU node pool for intensive NLP tasks
  - Workload Identity for secure service access
  - Network policies for isolation

- **Cloud Run Services**:
  - Document ingestion service
  - NLP processing service
  - Analysis API service
  - Auto-scaling based on traffic

### Security & Access Control

- **Service Accounts**: Least-privilege access for each component
- **Custom IAM Roles**: Specific permissions for document processing
- **VPC Security**: Private networking with firewall rules
- **KMS Encryption**: Customer-managed encryption keys
- **Binary Authorization**: Container image security policies

### Monitoring & Observability

- **Dashboards**: Pre-built monitoring dashboards
  - System overview with key metrics
  - Performance monitoring for processing pipeline
  - Resource utilization tracking

- **Alerting**: Comprehensive alert policies
  - High error rate detection
  - Latency threshold monitoring
  - Resource exhaustion alerts
  - Security event notifications

- **Logging**: Structured logging with retention policies
  - Audit logs (7-year retention for compliance)
  - Application logs (90-day retention)
  - Security logs with SIEM integration
  - Cost optimization through log exclusions

## Post-Deployment Steps

1. **Configure Container Images**:
   ```bash
   # Build and push your application containers
   docker build -t gcr.io/PROJECT_ID/nlp-policy-analysis-document-ingestion:latest .
   docker push gcr.io/PROJECT_ID/nlp-policy-analysis-document-ingestion:latest
   ```

2. **Deploy ML Models**:
   ```bash
   # Deploy trained models to Vertex AI endpoints
   gcloud ai models upload --region=us-central1 --display-name="Sentiment Model"
   ```

3. **Set up Monitoring**:
   - Configure notification channels in `monitoring.tf`
   - Update email addresses and Slack webhook URLs
   - Review and adjust alert thresholds

4. **Database Initialization**:
   ```bash
   # Connect to Cloud SQL and create required tables
   gcloud sql connect INSTANCE_NAME --user=metadata_user
   ```

## Operational Considerations

### Scaling

- **Cloud Run**: Automatically scales from 0 to 100 instances
- **GKE**: Cluster autoscaling configured (1-10 nodes per pool)
- **BigQuery**: Serverless scaling for analytics workloads
- **Vertex AI**: Endpoints scale based on prediction load

### Cost Optimization

- **Storage Lifecycle Policies**: Automatic transition to cheaper storage classes
- **Preemptible GPU Nodes**: Cost-effective ML processing
- **Log Exclusions**: Reduces logging costs by filtering non-essential logs
- **Resource Quotas**: Prevents unexpected cost spikes

### Security Best Practices

- **Private Networking**: All resources deployed in private VPC
- **Service Account Keys**: No JSON keys, uses Workload Identity
- **Encryption**: Customer-managed keys for sensitive data
- **Audit Logging**: Comprehensive audit trail for compliance

### Disaster Recovery

- **Regional Deployment**: Multi-zone availability for high availability
- **Automated Backups**: Point-in-time recovery for databases
- **Cross-Region Replication**: Available for critical storage buckets
- **Infrastructure as Code**: Full environment recreation capability

## Troubleshooting

### Common Issues

1. **API Not Enabled**: Ensure all required APIs are enabled in your project
2. **Permissions**: Verify your account has sufficient IAM roles
3. **Quotas**: Check GCP quotas for compute and storage resources
4. **Network Connectivity**: Ensure VPC and subnet configurations are correct

### Debugging Commands

```bash
# Check Terraform state
terraform show

# Validate configuration
terraform validate

# Check resource status
gcloud compute instances list
gcloud container clusters list
gcloud run services list

# View logs
gcloud logs read --limit=50
```

### Support

For infrastructure issues:
1. Check the Terraform output for error messages
2. Review GCP Console for resource status
3. Check Cloud Logging for detailed error information
4. Consult the official GCP documentation

## Cleanup

To destroy all resources:

```bash
terraform destroy
```

**Warning**: This will permanently delete all resources. Ensure you have backups of any important data.

## License

This configuration is provided as-is under the MIT License. See LICENSE file for details.