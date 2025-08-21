# Service Accounts and IAM configuration

# Service account for GKE nodes
resource "google_service_account" "gke_node_sa" {
  account_id   = "${var.project_name}-gke-node-sa"
  display_name = "GKE Node Service Account"
  description  = "Service account for GKE nodes in the NLP processing cluster"
}

# Service account for Cloud Run services
resource "google_service_account" "cloud_run_sa" {
  account_id   = "${var.project_name}-cloud-run-sa"
  display_name = "Cloud Run Service Account"
  description  = "Service account for Cloud Run services"
}

# Service account for Vertex AI operations
resource "google_service_account" "vertex_ai_sa" {
  account_id   = "${var.project_name}-vertex-ai-sa"
  display_name = "Vertex AI Service Account"
  description  = "Service account for Vertex AI operations"
}

# Service account for BigQuery data processing
resource "google_service_account" "bigquery_sa" {
  account_id   = "${var.project_name}-bigquery-sa"
  display_name = "BigQuery Service Account"
  description  = "Service account for BigQuery data processing operations"
}

# GKE Node Service Account IAM bindings
resource "google_project_iam_member" "gke_node_sa_roles" {
  for_each = toset([
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
    "roles/monitoring.viewer",
    "roles/storage.objectViewer",
    "roles/artifactregistry.reader"
  ])
  
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.gke_node_sa.email}"
}

# Cloud Run Service Account IAM bindings
resource "google_project_iam_member" "cloud_run_sa_roles" {
  for_each = toset([
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
    "roles/storage.objectAdmin",
    "roles/cloudsql.client",
    "roles/secretmanager.secretAccessor",
    "roles/aiplatform.user",
    "roles/bigquery.dataEditor",
    "roles/bigquery.jobUser",
    "roles/datastore.user"
  ])
  
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

# Vertex AI Service Account IAM bindings
resource "google_project_iam_member" "vertex_ai_sa_roles" {
  for_each = toset([
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
    "roles/aiplatform.admin",
    "roles/storage.admin",
    "roles/bigquery.dataEditor",
    "roles/bigquery.jobUser"
  ])
  
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.vertex_ai_sa.email}"
}

# BigQuery Service Account IAM bindings
resource "google_project_iam_member" "bigquery_sa_roles" {
  for_each = toset([
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
    "roles/bigquery.admin",
    "roles/storage.objectViewer"
  ])
  
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.bigquery_sa.email}"
}

# Custom role for document processing operations
resource "google_project_iam_custom_role" "document_processor" {
  role_id     = "documentProcessor"
  title       = "Document Processor"
  description = "Custom role for document processing pipeline operations"
  
  permissions = [
    "storage.objects.create",
    "storage.objects.get",
    "storage.objects.list",
    "storage.objects.update",
    "storage.objects.delete",
    "bigquery.tables.get",
    "bigquery.tables.getData",
    "bigquery.tables.updateData",
    "bigquery.jobs.create",
    "aiplatform.endpoints.predict",
    "aiplatform.models.predict",
    "firestore.documents.create",
    "firestore.documents.get",
    "firestore.documents.list",
    "firestore.documents.update",
    "firestore.documents.delete"
  ]
}

# Bind custom role to Cloud Run service account
resource "google_project_iam_member" "cloud_run_document_processor" {
  project = var.project_id
  role    = google_project_iam_custom_role.document_processor.id
  member  = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

# Workload Identity binding for GKE
resource "google_service_account_iam_member" "gke_workload_identity" {
  service_account_id = google_service_account.gke_node_sa.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "serviceAccount:${var.project_id}.svc.id.goog[default/nlp-processing-ksa]"
}

# Cloud SQL IAM database user
resource "google_sql_user" "cloud_run_db_user" {
  name     = google_service_account.cloud_run_sa.email
  instance = google_sql_database_instance.metadata_db.name
  type     = "CLOUD_IAM_SERVICE_ACCOUNT"
}

# Storage bucket IAM policy
resource "google_storage_bucket_iam_member" "document_ingestion_admin" {
  bucket = google_storage_bucket.document_ingestion.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

resource "google_storage_bucket_iam_member" "document_processed_admin" {
  bucket = google_storage_bucket.document_processed.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

resource "google_storage_bucket_iam_member" "model_artifacts_viewer" {
  bucket = google_storage_bucket.model_artifacts.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

# BigQuery dataset IAM
resource "google_bigquery_dataset_iam_member" "policy_analysis_editor" {
  dataset_id = google_bigquery_dataset.policy_analysis.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

resource "google_bigquery_dataset_iam_member" "policy_analysis_job_user" {
  dataset_id = google_bigquery_dataset.policy_analysis.dataset_id
  role       = "roles/bigquery.jobUser"
  member     = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

# Secret Manager access
resource "google_secret_manager_secret_iam_member" "db_password_accessor" {
  secret_id = google_secret_manager_secret.db_password.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

# KMS key access for Vertex AI
resource "google_kms_crypto_key_iam_member" "vertex_ai_key_user" {
  crypto_key_id = google_kms_crypto_key.vertex_ai_key.id
  role          = "roles/cloudkms.cryptoKeyEncrypterDecrypter"
  member        = "serviceAccount:${google_service_account.vertex_ai_sa.email}"
}

# Organization policy for resource location restrictions (example)
resource "google_org_policy_policy" "location_restriction" {
  name   = "projects/${var.project_id}/policies/gcp.resourceLocations"
  parent = "projects/${var.project_id}"
  
  spec {
    rules {
      enforce = "TRUE"
      values {
        allowed_values = [
          "in:us-locations",
          "in:eu-locations"
        ]
      }
    }
  }
}

# Binary authorization policy for container security
resource "google_binary_authorization_policy" "policy" {
  admission_whitelist_patterns {
    name_pattern = "gcr.io/${var.project_id}/*"
  }
  
  default_admission_rule {
    evaluation_mode  = "REQUIRE_ATTESTATION"
    enforcement_mode = "ENFORCED_BLOCK_AND_AUDIT_LOG"
    
    require_attestations_by = [
      google_binary_authorization_attestor.attestor.name
    ]
  }
}

resource "google_binary_authorization_attestor" "attestor" {
  name = "${var.project_name}-attestor"
  
  attestation_authority_note {
    note_reference = google_container_analysis_note.note.name
    
    public_keys {
      ascii_armored_pgp_public_key = file("${path.module}/pgp_public_key.asc")
    }
  }
}

resource "google_container_analysis_note" "note" {
  name = "${var.project_name}-attestor-note"
  
  attestation_authority {
    hint {
      human_readable_name = "Attestor Note for ${var.project_name}"
    }
  }
}