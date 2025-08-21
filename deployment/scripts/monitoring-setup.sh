#!/bin/bash
set -e

# Advanced Monitoring Setup Script for NLP Policy Analysis System
# This script creates additional monitoring resources and custom dashboards

PROJECT_ID=""
REGION="us-central1"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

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

# Get project ID
get_project_id() {
    if [ -z "$PROJECT_ID" ]; then
        PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
        if [ -z "$PROJECT_ID" ]; then
            log_error "PROJECT_ID not set and no default project configured"
            exit 1
        fi
    fi
    log_info "Using project: $PROJECT_ID"
}

# Create custom log-based metrics
create_log_metrics() {
    log_info "Creating custom log-based metrics..."
    
    # Document processing success rate
    gcloud logging metrics create document_processing_success_rate \
        --description="Rate of successful document processing" \
        --log-filter='resource.type="cloud_run_revision" jsonPayload.status="success" jsonPayload.operation="document_processing"' \
        --project=$PROJECT_ID || true
    
    # NLP model prediction latency
    gcloud logging metrics create nlp_prediction_latency \
        --description="Latency of NLP model predictions" \
        --log-filter='resource.type="cloud_run_revision" jsonPayload.prediction_latency_ms>0' \
        --value-extractor='EXTRACT(jsonPayload.prediction_latency_ms)' \
        --project=$PROJECT_ID || true
    
    # Institutional capacity analysis completion
    gcloud logging metrics create institutional_analysis_completion \
        --description="Completion of institutional capacity analysis" \
        --log-filter='resource.type="cloud_run_revision" jsonPayload.analysis_type="institutional_capacity" jsonPayload.status="completed"' \
        --project=$PROJECT_ID || true
    
    # BigQuery query performance
    gcloud logging metrics create bigquery_query_performance \
        --description="BigQuery query execution time for policy analysis" \
        --log-filter='resource.type="bigquery_project" protoPayload.methodName="jobservice.jobcompleted" protoPayload.serviceData.jobCompletedEvent.job.jobStatistics.totalProcessedBytes>0' \
        --value-extractor='EXTRACT(protoPayload.serviceData.jobCompletedEvent.job.jobStatistics.totalProcessedBytes)' \
        --project=$PROJECT_ID || true
    
    # Storage bucket data ingestion rate
    gcloud logging metrics create document_ingestion_rate \
        --description="Rate of document uploads to ingestion bucket" \
        --log-filter='resource.type="gcs_bucket" protoPayload.methodName="storage.objects.create"' \
        --project=$PROJECT_ID || true
    
    log_success "Custom log-based metrics created"
}

# Create advanced alert policies
create_alert_policies() {
    log_info "Creating advanced alert policies..."
    
    # Create alert policy for low document processing success rate
    cat > alert_policy_processing_success.json << EOF
{
  "displayName": "Low Document Processing Success Rate",
  "conditions": [
    {
      "displayName": "Low success rate condition",
      "conditionThreshold": {
        "filter": "metric.type=\"logging.googleapis.com/user/document_processing_success_rate\" resource.type=\"global\"",
        "comparison": "COMPARISON_LESS_THAN",
        "thresholdValue": 0.95,
        "duration": "300s",
        "aggregations": [
          {
            "alignmentPeriod": "300s",
            "perSeriesAligner": "ALIGN_RATE",
            "crossSeriesReducer": "REDUCE_MEAN"
          }
        ],
        "trigger": {
          "count": 1
        }
      }
    }
  ],
  "combiner": "OR",
  "enabled": true,
  "alertStrategy": {
    "autoClose": "1800s"
  }
}
EOF
    
    gcloud alpha monitoring policies create --policy-from-file=alert_policy_processing_success.json --project=$PROJECT_ID || true
    
    # Create alert policy for high NLP prediction latency
    cat > alert_policy_nlp_latency.json << EOF
{
  "displayName": "High NLP Prediction Latency",
  "conditions": [
    {
      "displayName": "High latency condition",
      "conditionThreshold": {
        "filter": "metric.type=\"logging.googleapis.com/user/nlp_prediction_latency\" resource.type=\"global\"",
        "comparison": "COMPARISON_GREATER_THAN",
        "thresholdValue": 10000,
        "duration": "300s",
        "aggregations": [
          {
            "alignmentPeriod": "300s",
            "perSeriesAligner": "ALIGN_MEAN",
            "crossSeriesReducer": "REDUCE_PERCENTILE_95"
          }
        ],
        "trigger": {
          "count": 1
        }
      }
    }
  ],
  "combiner": "OR",
  "enabled": true
}
EOF
    
    gcloud alpha monitoring policies create --policy-from-file=alert_policy_nlp_latency.json --project=$PROJECT_ID || true
    
    # Cleanup temporary files
    rm -f alert_policy_*.json
    
    log_success "Advanced alert policies created"
}

# Create custom dashboard for NLP processing insights
create_nlp_dashboard() {
    log_info "Creating NLP processing insights dashboard..."
    
    cat > nlp_dashboard.json << EOF
{
  "displayName": "NLP Policy Analysis - Processing Insights",
  "mosaicLayout": {
    "tiles": [
      {
        "width": 12,
        "height": 4,
        "widget": {
          "title": "Document Processing Pipeline Overview",
          "xyChart": {
            "dataSets": [
              {
                "timeSeriesQuery": {
                  "timeSeriesFilter": {
                    "filter": "metric.type=\"logging.googleapis.com/user/document_processing_success_rate\" resource.type=\"global\"",
                    "aggregation": {
                      "alignmentPeriod": "300s",
                      "perSeriesAligner": "ALIGN_RATE",
                      "crossSeriesReducer": "REDUCE_SUM"
                    }
                  }
                },
                "plotType": "LINE",
                "targetAxis": "Y1"
              },
              {
                "timeSeriesQuery": {
                  "timeSeriesFilter": {
                    "filter": "metric.type=\"logging.googleapis.com/user/document_ingestion_rate\" resource.type=\"global\"",
                    "aggregation": {
                      "alignmentPeriod": "300s",
                      "perSeriesAligner": "ALIGN_RATE",
                      "crossSeriesReducer": "REDUCE_SUM"
                    }
                  }
                },
                "plotType": "LINE",
                "targetAxis": "Y2"
              }
            ],
            "yAxis": {
              "label": "Success Rate",
              "scale": "LINEAR"
            },
            "y2Axis": {
              "label": "Ingestion Rate",
              "scale": "LINEAR"
            }
          }
        }
      },
      {
        "width": 6,
        "height": 4,
        "yPos": 4,
        "widget": {
          "title": "NLP Model Performance",
          "xyChart": {
            "dataSets": [
              {
                "timeSeriesQuery": {
                  "timeSeriesFilter": {
                    "filter": "metric.type=\"logging.googleapis.com/user/nlp_prediction_latency\" resource.type=\"global\"",
                    "aggregation": {
                      "alignmentPeriod": "300s",
                      "perSeriesAligner": "ALIGN_MEAN",
                      "crossSeriesReducer": "REDUCE_PERCENTILE_95"
                    }
                  }
                },
                "plotType": "LINE"
              }
            ],
            "yAxis": {
              "label": "Latency (ms)",
              "scale": "LINEAR"
            }
          }
        }
      },
      {
        "width": 6,
        "height": 4,
        "xPos": 6,
        "yPos": 4,
        "widget": {
          "title": "Institutional Analysis Completion Rate",
          "xyChart": {
            "dataSets": [
              {
                "timeSeriesQuery": {
                  "timeSeriesFilter": {
                    "filter": "metric.type=\"logging.googleapis.com/user/institutional_analysis_completion\" resource.type=\"global\"",
                    "aggregation": {
                      "alignmentPeriod": "300s",
                      "perSeriesAligner": "ALIGN_RATE",
                      "crossSeriesReducer": "REDUCE_SUM"
                    }
                  }
                },
                "plotType": "STACKED_AREA"
              }
            ],
            "yAxis": {
              "label": "Analyses per minute",
              "scale": "LINEAR"
            }
          }
        }
      },
      {
        "width": 12,
        "height": 4,
        "yPos": 8,
        "widget": {
          "title": "BigQuery Analytics Performance",
          "xyChart": {
            "dataSets": [
              {
                "timeSeriesQuery": {
                  "timeSeriesFilter": {
                    "filter": "metric.type=\"bigquery.googleapis.com/job/num_in_flight\" resource.type=\"bigquery_project\"",
                    "aggregation": {
                      "alignmentPeriod": "60s",
                      "perSeriesAligner": "ALIGN_MEAN"
                    }
                  }
                },
                "plotType": "LINE"
              }
            ],
            "yAxis": {
              "label": "Jobs in flight",
              "scale": "LINEAR"
            }
          }
        }
      }
    ]
  }
}
EOF
    
    gcloud monitoring dashboards create --config-from-file=nlp_dashboard.json --project=$PROJECT_ID || true
    rm -f nlp_dashboard.json
    
    log_success "NLP processing insights dashboard created"
}

# Create BigQuery monitoring queries
create_bigquery_monitoring() {
    log_info "Setting up BigQuery monitoring queries..."
    
    # Create scheduled query for daily processing summary
    cat > daily_processing_summary.sql << EOF
CREATE OR REPLACE TABLE \`$PROJECT_ID.policy_analysis.daily_processing_summary\`
PARTITION BY processing_date
AS
SELECT
  DATE(metric_timestamp) as processing_date,
  COUNT(DISTINCT document_id) as documents_processed,
  AVG(processing_time_ms) as avg_processing_time_ms,
  AVG(accuracy_score) as avg_accuracy_score,
  AVG(confidence_score) as avg_confidence_score,
  COUNT(CASE WHEN accuracy_score >= 0.9 THEN 1 END) / COUNT(*) * 100 as high_accuracy_percentage,
  SUM(resource_utilization.cpu_usage * processing_time_ms) / 1000 as total_cpu_seconds,
  SUM(resource_utilization.memory_usage * processing_time_ms) / (1000 * 1024 * 1024) as total_memory_gb_seconds
FROM
  \`$PROJECT_ID.policy_analysis.performance_metrics\`
WHERE
  DATE(metric_timestamp) = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
GROUP BY
  processing_date;
EOF
    
    bq query --use_legacy_sql=false < daily_processing_summary.sql || true
    
    # Create view for real-time monitoring
    cat > realtime_monitoring.sql << EOF
CREATE OR REPLACE VIEW \`$PROJECT_ID.policy_analysis.realtime_system_health\` AS
SELECT
  'document_processing' as metric_type,
  COUNT(*) as current_count,
  AVG(CASE WHEN processing_status = 'completed' THEN 1.0 ELSE 0.0 END) as success_rate,
  CURRENT_TIMESTAMP() as last_updated
FROM
  \`$PROJECT_ID.policy_analysis.document_metadata\`
WHERE
  upload_timestamp >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 1 HOUR)

UNION ALL

SELECT
  'nlp_analysis' as metric_type,
  COUNT(*) as current_count,
  AVG(confidence_score) as success_rate,
  CURRENT_TIMESTAMP() as last_updated
FROM
  \`$PROJECT_ID.policy_analysis.nlp_analysis_results\`
WHERE
  analysis_timestamp >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 1 HOUR);
EOF
    
    bq query --use_legacy_sql=false < realtime_monitoring.sql || true
    
    rm -f *.sql
    log_success "BigQuery monitoring queries set up"
}

# Set up Cloud Functions for custom monitoring
create_monitoring_functions() {
    log_info "Setting up Cloud Functions for custom monitoring..."
    
    # Create directory for function code
    mkdir -p monitoring_function
    cd monitoring_function
    
    # Create package.json
    cat > package.json << EOF
{
  "name": "nlp-monitoring-function",
  "version": "1.0.0",
  "main": "index.js",
  "dependencies": {
    "@google-cloud/functions-framework": "^3.0.0",
    "@google-cloud/monitoring": "^3.0.0",
    "@google-cloud/bigquery": "^6.0.0"
  }
}
EOF
    
    # Create monitoring function
    cat > index.js << EOF
const functions = require('@google-cloud/functions-framework');
const {Monitoring} = require('@google-cloud/monitoring');
const {BigQuery} = require('@google-cloud/bigquery');

const monitoring = new Monitoring.MetricServiceClient();
const bigquery = new BigQuery();

functions.cloudEvent('processMetrics', async (cloudEvent) => {
  const projectId = process.env.GOOGLE_CLOUD_PROJECT;
  
  try {
    // Query BigQuery for current metrics
    const query = \`
      SELECT 
        COUNT(*) as total_documents,
        AVG(confidence_score) as avg_confidence,
        COUNT(CASE WHEN accuracy_score >= 0.9 THEN 1 END) as high_accuracy_count
      FROM \`${projectId}.policy_analysis.performance_metrics\`
      WHERE DATE(metric_timestamp) = CURRENT_DATE()
    \`;
    
    const [rows] = await bigquery.query(query);
    const metrics = rows[0];
    
    // Send custom metrics to Cloud Monitoring
    const projectPath = monitoring.projectPath(projectId);
    
    const timeSeriesData = {
      interval: {
        endTime: {
          seconds: Date.now() / 1000,
        },
      },
      value: {
        doubleValue: metrics.avg_confidence || 0,
      },
    };
    
    const timeSeries = {
      metric: {
        type: 'custom.googleapis.com/nlp/daily_confidence_score',
      },
      resource: {
        type: 'global',
        labels: {
          project_id: projectId,
        },
      },
      points: [timeSeriesData],
    };
    
    await monitoring.createTimeSeries({
      name: projectPath,
      timeSeries: [timeSeries],
    });
    
    console.log('Custom metrics sent successfully');
  } catch (error) {
    console.error('Error processing metrics:', error);
  }
});
EOF
    
    # Deploy the function
    gcloud functions deploy nlp-monitoring-function \
        --gen2 \
        --runtime=nodejs18 \
        --region=$REGION \
        --source=. \
        --entry-point=processMetrics \
        --trigger-topic=nlp-monitoring-trigger \
        --project=$PROJECT_ID || true
    
    # Create Pub/Sub topic if it doesn't exist
    gcloud pubsub topics create nlp-monitoring-trigger --project=$PROJECT_ID || true
    
    # Create Cloud Scheduler job to trigger the function daily
    gcloud scheduler jobs create pubsub daily-metrics-collection \
        --schedule="0 6 * * *" \
        --topic=nlp-monitoring-trigger \
        --message-body='{"trigger":"daily-collection"}' \
        --location=$REGION \
        --project=$PROJECT_ID || true
    
    cd ..
    rm -rf monitoring_function
    
    log_success "Cloud Functions for monitoring set up"
}

# Main function
main() {
    log_info "Setting up advanced monitoring for NLP Policy Analysis system..."
    
    get_project_id
    create_log_metrics
    create_alert_policies
    create_nlp_dashboard
    create_bigquery_monitoring
    create_monitoring_functions
    
    log_success "Advanced monitoring setup completed successfully!"
    
    echo ""
    echo "Next steps:"
    echo "1. Check the Cloud Monitoring console for new dashboards and alerts"
    echo "2. Configure notification channels for alerts"
    echo "3. Review BigQuery views for analytical insights"
    echo "4. Set up external monitoring tools if needed"
}

# Run main function
main "$@"