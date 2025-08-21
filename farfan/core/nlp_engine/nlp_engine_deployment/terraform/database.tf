# Cloud SQL for metadata storage
resource "google_sql_database_instance" "metadata_db" {
  name             = "${var.project_name}-metadata-db"
  database_version = "POSTGRES_15"
  region          = var.region
  
  settings {
    tier                        = var.database_tier
    disk_type                  = "PD_SSD"
    disk_size                  = 100
    disk_autoresize           = true
    disk_autoresize_limit     = 0
    availability_type         = "REGIONAL"
    backup_configuration {
      enabled                        = true
      start_time                     = "23:00"
      location                       = var.region
      point_in_time_recovery_enabled = true
      transaction_log_retention_days = 7
      backup_retention_settings {
        retained_backups = 30
        retention_unit   = "COUNT"
      }
    }
    ip_configuration {
      ipv4_enabled                                  = false
      private_network                              = google_compute_network.main.self_link
      enable_private_path_for_google_cloud_services = true
    }
    database_flags {
      name  = "log_statement"
      value = "all"
    }
    database_flags {
      name  = "log_min_duration_statement"
      value = "1000"
    }
    insights_config {
      query_insights_enabled  = true
      query_plans_per_minute  = 5
      query_string_length     = 1024
      record_application_tags = true
      record_client_address   = true
    }
    maintenance_window {
      day          = 7
      hour         = 3
      update_track = "stable"
    }
  }
  
  deletion_protection = true
  depends_on = [google_service_networking_connection.private_vpc_connection]
}

# Private service connection for Cloud SQL
resource "google_compute_global_address" "private_ip_address" {
  name          = "${var.project_name}-private-ip-address"
  purpose       = "VPC_PEERING"
  address_type  = "INTERNAL"
  prefix_length = 16
  network       = google_compute_network.main.id
}

resource "google_service_networking_connection" "private_vpc_connection" {
  network                 = google_compute_network.main.id
  service                 = "servicenetworking.googleapis.com"
  reserved_peering_ranges = [google_compute_global_address.private_ip_address.name]
}

# Database and user creation
resource "google_sql_database" "metadata" {
  name      = "metadata"
  instance  = google_sql_database_instance.metadata_db.name
  charset   = "UTF8"
  collation = "en_US.UTF8"
}

resource "google_sql_user" "metadata_user" {
  name     = "metadata_user"
  instance = google_sql_database_instance.metadata_db.name
  password = random_password.metadata_user_password.result
}

resource "random_password" "metadata_user_password" {
  length  = 32
  special = true
}

# Store password in Secret Manager
resource "google_secret_manager_secret" "db_password" {
  secret_id = "${var.project_name}-db-password"
  
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "db_password_version" {
  secret      = google_secret_manager_secret.db_password.id
  secret_data = random_password.metadata_user_password.result
}

# Firestore for real-time document processing state
resource "google_firestore_database" "main" {
  project     = var.project_id
  name        = "(default)"
  location_id = var.region
  type        = "FIRESTORE_NATIVE"
  
  depends_on = [google_project_service.apis]
}

# Firestore indexes for efficient querying
resource "google_firestore_index" "document_status_index" {
  project    = var.project_id
  database   = google_firestore_database.main.name
  collection = "documents"
  
  fields {
    field_path = "status"
    order      = "ASCENDING"
  }
  
  fields {
    field_path = "created_at"
    order      = "DESCENDING"
  }
}

resource "google_firestore_index" "institution_analysis_index" {
  project    = var.project_id
  database   = google_firestore_database.main.name
  collection = "documents"
  
  fields {
    field_path = "institution"
    order      = "ASCENDING"
  }
  
  fields {
    field_path = "policy_domain"
    order      = "ASCENDING"
  }
  
  fields {
    field_path = "analysis_score"
    order      = "DESCENDING"
  }
}

resource "google_firestore_index" "processing_pipeline_index" {
  project    = var.project_id
  database   = google_firestore_database.main.name
  collection = "processing_jobs"
  
  fields {
    field_path = "pipeline_stage"
    order      = "ASCENDING"
  }
  
  fields {
    field_path = "priority"
    order      = "DESCENDING"
  }
  
  fields {
    field_path = "created_at"
    order      = "ASCENDING"
  }
}