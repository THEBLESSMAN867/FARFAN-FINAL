# Cloud Storage buckets for document processing pipeline

# Raw document ingestion bucket
resource "google_storage_bucket" "document_ingestion" {
  name     = "${var.project_name}-documents-raw-${random_id.bucket_suffix.hex}"
  location = var.region
  
  uniform_bucket_level_access = true
  
  versioning {
    enabled = true
  }
  
  lifecycle_rule {
    condition {
      age = 90
    }
    action {
      type = "Delete"
    }
  }
  
  lifecycle_rule {
    condition {
      age                   = 30
      matches_storage_class = ["STANDARD"]
    }
    action {
      type          = "SetStorageClass"
      storage_class = "NEARLINE"
    }
  }
  
  cors {
    origin          = ["*"]
    method          = ["GET", "HEAD", "PUT", "POST", "DELETE"]
    response_header = ["*"]
    max_age_seconds = 3600
  }
}

# Processed documents bucket
resource "google_storage_bucket" "document_processed" {
  name     = "${var.project_name}-documents-processed-${random_id.bucket_suffix.hex}"
  location = var.region
  
  uniform_bucket_level_access = true
  
  versioning {
    enabled = true
  }
  
  lifecycle_rule {
    condition {
      age = 365
    }
    action {
      type = "Delete"
    }
  }
  
  lifecycle_rule {
    condition {
      age                   = 30
      matches_storage_class = ["STANDARD"]
    }
    action {
      type          = "SetStorageClass"
      storage_class = "NEARLINE"
    }
  }
  
  lifecycle_rule {
    condition {
      age                   = 90
      matches_storage_class = ["NEARLINE"]
    }
    action {
      type          = "SetStorageClass"
      storage_class = "COLDLINE"
    }
  }
}

# ML model artifacts bucket
resource "google_storage_bucket" "model_artifacts" {
  name     = "${var.project_name}-ml-models-${random_id.bucket_suffix.hex}"
  location = var.region
  
  uniform_bucket_level_access = true
  
  versioning {
    enabled = true
  }
  
  lifecycle_rule {
    condition {
      age = 180
      matches_storage_class = ["STANDARD"]
    }
    action {
      type          = "SetStorageClass"
      storage_class = "NEARLINE"
    }
  }
}

# Temporary processing bucket
resource "google_storage_bucket" "temp_processing" {
  name     = "${var.project_name}-temp-processing-${random_id.bucket_suffix.hex}"
  location = var.region
  
  uniform_bucket_level_access = true
  
  lifecycle_rule {
    condition {
      age = 7
    }
    action {
      type = "Delete"
    }
  }
}

# Random ID for bucket naming
resource "random_id" "bucket_suffix" {
  byte_length = 8
}

# BigQuery dataset for analytics
resource "google_bigquery_dataset" "policy_analysis" {
  dataset_id  = "policy_analysis"
  description = "Dataset for policy document analysis and research metrics"
  location    = var.bigquery_location
  
  default_table_expiration_ms = 31536000000 # 1 year
  
  access {
    role   = "OWNER"
    user_by_email = data.google_client_openid_userinfo.me.email
  }
  
  access {
    role          = "READER"
    special_group = "projectReaders"
  }
  
  access {
    role          = "WRITER"
    special_group = "projectWriters"
  }
  
  labels = {
    env         = var.env
    purpose     = "policy-analysis"
    data_type   = "research-metrics"
  }
}

# BigQuery tables for structured data
resource "google_bigquery_table" "document_metadata" {
  dataset_id = google_bigquery_dataset.policy_analysis.dataset_id
  table_id   = "document_metadata"
  
  schema = jsonencode([
    {
      name = "document_id"
      type = "STRING"
      mode = "REQUIRED"
    },
    {
      name = "filename"
      type = "STRING"
      mode = "REQUIRED"
    },
    {
      name = "upload_timestamp"
      type = "TIMESTAMP"
      mode = "REQUIRED"
    },
    {
      name = "processing_status"
      type = "STRING"
      mode = "REQUIRED"
    },
    {
      name = "document_type"
      type = "STRING"
      mode = "NULLABLE"
    },
    {
      name = "institution"
      type = "STRING"
      mode = "NULLABLE"
    },
    {
      name = "policy_domain"
      type = "STRING"
      mode = "NULLABLE"
    },
    {
      name = "file_size_bytes"
      type = "INTEGER"
      mode = "NULLABLE"
    },
    {
      name = "page_count"
      type = "INTEGER"
      mode = "NULLABLE"
    },
    {
      name = "word_count"
      type = "INTEGER"
      mode = "NULLABLE"
    }
  ])
}

resource "google_bigquery_table" "nlp_analysis_results" {
  dataset_id = google_bigquery_dataset.policy_analysis.dataset_id
  table_id   = "nlp_analysis_results"
  
  schema = jsonencode([
    {
      name = "document_id"
      type = "STRING"
      mode = "REQUIRED"
    },
    {
      name = "analysis_timestamp"
      type = "TIMESTAMP"
      mode = "REQUIRED"
    },
    {
      name = "sentiment_score"
      type = "FLOAT"
      mode = "NULLABLE"
    },
    {
      name = "complexity_score"
      type = "FLOAT"
      mode = "NULLABLE"
    },
    {
      name = "key_entities"
      type = "RECORD"
      mode = "REPEATED"
      fields = [
        {
          name = "entity"
          type = "STRING"
          mode = "REQUIRED"
        },
        {
          name = "type"
          type = "STRING"
          mode = "REQUIRED"
        },
        {
          name = "salience"
          type = "FLOAT"
          mode = "REQUIRED"
        }
      ]
    },
    {
      name = "topics"
      type = "RECORD"
      mode = "REPEATED"
      fields = [
        {
          name = "topic"
          type = "STRING"
          mode = "REQUIRED"
        },
        {
          name = "confidence"
          type = "FLOAT"
          mode = "REQUIRED"
        }
      ]
    },
    {
      name = "institutional_capacity_indicators"
      type = "RECORD"
      mode = "NULLABLE"
      fields = [
        {
          name = "governance_strength"
          type = "FLOAT"
          mode = "NULLABLE"
        },
        {
          name = "implementation_clarity"
          type = "FLOAT"
          mode = "NULLABLE"
        },
        {
          name = "stakeholder_engagement"
          type = "FLOAT"
          mode = "NULLABLE"
        }
      ]
    }
  ])
}

resource "google_bigquery_table" "performance_metrics" {
  dataset_id = google_bigquery_dataset.policy_analysis.dataset_id
  table_id   = "performance_metrics"
  
  schema = jsonencode([
    {
      name = "metric_id"
      type = "STRING"
      mode = "REQUIRED"
    },
    {
      name = "document_id"
      type = "STRING"
      mode = "REQUIRED"
    },
    {
      name = "metric_timestamp"
      type = "TIMESTAMP"
      mode = "REQUIRED"
    },
    {
      name = "processing_time_ms"
      type = "INTEGER"
      mode = "NULLABLE"
    },
    {
      name = "model_version"
      type = "STRING"
      mode = "NULLABLE"
    },
    {
      name = "accuracy_score"
      type = "FLOAT"
      mode = "NULLABLE"
    },
    {
      name = "confidence_score"
      type = "FLOAT"
      mode = "NULLABLE"
    },
    {
      name = "resource_utilization"
      type = "RECORD"
      mode = "NULLABLE"
      fields = [
        {
          name = "cpu_usage"
          type = "FLOAT"
          mode = "NULLABLE"
        },
        {
          name = "memory_usage"
          type = "FLOAT"
          mode = "NULLABLE"
        },
        {
          name = "gpu_usage"
          type = "FLOAT"
          mode = "NULLABLE"
        }
      ]
    }
  ])
}

data "google_client_openid_userinfo" "me" {}