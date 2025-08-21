# Vertex AI configuration for NLP processing pipeline

# Vertex AI Workbench for model development and experimentation
resource "google_notebooks_instance" "nlp_workbench" {
  name         = "${var.project_name}-nlp-workbench"
  location     = var.zone
  machine_type = "n1-standard-4"
  
  vm_image {
    project      = "deeplearning-platform-release"
    image_family = "tf-ent-2-11-cu113-notebooks"
  }
  
  network = google_compute_network.main.self_link
  subnet  = google_compute_subnetwork.main.self_link
  
  no_public_ip    = true
  no_proxy_access = false
  
  metadata = {
    enable-oslogin = "true"
  }
  
  labels = {
    env     = var.env
    purpose = "nlp-development"
  }
}

# Vertex AI custom training job for model training
resource "google_vertex_ai_tensorboard" "nlp_tensorboard" {
  display_name = "${var.project_name}-nlp-tensorboard"
  description  = "Tensorboard for NLP model training and evaluation"
  region       = var.region
  
  labels = {
    env     = var.env
    purpose = "nlp-training"
  }
}

# Model registry for versioned models
resource "google_vertex_ai_model" "nlp_sentiment_model" {
  name         = "${var.project_name}-sentiment-model"
  display_name = "Policy Document Sentiment Analysis Model"
  description  = "Custom model for analyzing sentiment in policy documents"
  region       = var.region
  
  labels = {
    env           = var.env
    model_type    = "sentiment-analysis"
    domain        = "policy-documents"
  }
}

resource "google_vertex_ai_model" "nlp_entity_model" {
  name         = "${var.project_name}-entity-model"
  display_name = "Policy Document Entity Extraction Model"
  description  = "Custom model for extracting entities from policy documents"
  region       = var.region
  
  labels = {
    env           = var.env
    model_type    = "entity-extraction"
    domain        = "policy-documents"
  }
}

resource "google_vertex_ai_model" "institutional_capacity_model" {
  name         = "${var.project_name}-capacity-model"
  display_name = "Institutional Capacity Assessment Model"
  description  = "Custom model for assessing institutional capacity from policy documents"
  region       = var.region
  
  labels = {
    env           = var.env
    model_type    = "capacity-assessment"
    domain        = "institutional-analysis"
  }
}

# Vertex AI endpoints for real-time predictions
resource "google_vertex_ai_endpoint" "nlp_sentiment_endpoint" {
  name         = "${var.project_name}-sentiment-endpoint"
  display_name = "Sentiment Analysis Endpoint"
  description  = "Endpoint for real-time sentiment analysis of policy documents"
  region       = var.region
  
  labels = {
    env        = var.env
    model_type = "sentiment-analysis"
  }
}

resource "google_vertex_ai_endpoint" "nlp_entity_endpoint" {
  name         = "${var.project_name}-entity-endpoint"
  display_name = "Entity Extraction Endpoint"
  description  = "Endpoint for real-time entity extraction from policy documents"
  region       = var.region
  
  labels = {
    env        = var.env
    model_type = "entity-extraction"
  }
}

resource "google_vertex_ai_endpoint" "institutional_capacity_endpoint" {
  name         = "${var.project_name}-capacity-endpoint"
  display_name = "Institutional Capacity Assessment Endpoint"
  description  = "Endpoint for real-time institutional capacity assessment"
  region       = var.region
  
  labels = {
    env        = var.env
    model_type = "capacity-assessment"
  }
}

# Vertex AI feature store for ML features
resource "google_vertex_ai_featurestore" "nlp_features" {
  name     = "${var.project_name}-nlp-features"
  region   = var.region
  
  labels = {
    env     = var.env
    purpose = "nlp-features"
  }
  
  online_serving_config {
    fixed_node_count = 1
  }
  
  encryption_spec {
    kms_key_name = google_kms_crypto_key.vertex_ai_key.id
  }
}

# Feature store entity types
resource "google_vertex_ai_featurestore_entitytype" "document_features" {
  name         = "document_features"
  featurestore = google_vertex_ai_featurestore.nlp_features.id
  
  labels = {
    env         = var.env
    entity_type = "document"
  }
  
  monitoring_config {
    snapshot_analysis {
      disabled = false
      monitoring_interval_days = 1
    }
    
    categorical_threshold_config {
      value = 0.1
    }
    
    numerical_threshold_config {
      value = 0.1
    }
  }
}

# Document text features
resource "google_vertex_ai_featurestore_entitytype_feature" "document_text_length" {
  name       = "text_length"
  entitytype = google_vertex_ai_featurestore_entitytype.document_features.id
  
  value_type = "INT64"
  
  labels = {
    feature_type = "text_metrics"
  }
}

resource "google_vertex_ai_featurestore_entitytype_feature" "document_complexity_score" {
  name       = "complexity_score"
  entitytype = google_vertex_ai_featurestore_entitytype.document_features.id
  
  value_type = "DOUBLE"
  
  labels = {
    feature_type = "text_metrics"
  }
}

resource "google_vertex_ai_featurestore_entitytype_feature" "document_policy_domain" {
  name       = "policy_domain"
  entitytype = google_vertex_ai_featurestore_entitytype.document_features.id
  
  value_type = "STRING"
  
  labels = {
    feature_type = "categorical"
  }
}

# KMS key for Vertex AI encryption
resource "google_kms_key_ring" "vertex_ai_ring" {
  name     = "${var.project_name}-vertex-ai-ring"
  location = var.region
}

resource "google_kms_crypto_key" "vertex_ai_key" {
  name     = "${var.project_name}-vertex-ai-key"
  key_ring = google_kms_key_ring.vertex_ai_ring.id
  
  lifecycle {
    prevent_destroy = true
  }
}

# Batch prediction jobs for large-scale analysis
resource "google_vertex_ai_batch_prediction_job" "policy_analysis_batch" {
  display_name = "${var.project_name}-batch-policy-analysis"
  region       = var.region
  
  model = google_vertex_ai_model.nlp_sentiment_model.id
  
  input_config {
    instances_format = "jsonl"
    gcs_source {
      uris = ["gs://${google_storage_bucket.document_processed.name}/batch_input/*.jsonl"]
    }
  }
  
  output_config {
    predictions_format = "jsonl"
    gcs_destination {
      output_uri_prefix = "gs://${google_storage_bucket.document_processed.name}/batch_output/"
    }
  }
  
  labels = {
    env         = var.env
    job_type    = "batch_prediction"
    model_type  = "policy_analysis"
  }
}