# GKE Cluster for scalable NLP processing
resource "google_container_cluster" "nlp_cluster" {
  name     = "${var.project_name}-gke-cluster"
  location = var.zone
  
  remove_default_node_pool = true
  initial_node_count       = 1
  
  network    = google_compute_network.main.name
  subnetwork = google_compute_subnetwork.main.name
  
  ip_allocation_policy {
    cluster_secondary_range_name  = "gke-pods"
    services_secondary_range_name = "gke-services"
  }
  
  network_policy {
    enabled = true
  }
  
  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }
  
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
    
    gcp_filestore_csi_driver_config {
      enabled = true
    }
  }
  
  release_channel {
    channel = "REGULAR"
  }
  
  maintenance_policy {
    daily_maintenance_window {
      start_time = "03:00"
    }
  }
  
  master_auth {
    client_certificate_config {
      issue_client_certificate = false
    }
  }
  
  private_cluster_config {
    enable_private_nodes    = true
    enable_private_endpoint = false
    master_ipv4_cidr_block  = "10.3.0.0/28"
  }
}

# Primary node pool for general workloads
resource "google_container_node_pool" "primary_nodes" {
  name       = "${var.project_name}-primary-pool"
  location   = var.zone
  cluster    = google_container_cluster.nlp_cluster.name
  node_count = var.gke_node_count
  
  autoscaling {
    min_node_count = 1
    max_node_count = 10
  }
  
  management {
    auto_repair  = true
    auto_upgrade = true
  }
  
  node_config {
    preemptible  = false
    machine_type = "n1-standard-4"
    disk_size_gb = 100
    disk_type    = "pd-ssd"
    
    service_account = google_service_account.gke_node_sa.email
    oauth_scopes = [
      "https://www.googleapis.com/auth/cloud-platform"
    ]
    
    workload_metadata_config {
      mode = "GKE_METADATA"
    }
    
    labels = {
      env  = var.env
      tier = "primary"
    }
    
    tags = ["gke-node", "${var.project_name}-gke"]
  }
  
  upgrade_settings {
    max_surge       = 1
    max_unavailable = 0
  }
}

# GPU node pool for intensive NLP processing
resource "google_container_node_pool" "gpu_nodes" {
  name       = "${var.project_name}-gpu-pool"
  location   = var.zone
  cluster    = google_container_cluster.nlp_cluster.name
  node_count = 0
  
  autoscaling {
    min_node_count = 0
    max_node_count = 3
  }
  
  management {
    auto_repair  = true
    auto_upgrade = true
  }
  
  node_config {
    preemptible  = true
    machine_type = "n1-standard-4"
    disk_size_gb = 100
    disk_type    = "pd-ssd"
    
    guest_accelerator {
      type  = "nvidia-tesla-t4"
      count = 1
      gpu_driver_installation_config {
        gpu_driver_version = "INSTALLATION_DISABLED"
      }
    }
    
    service_account = google_service_account.gke_node_sa.email
    oauth_scopes = [
      "https://www.googleapis.com/auth/cloud-platform"
    ]
    
    workload_metadata_config {
      mode = "GKE_METADATA"
    }
    
    labels = {
      env  = var.env
      tier = "gpu"
    }
    
    tags = ["gke-node", "${var.project_name}-gke", "gpu"]
    
    taint {
      key    = "nvidia.com/gpu"
      value  = "true"
      effect = "NO_SCHEDULE"
    }
  }
  
  upgrade_settings {
    max_surge       = 1
    max_unavailable = 0
  }
}

# Cloud Run services for HTTP-based processing

# Document ingestion service
resource "google_cloud_run_v2_service" "document_ingestion" {
  name     = "${var.project_name}-document-ingestion"
  location = var.region
  
  template {
    max_instance_request_concurrency = 1000
    timeout                          = "300s"
    
    scaling {
      min_instance_count = 0
      max_instance_count = 100
    }
    
    containers {
      image = "gcr.io/${var.project_id}/${var.project_name}-document-ingestion:latest"
      
      resources {
        limits = {
          cpu    = var.cloud_run_cpu_limit
          memory = var.cloud_run_memory_limit
        }
        startup_cpu_boost = true
      }
      
      ports {
        container_port = 8080
      }
      
      env {
        name  = "PROJECT_ID"
        value = var.project_id
      }
      
      env {
        name  = "STORAGE_BUCKET"
        value = google_storage_bucket.document_ingestion.name
      }
      
      env {
        name  = "DATABASE_HOST"
        value = google_sql_database_instance.metadata_db.private_ip_address
      }
      
      env {
        name = "DATABASE_PASSWORD"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.db_password.secret_id
            version = "latest"
          }
        }
      }
    }
    
    service_account = google_service_account.cloud_run_sa.email
    
    vpc_access {
      connector = google_vpc_access_connector.main.id
    }
  }
  
  traffic {
    percent = 100
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
  }
  
  depends_on = [google_project_service.apis]
}

# NLP processing service
resource "google_cloud_run_v2_service" "nlp_processing" {
  name     = "${var.project_name}-nlp-processing"
  location = var.region
  
  template {
    max_instance_request_concurrency = 10
    timeout                          = "900s"
    
    scaling {
      min_instance_count = 1
      max_instance_count = 50
    }
    
    containers {
      image = "gcr.io/${var.project_id}/${var.project_name}-nlp-processing:latest"
      
      resources {
        limits = {
          cpu    = "4"
          memory = "8Gi"
        }
        startup_cpu_boost = true
      }
      
      ports {
        container_port = 8080
      }
      
      env {
        name  = "PROJECT_ID"
        value = var.project_id
      }
      
      env {
        name  = "VERTEX_AI_REGION"
        value = var.region
      }
      
      env {
        name  = "SENTIMENT_ENDPOINT"
        value = google_vertex_ai_endpoint.nlp_sentiment_endpoint.name
      }
      
      env {
        name  = "ENTITY_ENDPOINT"
        value = google_vertex_ai_endpoint.nlp_entity_endpoint.name
      }
      
      env {
        name  = "CAPACITY_ENDPOINT"
        value = google_vertex_ai_endpoint.institutional_capacity_endpoint.name
      }
    }
    
    service_account = google_service_account.cloud_run_sa.email
    
    vpc_access {
      connector = google_vpc_access_connector.main.id
    }
  }
  
  traffic {
    percent = 100
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
  }
  
  depends_on = [google_project_service.apis]
}

# Analysis API service
resource "google_cloud_run_v2_service" "analysis_api" {
  name     = "${var.project_name}-analysis-api"
  location = var.region
  
  template {
    max_instance_request_concurrency = 1000
    timeout                          = "300s"
    
    scaling {
      min_instance_count = 1
      max_instance_count = 100
    }
    
    containers {
      image = "gcr.io/${var.project_id}/${var.project_name}-analysis-api:latest"
      
      resources {
        limits = {
          cpu    = var.cloud_run_cpu_limit
          memory = var.cloud_run_memory_limit
        }
      }
      
      ports {
        container_port = 8080
      }
      
      env {
        name  = "PROJECT_ID"
        value = var.project_id
      }
      
      env {
        name  = "BIGQUERY_DATASET"
        value = google_bigquery_dataset.policy_analysis.dataset_id
      }
      
      env {
        name  = "DATABASE_HOST"
        value = google_sql_database_instance.metadata_db.private_ip_address
      }
    }
    
    service_account = google_service_account.cloud_run_sa.email
    
    vpc_access {
      connector = google_vpc_access_connector.main.id
    }
  }
  
  traffic {
    percent = 100
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
  }
  
  depends_on = [google_project_service.apis]
}

# VPC Connector for Cloud Run to VPC communication
resource "google_vpc_access_connector" "main" {
  name          = "${var.project_name}-vpc-connector"
  region        = var.region
  ip_cidr_range = "10.8.0.0/28"
  network       = google_compute_network.main.name
  
  min_instances = 2
  max_instances = 10
  
  machine_type = "e2-micro"
}