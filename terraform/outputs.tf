# Terraform outputs for key resource information

output "project_id" {
  description = "GCP project ID"
  value       = var.project_id
}

output "region" {
  description = "GCP region"
  value       = var.region
}

# Network outputs
output "vpc_network_name" {
  description = "VPC network name"
  value       = google_compute_network.main.name
}

output "subnet_name" {
  description = "Subnet name"
  value       = google_compute_subnetwork.main.name
}

# Storage outputs
output "document_ingestion_bucket" {
  description = "Document ingestion bucket name"
  value       = google_storage_bucket.document_ingestion.name
}

output "document_processed_bucket" {
  description = "Processed documents bucket name"
  value       = google_storage_bucket.document_processed.name
}

output "model_artifacts_bucket" {
  description = "ML model artifacts bucket name"
  value       = google_storage_bucket.model_artifacts.name
}

# Database outputs
output "database_instance_name" {
  description = "Cloud SQL instance name"
  value       = google_sql_database_instance.metadata_db.name
}

output "database_connection_name" {
  description = "Cloud SQL connection name"
  value       = google_sql_database_instance.metadata_db.connection_name
}

output "database_private_ip" {
  description = "Cloud SQL private IP address"
  value       = google_sql_database_instance.metadata_db.private_ip_address
  sensitive   = true
}

# BigQuery outputs
output "bigquery_dataset_id" {
  description = "BigQuery dataset ID for policy analysis"
  value       = google_bigquery_dataset.policy_analysis.dataset_id
}

output "application_logs_dataset_id" {
  description = "BigQuery dataset ID for application logs"
  value       = google_bigquery_dataset.application_logs.dataset_id
}

# Vertex AI outputs
output "sentiment_endpoint_name" {
  description = "Vertex AI sentiment analysis endpoint name"
  value       = google_vertex_ai_endpoint.nlp_sentiment_endpoint.name
}

output "entity_endpoint_name" {
  description = "Vertex AI entity extraction endpoint name"
  value       = google_vertex_ai_endpoint.nlp_entity_endpoint.name
}

output "capacity_endpoint_name" {
  description = "Vertex AI institutional capacity assessment endpoint name"
  value       = google_vertex_ai_endpoint.institutional_capacity_endpoint.name
}

output "featurestore_name" {
  description = "Vertex AI Feature Store name"
  value       = google_vertex_ai_featurestore.nlp_features.name
}

# Compute outputs
output "gke_cluster_name" {
  description = "GKE cluster name"
  value       = google_container_cluster.nlp_cluster.name
}

output "gke_cluster_endpoint" {
  description = "GKE cluster endpoint"
  value       = google_container_cluster.nlp_cluster.endpoint
  sensitive   = true
}

output "document_ingestion_service_url" {
  description = "Document ingestion Cloud Run service URL"
  value       = google_cloud_run_v2_service.document_ingestion.uri
}

output "nlp_processing_service_url" {
  description = "NLP processing Cloud Run service URL"
  value       = google_cloud_run_v2_service.nlp_processing.uri
}

output "analysis_api_service_url" {
  description = "Analysis API Cloud Run service URL"
  value       = google_cloud_run_v2_service.analysis_api.uri
}

# Service Account outputs
output "cloud_run_service_account_email" {
  description = "Cloud Run service account email"
  value       = google_service_account.cloud_run_sa.email
}

output "vertex_ai_service_account_email" {
  description = "Vertex AI service account email"
  value       = google_service_account.vertex_ai_sa.email
}

output "gke_node_service_account_email" {
  description = "GKE node service account email"
  value       = google_service_account.gke_node_sa.email
}

# Security outputs
output "kms_key_id" {
  description = "KMS key ID for Vertex AI encryption"
  value       = google_kms_crypto_key.vertex_ai_key.id
}

output "database_password_secret_id" {
  description = "Secret Manager secret ID for database password"
  value       = google_secret_manager_secret.db_password.secret_id
}

# Monitoring outputs
output "monitoring_dashboard_urls" {
  description = "URLs for monitoring dashboards"
  value = {
    system_overview = "https://console.cloud.google.com/monitoring/dashboards/custom/${basename(google_monitoring_dashboard.nlp_system_overview.id)}"
    performance     = "https://console.cloud.google.com/monitoring/dashboards/custom/${basename(google_monitoring_dashboard.performance_metrics.id)}"
  }
}

output "notification_channels" {
  description = "Notification channel names"
  value = {
    email = google_monitoring_notification_channel.email.name
    slack = google_monitoring_notification_channel.slack.name
  }
}

# Logging outputs
output "audit_logs_bucket" {
  description = "Audit logs storage bucket name"
  value       = google_storage_bucket.audit_logs.name
}

output "security_logs_bucket" {
  description = "Security logs storage bucket name"
  value       = google_storage_bucket.security_logs.name
}

# Configuration summary for deployment scripts
output "deployment_config" {
  description = "Deployment configuration summary"
  value = {
    project_id = var.project_id
    region     = var.region
    zone       = var.zone
    environment = var.env
    
    services = {
      document_ingestion = {
        url = google_cloud_run_v2_service.document_ingestion.uri
        service_account = google_service_account.cloud_run_sa.email
      }
      nlp_processing = {
        url = google_cloud_run_v2_service.nlp_processing.uri
        service_account = google_service_account.cloud_run_sa.email
      }
      analysis_api = {
        url = google_cloud_run_v2_service.analysis_api.uri
        service_account = google_service_account.cloud_run_sa.email
      }
    }
    
    storage = {
      ingestion_bucket = google_storage_bucket.document_ingestion.name
      processed_bucket = google_storage_bucket.document_processed.name
      models_bucket    = google_storage_bucket.model_artifacts.name
    }
    
    database = {
      instance_name = google_sql_database_instance.metadata_db.name
      private_ip    = google_sql_database_instance.metadata_db.private_ip_address
      database_name = google_sql_database.metadata.name
    }
    
    vertex_ai = {
      sentiment_endpoint = google_vertex_ai_endpoint.nlp_sentiment_endpoint.name
      entity_endpoint    = google_vertex_ai_endpoint.nlp_entity_endpoint.name
      capacity_endpoint  = google_vertex_ai_endpoint.institutional_capacity_endpoint.name
      featurestore      = google_vertex_ai_featurestore.nlp_features.name
    }
    
    monitoring = {
      system_dashboard    = google_monitoring_dashboard.nlp_system_overview.id
      performance_dashboard = google_monitoring_dashboard.performance_metrics.id
      notification_email = google_monitoring_notification_channel.email.name
    }
  }
}

# Connection commands and endpoints
output "connection_commands" {
  description = "Commands to connect to various services"
  value = {
    gke_connect = "gcloud container clusters get-credentials ${google_container_cluster.nlp_cluster.name} --zone=${var.zone} --project=${var.project_id}"
    database_connect = "gcloud sql connect ${google_sql_database_instance.metadata_db.name} --user=metadata_user --project=${var.project_id}"
    workbench_url = "https://console.cloud.google.com/vertex-ai/workbench/managed/${google_notebooks_instance.nlp_workbench.name}/overview?project=${var.project_id}"
  }
}