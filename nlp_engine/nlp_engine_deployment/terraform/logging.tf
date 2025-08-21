# Cloud Logging configuration for audit trails and operational logging

# Log sinks for different types of logs
resource "google_logging_project_sink" "audit_logs" {
  name        = "${var.project_name}-audit-logs"
  destination = "storage.googleapis.com/${google_storage_bucket.audit_logs.name}"
  filter      = "protoPayload.@type=\"type.googleapis.com/google.cloud.audit.AuditLog\""
  
  unique_writer_identity = true
  
  bigquery_options {
    use_partitioned_tables = true
  }
}

resource "google_logging_project_sink" "application_logs" {
  name        = "${var.project_name}-application-logs"
  destination = "bigquery.googleapis.com/projects/${var.project_id}/datasets/${google_bigquery_dataset.application_logs.dataset_id}"
  filter      = "resource.type=\"cloud_run_revision\" OR resource.type=\"k8s_container\" OR resource.type=\"gce_instance\""
  
  unique_writer_identity = true
  
  bigquery_options {
    use_partitioned_tables = true
  }
}

resource "google_logging_project_sink" "security_logs" {
  name        = "${var.project_name}-security-logs"
  destination = "storage.googleapis.com/${google_storage_bucket.security_logs.name}"
  filter      = "(protoPayload.@type=\"type.googleapis.com/google.cloud.audit.AuditLog\" AND protoPayload.authenticationInfo.principalEmail!=\"\") OR (resource.type=\"gce_firewall_rule\" OR resource.type=\"vpc_flow_log\")"
  
  unique_writer_identity = true
}

# Storage buckets for log archival
resource "google_storage_bucket" "audit_logs" {
  name     = "${var.project_name}-audit-logs-${random_id.log_bucket_suffix.hex}"
  location = var.region
  
  uniform_bucket_level_access = true
  
  versioning {
    enabled = true
  }
  
  lifecycle_rule {
    condition {
      age = 2555 # 7 years for compliance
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
  
  lifecycle_rule {
    condition {
      age                   = 365
      matches_storage_class = ["COLDLINE"]
    }
    action {
      type          = "SetStorageClass"
      storage_class = "ARCHIVE"
    }
  }
}

resource "google_storage_bucket" "security_logs" {
  name     = "${var.project_name}-security-logs-${random_id.log_bucket_suffix.hex}"
  location = var.region
  
  uniform_bucket_level_access = true
  
  versioning {
    enabled = true
  }
  
  lifecycle_rule {
    condition {
      age = 2555 # 7 years for compliance
    }
    action {
      type = "Delete"
    }
  }
  
  lifecycle_rule {
    condition {
      age                   = 90
      matches_storage_class = ["STANDARD"]
    }
    action {
      type          = "SetStorageClass"
      storage_class = "COLDLINE"
    }
  }
}

resource "random_id" "log_bucket_suffix" {
  byte_length = 8
}

# BigQuery dataset for application logs
resource "google_bigquery_dataset" "application_logs" {
  dataset_id  = "application_logs"
  description = "Dataset for application logs from NLP processing services"
  location    = var.bigquery_location
  
  default_table_expiration_ms = 7776000000 # 90 days
  
  access {
    role   = "OWNER"
    user_by_email = data.google_client_openid_userinfo.me.email
  }
  
  access {
    role          = "READER"
    special_group = "projectReaders"
  }
  
  labels = {
    env       = var.env
    log_type  = "application"
  }
}

# IAM bindings for log sinks
resource "google_project_iam_member" "audit_logs_sink_writer" {
  project = var.project_id
  role    = "roles/storage.objectCreator"
  member  = google_logging_project_sink.audit_logs.writer_identity
}

resource "google_project_iam_member" "application_logs_sink_writer" {
  project = var.project_id
  role    = "roles/bigquery.dataEditor"
  member  = google_logging_project_sink.application_logs.writer_identity
}

resource "google_project_iam_member" "security_logs_sink_writer" {
  project = var.project_id
  role    = "roles/storage.objectCreator"
  member  = google_logging_project_sink.security_logs.writer_identity
}

# Log-based alerting for critical events
resource "google_logging_metric" "failed_document_processing" {
  name   = "failed_document_processing"
  filter = "resource.type=\"cloud_run_revision\" jsonPayload.message=~\".*document.*processing.*failed.*\" severity>=ERROR"
  
  label_extractors = {
    service_name = "EXTRACT(resource.labels.service_name)"
    document_id  = "EXTRACT(jsonPayload.document_id)"
    error_code   = "EXTRACT(jsonPayload.error_code)"
  }
  
  metric_descriptor {
    metric_kind  = "COUNTER"
    value_type   = "INT64"
    display_name = "Failed Document Processing"
  }
}

resource "google_logging_metric" "unauthorized_access_attempts" {
  name   = "unauthorized_access_attempts"
  filter = "protoPayload.@type=\"type.googleapis.com/google.cloud.audit.AuditLog\" protoPayload.authorizationInfo.granted=false"
  
  label_extractors = {
    principal_email = "EXTRACT(protoPayload.authenticationInfo.principalEmail)"
    resource_name   = "EXTRACT(protoPayload.resourceName)"
    service_name    = "EXTRACT(protoPayload.serviceName)"
  }
  
  metric_descriptor {
    metric_kind  = "COUNTER"
    value_type   = "INT64"
    display_name = "Unauthorized Access Attempts"
  }
}

resource "google_logging_metric" "high_latency_processing" {
  name   = "high_latency_processing"
  filter = "resource.type=\"cloud_run_revision\" jsonPayload.processing_time_ms>10000"
  
  label_extractors = {
    service_name     = "EXTRACT(resource.labels.service_name)"
    processing_stage = "EXTRACT(jsonPayload.processing_stage)"
  }
  
  metric_descriptor {
    metric_kind  = "COUNTER"
    value_type   = "INT64"
    display_name = "High Latency Processing Events"
  }
}

# Log exclusions to reduce costs for non-essential logs
resource "google_logging_project_exclusion" "health_check_exclusion" {
  name   = "exclude-health-checks"
  filter = "resource.type=\"cloud_run_revision\" httpRequest.requestUrl=~\".*\\/health.*\" httpRequest.status=200"
  
  description = "Exclude successful health check requests from logging"
}

resource "google_logging_project_exclusion" "debug_logs_exclusion" {
  name   = "exclude-debug-logs"
  filter = "severity=\"DEBUG\" resource.type!=\"cloud_run_revision\""
  
  description = "Exclude debug logs except from Cloud Run services"
}

# Structured logging configuration for application services
locals {
  structured_log_config = {
    log_format = "json"
    fields = {
      timestamp       = "@timestamp"
      level          = "level"
      message        = "message"
      service_name   = "service.name"
      service_version = "service.version"
      trace_id       = "trace.id"
      span_id        = "span.id"
      user_id        = "user.id"
      document_id    = "document.id"
      processing_stage = "processing.stage"
      error_code     = "error.code"
      error_message  = "error.message"
      performance_metrics = {
        processing_time_ms = "performance.processing_time_ms"
        memory_usage_mb   = "performance.memory_usage_mb"
        cpu_usage_percent = "performance.cpu_usage_percent"
      }
    }
  }
}

# Export log router for external SIEM integration
resource "google_logging_project_sink" "siem_export" {
  name        = "${var.project_name}-siem-export"
  destination = "pubsub.googleapis.com/projects/${var.project_id}/topics/${google_pubsub_topic.siem_logs.name}"
  filter      = "severity>=WARNING OR (protoPayload.@type=\"type.googleapis.com/google.cloud.audit.AuditLog\" AND protoPayload.authenticationInfo.principalEmail!=\"\")"
  
  unique_writer_identity = true
}

resource "google_pubsub_topic" "siem_logs" {
  name = "${var.project_name}-siem-logs"
  
  labels = {
    env     = var.env
    purpose = "siem-integration"
  }
}

resource "google_pubsub_topic_iam_member" "siem_logs_publisher" {
  topic  = google_pubsub_topic.siem_logs.name
  role   = "roles/pubsub.publisher"
  member = google_logging_project_sink.siem_export.writer_identity
}

# Log retention policies for compliance
resource "google_logging_folder_bucket_config" "compliance_bucket" {
  location     = var.region
  retention_days = 2555 # 7 years
  folder       = var.project_id
  bucket_id    = "${var.project_name}-compliance-logs"
  
  index_configs {
    field_path = "timestamp"
    type       = "INDEX_TYPE_STRING"
  }
  
  index_configs {
    field_path = "severity"
    type       = "INDEX_TYPE_STRING"
  }
  
  index_configs {
    field_path = "resource.type"
    type       = "INDEX_TYPE_STRING"
  }
}