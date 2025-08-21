#!/bin/bash
set -e

# NLP Policy Analysis Deployment Script
# This script deploys the complete infrastructure and application components

# Configuration
PROJECT_ID=""
PROJECT_NAME="nlp-policy-analysis"
REGION="us-central1"
ZONE="us-central1-a"
ENV="prod"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if gcloud is installed
    if ! command -v gcloud &> /dev/null; then
        log_error "gcloud CLI is not installed"
        exit 1
    fi
    
    # Check if terraform is installed
    if ! command -v terraform &> /dev/null; then
        log_error "Terraform is not installed"
        exit 1
    fi
    
    # Check if docker is installed
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        exit 1
    fi
    
    # Check if kubectl is installed
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl is not installed"
        exit 1
    fi
    
    log_success "All prerequisites satisfied"
}

# Get project ID if not provided
get_project_id() {
    if [ -z "$PROJECT_ID" ]; then
        PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
        if [ -z "$PROJECT_ID" ]; then
            log_error "PROJECT_ID not set and no default project configured"
            echo "Please set PROJECT_ID variable or run: gcloud config set project YOUR_PROJECT_ID"
            exit 1
        fi
    fi
    log_info "Using project: $PROJECT_ID"
}

# Deploy infrastructure with Terraform
deploy_infrastructure() {
    log_info "Deploying infrastructure with Terraform..."
    
    cd terraform
    
    # Check if terraform.tfvars exists
    if [ ! -f "terraform.tfvars" ]; then
        log_warn "terraform.tfvars not found, creating from example..."
        cp terraform.tfvars.example terraform.tfvars
        sed -i "s/your-gcp-project-id/$PROJECT_ID/g" terraform.tfvars
        log_warn "Please review and update terraform.tfvars before continuing"
        read -p "Press enter to continue..."
    fi
    
    # Initialize Terraform
    terraform init
    
    # Plan deployment
    terraform plan -var="project_id=$PROJECT_ID" -out=tfplan
    
    # Apply deployment
    log_info "Applying Terraform configuration..."
    terraform apply tfplan
    
    # Get outputs
    CLUSTER_NAME=$(terraform output -raw gke_cluster_name)
    INGESTION_SERVICE_URL=$(terraform output -raw document_ingestion_service_url)
    NLP_SERVICE_URL=$(terraform output -raw nlp_processing_service_url)
    API_SERVICE_URL=$(terraform output -raw analysis_api_service_url)
    
    log_success "Infrastructure deployed successfully"
    cd ..
}

# Build and push Docker images
build_and_push_images() {
    log_info "Building and pushing Docker images..."
    
    # Configure Docker for GCR
    gcloud auth configure-docker gcr.io
    
    # Build document ingestion service
    log_info "Building document ingestion service..."
    cd deployment/docker/document-ingestion
    docker build -t gcr.io/$PROJECT_ID/$PROJECT_NAME-document-ingestion:latest .
    docker push gcr.io/$PROJECT_ID/$PROJECT_NAME-document-ingestion:latest
    cd ../../..
    
    # Build NLP processing service
    log_info "Building NLP processing service..."
    cd deployment/docker/nlp-processing
    docker build -t gcr.io/$PROJECT_ID/$PROJECT_NAME-nlp-processing:latest .
    docker push gcr.io/$PROJECT_ID/$PROJECT_NAME-nlp-processing:latest
    cd ../../..
    
    # Build analysis API service
    log_info "Building analysis API service..."
    cd deployment/docker/analysis-api
    docker build -t gcr.io/$PROJECT_ID/$PROJECT_NAME-analysis-api:latest .
    docker push gcr.io/$PROJECT_ID/$PROJECT_NAME-analysis-api:latest
    cd ../../..
    
    log_success "Docker images built and pushed successfully"
}

# Deploy Cloud Run services
deploy_cloud_run() {
    log_info "Updating Cloud Run services with new images..."
    
    # Update document ingestion service
    gcloud run deploy $PROJECT_NAME-document-ingestion \
        --image gcr.io/$PROJECT_ID/$PROJECT_NAME-document-ingestion:latest \
        --platform managed \
        --region $REGION \
        --project $PROJECT_ID \
        --quiet
    
    # Update NLP processing service
    gcloud run deploy $PROJECT_NAME-nlp-processing \
        --image gcr.io/$PROJECT_ID/$PROJECT_NAME-nlp-processing:latest \
        --platform managed \
        --region $REGION \
        --project $PROJECT_ID \
        --quiet
    
    # Update analysis API service
    gcloud run deploy $PROJECT_NAME-analysis-api \
        --image gcr.io/$PROJECT_ID/$PROJECT_NAME-analysis-api:latest \
        --platform managed \
        --region $REGION \
        --project $PROJECT_ID \
        --quiet
    
    log_success "Cloud Run services updated successfully"
}

# Deploy Kubernetes workloads
deploy_kubernetes() {
    log_info "Deploying Kubernetes workloads..."
    
    # Get GKE credentials
    gcloud container clusters get-credentials $CLUSTER_NAME \
        --zone $ZONE \
        --project $PROJECT_ID
    
    # Update Kubernetes manifests with project ID
    find deployment/kubernetes -name "*.yaml" -exec sed -i "s/PROJECT_ID/$PROJECT_ID/g" {} \;
    
    # Apply Kubernetes manifests
    kubectl apply -f deployment/kubernetes/namespace.yaml
    kubectl apply -f deployment/kubernetes/service-account.yaml
    kubectl apply -f deployment/kubernetes/nlp-batch-processor.yaml
    kubectl apply -f deployment/kubernetes/gpu-nlp-processor.yaml
    kubectl apply -f deployment/kubernetes/batch-job-template.yaml
    
    log_success "Kubernetes workloads deployed successfully"
}

# Setup monitoring and alerting
setup_monitoring() {
    log_info "Setting up monitoring and alerting..."
    
    # Create custom metrics
    gcloud logging metrics create document_processing_latency \
        --description="Document processing latency metric" \
        --log-filter='resource.type="cloud_run_revision" jsonPayload.processing_time_ms>0' \
        --value-extractor='EXTRACT(jsonPayload.processing_time_ms)' \
        --project $PROJECT_ID
    
    log_success "Monitoring setup completed"
}

# Verify deployment
verify_deployment() {
    log_info "Verifying deployment..."
    
    # Check Cloud Run services
    log_info "Checking Cloud Run services..."
    gcloud run services list --platform managed --region $REGION --project $PROJECT_ID
    
    # Check GKE cluster
    log_info "Checking GKE cluster..."
    kubectl get nodes
    kubectl get pods -n nlp-processing
    
    # Check BigQuery datasets
    log_info "Checking BigQuery datasets..."
    bq ls --project_id $PROJECT_ID
    
    # Check Storage buckets
    log_info "Checking Storage buckets..."
    gsutil ls -p $PROJECT_ID
    
    log_success "Deployment verification completed"
}

# Cleanup function
cleanup() {
    log_warn "Cleaning up resources..."
    cd terraform
    terraform destroy -var="project_id=$PROJECT_ID" -auto-approve
    cd ..
    log_success "Resources cleaned up"
}

# Main deployment function
main() {
    log_info "Starting NLP Policy Analysis deployment..."
    
    check_prerequisites
    get_project_id
    
    case "${1:-deploy}" in
        "deploy")
            deploy_infrastructure
            build_and_push_images
            deploy_cloud_run
            deploy_kubernetes
            setup_monitoring
            verify_deployment
            log_success "Deployment completed successfully!"
            ;;
        "infrastructure")
            deploy_infrastructure
            ;;
        "images")
            build_and_push_images
            deploy_cloud_run
            ;;
        "kubernetes")
            deploy_kubernetes
            ;;
        "verify")
            verify_deployment
            ;;
        "cleanup")
            cleanup
            ;;
        *)
            echo "Usage: $0 {deploy|infrastructure|images|kubernetes|verify|cleanup}"
            echo ""
            echo "Commands:"
            echo "  deploy        - Full deployment (default)"
            echo "  infrastructure - Deploy only infrastructure"
            echo "  images        - Build and deploy container images"
            echo "  kubernetes    - Deploy Kubernetes workloads"
            echo "  verify        - Verify deployment"
            echo "  cleanup       - Destroy all resources"
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"