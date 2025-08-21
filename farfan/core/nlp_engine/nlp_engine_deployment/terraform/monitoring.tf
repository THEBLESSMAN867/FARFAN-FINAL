# Cloud Monitoring configuration for comprehensive system observability

# Notification channels
resource "google_monitoring_notification_channel" "email" {
  display_name = "Email Notification Channel"
  type         = "email"
  
  labels = {
    email_address = "admin@example.com" # Replace with actual email
  }
}

resource "google_monitoring_notification_channel" "slack" {
  display_name = "Slack Notification Channel"
  type         = "slack"
  
  labels = {
    channel_name = "#alerts"
    url          = "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK" # Replace with actual webhook
  }
  
  sensitive_labels {
    auth_token = "your-slack-token" # Replace with actual token
  }
}

# Alert policies for system health monitoring

# High error rate alert
resource "google_monitoring_alert_policy" "high_error_rate" {
  display_name = "High Error Rate - NLP Processing Services"
  combiner     = "OR"
  
  conditions {
    display_name = "High error rate condition"
    
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" resource.labels.service_name=~\"${var.project_name}-.*\""
      comparison      = "COMPARISON_GREATER_THAN"
      threshold_value = 0.05
      duration        = "300s"
      
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_RATE"
        cross_series_reducer = "REDUCE_MEAN"
        group_by_fields = ["resource.labels.service_name"]
      }
      
      trigger {
        count = 1
      }
    }
  }
  
  notification_channels = [
    google_monitoring_notification_channel.email.name,
    google_monitoring_notification_channel.slack.name
  ]
  
  alert_strategy {
    auto_close = "1800s"
  }
}

# High latency alert
resource "google_monitoring_alert_policy" "high_latency" {
  display_name = "High Latency - NLP Processing Services"
  combiner     = "OR"
  
  conditions {
    display_name = "High latency condition"
    
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" metric.type=\"run.googleapis.com/request_latencies\""
      comparison      = "COMPARISON_GREATER_THAN"
      threshold_value = 5000
      duration        = "300s"
      
      aggregations {
        alignment_period     = "60s"
        per_series_aligner   = "ALIGN_DELTA"
        cross_series_reducer = "REDUCE_PERCENTILE_95"
        group_by_fields     = ["resource.labels.service_name"]
      }
      
      trigger {
        count = 1
      }
    }
  }
  
  notification_channels = [
    google_monitoring_notification_channel.email.name
  ]
}

# Database connection alert
resource "google_monitoring_alert_policy" "database_connections" {
  display_name = "High Database Connections"
  combiner     = "OR"
  
  conditions {
    display_name = "High database connections condition"
    
    condition_threshold {
      filter          = "resource.type=\"cloudsql_database\" resource.labels.database_id=~\".*${google_sql_database_instance.metadata_db.name}\""
      comparison      = "COMPARISON_GREATER_THAN"
      threshold_value = 80
      duration        = "300s"
      
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }
  
  notification_channels = [
    google_monitoring_notification_channel.email.name
  ]
}

# Storage bucket quota alert
resource "google_monitoring_alert_policy" "storage_quota" {
  display_name = "Storage Bucket Usage Alert"
  combiner     = "OR"
  
  conditions {
    display_name = "High storage usage condition"
    
    condition_threshold {
      filter          = "resource.type=\"gcs_bucket\""
      comparison      = "COMPARISON_GREATER_THAN"
      threshold_value = 85
      duration        = "600s"
      
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }
  
  notification_channels = [
    google_monitoring_notification_channel.email.name
  ]
}

# Vertex AI endpoint availability
resource "google_monitoring_alert_policy" "vertex_ai_availability" {
  display_name = "Vertex AI Endpoint Availability"
  combiner     = "OR"
  
  conditions {
    display_name = "Vertex AI endpoint down"
    
    condition_threshold {
      filter          = "resource.type=\"aiplatform.googleapis.com/Endpoint\""
      comparison      = "COMPARISON_LESS_THAN"
      threshold_value = 0.99
      duration        = "300s"
      
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_RATE"
        cross_series_reducer = "REDUCE_MEAN"
      }
    }
  }
  
  notification_channels = [
    google_monitoring_notification_channel.email.name,
    google_monitoring_notification_channel.slack.name
  ]
}

# Custom dashboards for system monitoring
resource "google_monitoring_dashboard" "nlp_system_overview" {
  dashboard_json = jsonencode({
    displayName = "NLP Policy Analysis System Overview"
    
    mosaicLayout = {
      tiles = [
        {
          width = 6
          height = 4
          widget = {
            title = "Cloud Run Request Rate"
            xyChart = {
              dataSets = [
                {
                  timeSeriesQuery = {
                    timeSeriesFilter = {
                      filter = "resource.type=\"cloud_run_revision\" metric.type=\"run.googleapis.com/request_count\""
                      aggregation = {
                        alignmentPeriod = "60s"
                        perSeriesAligner = "ALIGN_RATE"
                        crossSeriesReducer = "REDUCE_SUM"
                        groupByFields = ["resource.labels.service_name"]
                      }
                    }
                  }
                  plotType = "LINE"
                }
              ]
              timeshiftDuration = "0s"
              yAxis = {
                label = "Requests/sec"
                scale = "LINEAR"
              }
            }
          }
        },
        {
          width = 6
          height = 4
          xPos = 6
          widget = {
            title = "Cloud Run Error Rate"
            xyChart = {
              dataSets = [
                {
                  timeSeriesQuery = {
                    timeSeriesFilter = {
                      filter = "resource.type=\"cloud_run_revision\" metric.type=\"run.googleapis.com/request_count\" metric.labels.response_code_class!=\"2xx\""
                      aggregation = {
                        alignmentPeriod = "60s"
                        perSeriesAligner = "ALIGN_RATE"
                        crossSeriesReducer = "REDUCE_SUM"
                        groupByFields = ["resource.labels.service_name"]
                      }
                    }
                  }
                  plotType = "LINE"
                }
              ]
            }
          }
        },
        {
          width = 12
          height = 4
          yPos = 4
          widget = {
            title = "Database Performance"
            xyChart = {
              dataSets = [
                {
                  timeSeriesQuery = {
                    timeSeriesFilter = {
                      filter = "resource.type=\"cloudsql_database\" metric.type=\"cloudsql.googleapis.com/database/up\""
                      aggregation = {
                        alignmentPeriod = "60s"
                        perSeriesAligner = "ALIGN_MEAN"
                      }
                    }
                  }
                  plotType = "LINE"
                },
                {
                  timeSeriesQuery = {
                    timeSeriesFilter = {
                      filter = "resource.type=\"cloudsql_database\" metric.type=\"cloudsql.googleapis.com/database/postgresql/num_backends\""
                      aggregation = {
                        alignmentPeriod = "60s"
                        perSeriesAligner = "ALIGN_MEAN"
                      }
                    }
                  }
                  plotType = "LINE"
                }
              ]
            }
          }
        },
        {
          width = 6
          height = 4
          yPos = 8
          widget = {
            title = "Storage Usage"
            xyChart = {
              dataSets = [
                {
                  timeSeriesQuery = {
                    timeSeriesFilter = {
                      filter = "resource.type=\"gcs_bucket\" metric.type=\"storage.googleapis.com/storage/total_bytes\""
                      aggregation = {
                        alignmentPeriod = "300s"
                        perSeriesAligner = "ALIGN_MEAN"
                        crossSeriesReducer = "REDUCE_SUM"
                        groupByFields = ["resource.labels.bucket_name"]
                      }
                    }
                  }
                  plotType = "STACKED_AREA"
                }
              ]
            }
          }
        },
        {
          width = 6
          height = 4
          xPos = 6
          yPos = 8
          widget = {
            title = "Vertex AI Predictions"
            xyChart = {
              dataSets = [
                {
                  timeSeriesQuery = {
                    timeSeriesFilter = {
                      filter = "resource.type=\"aiplatform.googleapis.com/Endpoint\" metric.type=\"aiplatform.googleapis.com/prediction/online/prediction_count\""
                      aggregation = {
                        alignmentPeriod = "60s"
                        perSeriesAligner = "ALIGN_RATE"
                        crossSeriesReducer = "REDUCE_SUM"
                        groupByFields = ["resource.labels.endpoint_id"]
                      }
                    }
                  }
                  plotType = "LINE"
                }
              ]
            }
          }
        }
      ]
    }
  })
}

# Performance metrics dashboard
resource "google_monitoring_dashboard" "performance_metrics" {
  dashboard_json = jsonencode({
    displayName = "NLP Processing Performance Metrics"
    
    mosaicLayout = {
      tiles = [
        {
          width = 12
          height = 6
          widget = {
            title = "Document Processing Pipeline Performance"
            xyChart = {
              dataSets = [
                {
                  timeSeriesQuery = {
                    timeSeriesFilter = {
                      filter = "resource.type=\"cloud_run_revision\" metric.type=\"run.googleapis.com/request_latencies\""
                      aggregation = {
                        alignmentPeriod = "60s"
                        perSeriesAligner = "ALIGN_DELTA"
                        crossSeriesReducer = "REDUCE_PERCENTILE_95"
                        groupByFields = ["resource.labels.service_name"]
                      }
                    }
                  }
                  plotType = "LINE"
                }
              ]
            }
          }
        },
        {
          width = 6
          height = 4
          yPos = 6
          widget = {
            title = "BigQuery Job Performance"
            xyChart = {
              dataSets = [
                {
                  timeSeriesQuery = {
                    timeSeriesFilter = {
                      filter = "resource.type=\"bigquery_project\" metric.type=\"bigquery.googleapis.com/job/num_in_flight\""
                      aggregation = {
                        alignmentPeriod = "60s"
                        perSeriesAligner = "ALIGN_MEAN"
                      }
                    }
                  }
                  plotType = "LINE"
                }
              ]
            }
          }
        },
        {
          width = 6
          height = 4
          xPos = 6
          yPos = 6
          widget = {
            title = "GKE Cluster Resource Usage"
            xyChart = {
              dataSets = [
                {
                  timeSeriesQuery = {
                    timeSeriesFilter = {
                      filter = "resource.type=\"k8s_node\" metric.type=\"kubernetes.io/node/cpu/allocatable_utilization\""
                      aggregation = {
                        alignmentPeriod = "60s"
                        perSeriesAligner = "ALIGN_MEAN"
                        crossSeriesReducer = "REDUCE_MEAN"
                      }
                    }
                  }
                  plotType = "LINE"
                }
              ]
            }
          }
        }
      ]
    }
  })
}

# Service Level Objectives (SLOs)
resource "google_monitoring_slo" "document_processing_availability" {
  service = google_monitoring_service.document_processing_service.service_id
  
  display_name = "Document Processing Service Availability"
  
  request_based_sli {
    good_total_ratio {
      good_service_filter  = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"${var.project_name}-document-ingestion\" metric.type=\"run.googleapis.com/request_count\" metric.labels.response_code_class=\"2xx\""
      total_service_filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=\"${var.project_name}-document-ingestion\" metric.type=\"run.googleapis.com/request_count\""
    }
  }
  
  goal {
    performance_goal = 0.995
    period          = "2592000s" # 30 days
  }
}

resource "google_monitoring_service" "document_processing_service" {
  service_id   = "document-processing-service"
  display_name = "Document Processing Service"
}

# Uptime checks for external endpoints
resource "google_monitoring_uptime_check_config" "document_ingestion_uptime" {
  display_name = "Document Ingestion Service Uptime"
  timeout      = "10s"
  period       = "300s"
  
  http_check {
    use_ssl         = true
    path            = "/health"
    port            = 443
    request_method  = "GET"
  }
  
  monitored_resource {
    type = "uptime_url"
    labels = {
      project_id = var.project_id
      host       = google_cloud_run_v2_service.document_ingestion.uri
    }
  }
  
  content_matchers {
    content = "OK"
    matcher = "CONTAINS_STRING"
  }
}

# Log-based metrics for custom monitoring
resource "google_logging_metric" "document_processing_errors" {
  name   = "document_processing_errors"
  filter = "resource.type=\"cloud_run_revision\" resource.labels.service_name=~\"${var.project_name}-.*\" severity>=ERROR"
  
  label_extractors = {
    service_name = "EXTRACT(resource.labels.service_name)"
    error_type   = "EXTRACT(jsonPayload.error_type)"
  }
  
  metric_descriptor {
    metric_kind = "COUNTER"
    value_type  = "INT64"
    display_name = "Document Processing Errors"
  }
}