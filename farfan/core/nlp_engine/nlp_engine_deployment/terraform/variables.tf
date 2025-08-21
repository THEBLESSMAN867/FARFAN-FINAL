variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "project_name" {
  description = "Name prefix for resources"
  type        = string
  default     = "nlp-policy-analysis"
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "us-central1"
}

variable "zone" {
  description = "GCP zone"
  type        = string
  default     = "us-central1-a"
}

variable "env" {
  description = "Environment (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "gke_node_count" {
  description = "Number of GKE nodes"
  type        = number
  default     = 3
}

variable "cloud_run_cpu_limit" {
  description = "CPU limit for Cloud Run services"
  type        = string
  default     = "2"
}

variable "cloud_run_memory_limit" {
  description = "Memory limit for Cloud Run services"
  type        = string
  default     = "4Gi"
}

variable "database_tier" {
  description = "Cloud SQL instance tier"
  type        = string
  default     = "db-n1-standard-2"
}

variable "bigquery_location" {
  description = "BigQuery dataset location"
  type        = string
  default     = "US"
}