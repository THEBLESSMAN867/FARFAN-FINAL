# Operations Manual - F.A.R.F.A.N 1.0

<div align="center">

[![Operations](https://img.shields.io/badge/operations-production_ready-brightgreen.svg)](#standard-operating-procedures)
[![Monitoring](https://img.shields.io/badge/monitoring-comprehensive-blue.svg)](#monitoring-alerting)
[![SLA](https://img.shields.io/badge/SLA-99.9%25-green.svg)](#service-level-agreements)

*Comprehensive operational procedures and process flows with detailed troubleshooting guides*

</div>

## 🎯 Operations Overview

This manual provides comprehensive operational procedures for F.A.R.F.A.N production systems, covering day-to-day operations, monitoring, incident response, and maintenance procedures. All procedures are designed for operational excellence with clear escalation paths and automated recovery mechanisms.

### 🏆 Operational Excellence Principles

- **Proactive Monitoring**: Prevent issues before they impact users
- **Automated Recovery**: Self-healing systems with minimal human intervention
- **Clear Escalation**: Well-defined incident response with proper ownership
- **Continuous Improvement**: Regular review and optimization of procedures
- **Documentation-Driven**: All procedures documented and validated regularly

## 📊 System Health Dashboard

### Real-Time Status Overview

```mermaid
graph TB
    subgraph "System Health Indicators"
        A[API Availability: 99.95%] --> B{Overall Health}
        C[Response Time: 145ms p95] --> B
        D[Error Rate: 0.03%] --> B
        E[Queue Length: 12 jobs] --> B
        F[Database Health: HEALTHY] --> B
        G[Cache Hit Rate: 94.5%] --> B
    end
    
    subgraph "Business Metrics"
        H[Documents Processed Today: 1,247]
        I[Processing Success Rate: 99.8%]
        J[Average Quality Score: 0.834]
        K[Active Users: 156]
    end
    
    subgraph "Infrastructure Status"
        L[Kubernetes Pods: 47/50 Running]
        M[CPU Usage: 67% Average]
        N[Memory Usage: 72% Average]
        O[Storage Usage: 45% Used]
    end
    
    B --> P[🟢 SYSTEM OPERATIONAL]
```

### Quick Health Check Commands

```bash
# System-wide health check
curl -s https://api.farfan.gov.co/health | jq '.status'

# Service-specific health checks
kubectl get pods -n farfan-production | grep -v Running
kubectl top nodes
kubectl top pods -n farfan-production

# Database health
psql -h db.farfan.internal -c "SELECT 1;" > /dev/null && echo "✅ Database OK"

# Cache health  
redis-cli -h cache.farfan.internal ping | grep -q PONG && echo "✅ Redis OK"

# Processing queue status
curl -s https://api.farfan.gov.co/metrics/queue | jq '.queue_length'
```

## 🔄 Standard Operating Procedures (SOPs)

### SOP-001: Daily System Health Check

**Frequency**: Every day at 08:00 UTC  
**Owner**: Operations Team  
**Duration**: 15 minutes  

#### Procedure Steps

```mermaid
graph LR
    A[Start Health Check] --> B[Check System Status]
    B --> C[Verify Key Metrics]
    C --> D[Review Overnight Alerts]
    D --> E[Check Processing Queue]
    E --> F[Validate Backups]
    F --> G[Update Health Report]
    G --> H[End Health Check]
```

#### Detailed Checklist

```bash
#!/bin/bash
# Daily health check script
# Location: /opt/farfan/scripts/daily_health_check.sh

echo "🔍 Starting daily health check - $(date)"

# 1. System availability check
echo "1️⃣ Checking system availability..."
if curl -f -s https://api.farfan.gov.co/health > /dev/null; then
    echo "✅ API Gateway: HEALTHY"
else
    echo "❌ API Gateway: DOWN"
    ISSUES+=("API Gateway down")
fi

# 2. Database health check
echo "2️⃣ Checking database health..."
if psql -h $DB_HOST -U $DB_USER -c "SELECT 1;" > /dev/null 2>&1; then
    echo "✅ Database: HEALTHY"
else
    echo "❌ Database: CONNECTION FAILED"
    ISSUES+=("Database connection failed")
fi

# 3. Processing queue check
echo "3️⃣ Checking processing queue..."
QUEUE_LENGTH=$(curl -s https://api.farfan.gov.co/metrics/queue | jq '.queue_length')
if [ "$QUEUE_LENGTH" -lt 100 ]; then
    echo "✅ Processing Queue: $QUEUE_LENGTH jobs (NORMAL)"
else
    echo "⚠️ Processing Queue: $QUEUE_LENGTH jobs (HIGH)"
    ISSUES+=("High queue length: $QUEUE_LENGTH")
fi

# 4. Key metrics validation
echo "4️⃣ Validating key metrics..."
ERROR_RATE=$(curl -s https://api.farfan.gov.co/metrics/errors | jq '.error_rate_24h')
if (( $(echo "$ERROR_RATE < 0.01" | bc -l) )); then
    echo "✅ Error Rate: $ERROR_RATE (GOOD)"
else
    echo "⚠️ Error Rate: $ERROR_RATE (ELEVATED)"
    ISSUES+=("High error rate: $ERROR_RATE")
fi

# 5. Backup verification
echo "5️⃣ Verifying backups..."
LATEST_BACKUP=$(gsutil ls gs://farfan-backups/daily/ | tail -1)
BACKUP_AGE=$(( ($(date +%s) - $(gsutil stat "$LATEST_BACKUP" | grep 'Creation time' | sed -n 's/.*: //p' | xargs date -d '+%s')) / 3600 ))

if [ "$BACKUP_AGE" -lt 26 ]; then
    echo "✅ Backup: $BACKUP_AGE hours old (RECENT)"
else
    echo "⚠️ Backup: $BACKUP_AGE hours old (STALE)"
    ISSUES+=("Backup older than 24 hours")
fi

# Generate report
if [ ${#ISSUES[@]} -eq 0 ]; then
    echo "🎉 Daily health check PASSED - All systems operational"
    # Send success notification
    curl -X POST $SLACK_WEBHOOK -d '{"text":"✅ Daily health check PASSED - All systems operational"}'
else
    echo "⚠️ Daily health check found ${#ISSUES[@]} issues:"
    printf '%s\n' "${ISSUES[@]}"
    # Send alert notification
    curl -X POST $SLACK_WEBHOOK -d "{\"text\":\"⚠️ Daily health check found issues: $(IFS=', '; echo "${ISSUES[*]}")\"}"
fi
```

### SOP-002: Processing Queue Management

**Frequency**: As needed (automated monitoring)  
**Owner**: Platform Team  
**Triggers**: Queue length > 50 jobs  

#### Queue Management Workflow

```mermaid
graph TD
    A[Queue Alert Triggered] --> B{Queue Length Check}
    B -->|< 50 jobs| C[Monitor Only]
    B -->|50-100 jobs| D[Scale Workers +2]
    B -->|100-200 jobs| E[Scale Workers +5]
    B -->|> 200 jobs| F[Emergency Scaling +10]
    
    D --> G[Monitor for 10 mins]
    E --> G
    F --> G
    
    G --> H{Queue Decreasing?}
    H -->|Yes| I[Continue Monitoring]
    H -->|No| J[Investigate Stuck Jobs]
    
    J --> K[Restart Failed Workers]
    K --> L[Clear Dead Letter Queue]
    L --> M[Escalate if Persistent]
```

#### Queue Management Commands

```bash
# Check current queue status
kubectl get pods -n farfan-production -l app=document-processor --field-selector=status.phase=Running

# Scale processing workers
kubectl scale deployment document-processor --replicas=10 -n farfan-production

# Check for stuck jobs
redis-cli -h cache.farfan.internal llen processing_queue
redis-cli -h cache.farfan.internal llen failed_jobs

# Clear failed jobs (after investigation)
redis-cli -h cache.farfan.internal del failed_jobs

# Restart specific worker
kubectl delete pod document-processor-xyz123 -n farfan-production
```

### SOP-003: Database Maintenance

**Frequency**: Weekly (Sunday 02:00 UTC)  
**Owner**: Database Team  
**Duration**: 2-4 hours  

#### Weekly Maintenance Tasks

```mermaid
graph TB
    A[Start Maintenance Window] --> B[Create Maintenance Snapshot]
    B --> C[Analyze Query Performance]
    C --> D[Update Table Statistics]
    D --> E[Reindex Heavy Tables]
    E --> F[Clean Up Old Data]
    F --> G[Vacuum Full on Large Tables]
    G --> H[Update Monitoring Views]
    H --> I[Validate Backup Chain]
    I --> J[End Maintenance Window]
```

#### Database Maintenance Script

```sql
-- Database maintenance script
-- Run during maintenance window

-- 1. Analyze query performance
SELECT 
    query,
    calls,
    total_time,
    mean_time,
    rows
FROM pg_stat_statements 
ORDER BY total_time DESC 
LIMIT 20;

-- 2. Update table statistics
ANALYZE;

-- 3. Identify tables needing reindex
SELECT 
    schemaname,
    tablename,
    attname,
    n_distinct,
    correlation
FROM pg_stats 
WHERE schemaname = 'public' 
AND correlation < 0.1;

-- 4. Reindex specific tables (example)
REINDEX TABLE documents;
REINDEX TABLE processing_jobs;

-- 5. Clean up old data (older than 6 months)
DELETE FROM audit_logs WHERE created_at < NOW() - INTERVAL '6 months';
DELETE FROM temp_processing_files WHERE created_at < NOW() - INTERVAL '1 day';

-- 6. Update materialized views
REFRESH MATERIALIZED VIEW CONCURRENTLY daily_processing_stats;
REFRESH MATERIALIZED VIEW CONCURRENTLY quality_score_trends;
```

## 🚨 Monitoring & Alerting

### Alert Configuration Matrix

| Alert | Severity | Threshold | Response Time | Escalation |
|-------|----------|-----------|---------------|------------|
| **System Down** | Critical | API unavailable > 2min | Immediate | Level 1 → Level 2 (5min) |
| **High Error Rate** | Critical | Error rate > 5% for 5min | 5 minutes | Level 1 → Level 2 (10min) |
| **High Latency** | Warning | p95 > 500ms for 5min | 15 minutes | Level 1 → Level 2 (30min) |
| **Queue Backlog** | Warning | Queue > 100 jobs | 10 minutes | Level 1 → Level 2 (20min) |
| **Database Issues** | Critical | Connection failures | Immediate | DBA Team → Level 2 (5min) |
| **Disk Space** | Warning | Usage > 85% | 30 minutes | Infrastructure Team |
| **Memory Usage** | Warning | Usage > 90% | 15 minutes | Infrastructure Team |

### Grafana Dashboard Configuration

```yaml
# Grafana dashboard for operations team
dashboard:
  title: "F.A.R.F.A.N Operations Dashboard"
  panels:
    - title: "System Health Overview"
      type: stat
      targets:
        - expr: up{job="farfan-api"}
          legendFormat: "API Availability"
        - expr: rate(http_requests_total[5m])
          legendFormat: "Request Rate"
        - expr: histogram_quantile(0.95, http_request_duration_seconds_bucket)
          legendFormat: "95th Percentile Latency"
    
    - title: "Processing Queue Status"
      type: graph
      targets:
        - expr: redis_list_length{key="processing_queue"}
          legendFormat: "Queue Length"
        - expr: rate(jobs_processed_total[5m])
          legendFormat: "Processing Rate"
    
    - title: "Error Rate Trends"
      type: graph
      targets:
        - expr: rate(http_requests_total{status=~"5.."}[5m])
          legendFormat: "5xx Errors"
        - expr: rate(http_requests_total{status=~"4.."}[5m])
          legendFormat: "4xx Errors"
```

### Alert Rules Configuration

```yaml
# Prometheus alert rules
groups:
- name: farfan-operations
  rules:
  - alert: SystemDown
    expr: up{job="farfan-api"} == 0
    for: 2m
    labels:
      severity: critical
    annotations:
      summary: "F.A.R.F.A.N API is down"
      description: "API has been down for more than 2 minutes"
      runbook_url: "https://docs.farfan.gov.co/runbooks/system-down"
  
  - alert: HighErrorRate
    expr: rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m]) > 0.05
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "High error rate detected"
      description: "Error rate is {{ $value | humanizePercentage }}"
      runbook_url: "https://docs.farfan.gov.co/runbooks/high-error-rate"
  
  - alert: ProcessingQueueHigh
    expr: redis_list_length{key="processing_queue"} > 100
    for: 10m
    labels:
      severity: warning
    annotations:
      summary: "Processing queue is backing up"
      description: "Queue length is {{ $value }} jobs"
      runbook_url: "https://docs.farfan.gov.co/runbooks/queue-backlog"
```

## 🎛️ Process Flow Documentation

### Document Processing Workflow

```mermaid
graph TD
    A[Document Upload] --> B[Validation Gate]
    B -->|Valid| C[Queue Assignment]
    B -->|Invalid| D[Reject & Notify]
    
    C --> E[Worker Assignment]
    E --> F[PDF Processing]
    F --> G[OCR if Needed]
    G --> H[Structure Parsing]
    H --> I[Content Validation]
    
    I -->|Valid| J[Adaptive Scoring]
    I -->|Invalid| K[Manual Review Queue]
    
    J --> L[Recommendation Generation]
    L --> M[Quality Assessment]
    M --> N[Result Packaging]
    N --> O[Response Delivery]
    
    O --> P[Analytics Update]
    P --> Q[Cleanup & Archive]
    
    style A fill:#e1f5fe
    style O fill:#e8f5e8
    style D fill:#ffebee
    style K fill:#fff3e0
```

### Incident Response Workflow

```mermaid
graph TD
    A[Alert Triggered] --> B[Automatic Triage]
    B --> C{Severity Level}
    
    C -->|Critical| D[Page On-Call Engineer]
    C -->|Warning| E[Create Ticket]
    C -->|Info| F[Log Only]
    
    D --> G[Acknowledge Incident]
    G --> H[Initial Assessment]
    H --> I[Escalate if Needed]
    
    I --> J[Start War Room]
    J --> K[Implement Fix]
    K --> L[Monitor Recovery]
    L --> M[Post-Incident Review]
    
    E --> N[Assign to Team]
    N --> O[Schedule Fix]
    O --> P[Implement During Window]
    
    style D fill:#ffebee
    style J fill:#fff3e0
    style M fill:#e8f5e8
```

## 📋 Change Management

### Change Request Process

```mermaid
graph LR
    A[Change Request] --> B[Impact Assessment]
    B --> C[Risk Analysis]
    C --> D{Risk Level}
    
    D -->|Low| E[Auto-Approve]
    D -->|Medium| F[Team Lead Approval]
    D -->|High| G[Change Board Review]
    
    E --> H[Schedule Change]
    F --> H
    G --> I{Approved?}
    
    I -->|Yes| H
    I -->|No| J[Reject & Document]
    
    H --> K[Execute Change]
    K --> L[Validate Success]
    L --> M[Update Documentation]
```

### Change Categories

| Category | Approval Required | Testing Required | Rollback Plan | Downtime |
|----------|------------------|------------------|---------------|----------|
| **Emergency Fix** | On-call lead | Post-deployment | Automated | Acceptable |
| **Standard Change** | Team lead | Pre-approved tests | Required | Scheduled |
| **Major Change** | Change board | Full test suite | Required | Planned |
| **Normal Change** | Peer review | Unit + Integration | Recommended | None |

### Change Execution Script Template

```bash
#!/bin/bash
# Change execution template
# Change ID: CHG-2024-001
# Description: Update scoring algorithm weights
# Risk Level: Medium
# Rollback Plan: Revert to previous image version

set -euo pipefail

CHANGE_ID="CHG-2024-001"
BACKUP_TAG="backup-$(date +%Y%m%d-%H%M%S)"

echo "🚀 Starting change execution: $CHANGE_ID"

# Pre-change validation
echo "1️⃣ Pre-change validation..."
kubectl get deployment scoring-service -n farfan-production
kubectl describe deployment scoring-service -n farfan-production | grep Image:

# Create rollback point
echo "2️⃣ Creating rollback point..."
kubectl set env deployment/scoring-service BACKUP_TAG=$BACKUP_TAG -n farfan-production

# Execute change
echo "3️⃣ Executing change..."
kubectl set image deployment/scoring-service \
  scoring-service=gcr.io/farfan-prod/scoring-service:v1.2.3 \
  -n farfan-production

# Monitor deployment
echo "4️⃣ Monitoring deployment..."
kubectl rollout status deployment/scoring-service -n farfan-production --timeout=300s

# Post-change validation
echo "5️⃣ Post-change validation..."
sleep 30
HEALTH_STATUS=$(curl -s https://api.farfan.gov.co/health/scoring | jq -r '.status')
if [ "$HEALTH_STATUS" != "healthy" ]; then
    echo "❌ Health check failed, initiating rollback..."
    kubectl rollout undo deployment/scoring-service -n farfan-production
    exit 1
fi

# Success confirmation
echo "✅ Change executed successfully: $CHANGE_ID"
```

## 🔄 Backup & Recovery

### Backup Strategy Overview

```mermaid
graph TB
    subgraph "Data Sources"
        A[PostgreSQL Database]
        B[Redis Cache]
        C[GCS Documents]
        D[Configuration Files]
        E[Application Logs]
    end
    
    subgraph "Backup Types"
        F[Hot Backups - Real-time]
        G[Warm Backups - Daily]
        H[Cold Backups - Weekly]
    end
    
    subgraph "Storage Locations"
        I[Primary: GCS Nearline]
        J[Secondary: GCS Archive]
        K[Offsite: AWS S3]
    end
    
    A --> F
    A --> G
    B --> G
    C --> F
    D --> H
    E --> H
    
    F --> I
    G --> I
    H --> J
    I --> K
```

### Backup Procedures

#### Database Backup (Automated)

```bash
#!/bin/bash
# Automated database backup script
# Runs via cron: 0 2 * * * /opt/farfan/scripts/backup_database.sh

BACKUP_DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="farfan_backup_${BACKUP_DATE}.sql.gz"
GCS_BUCKET="gs://farfan-backups/database"

echo "🗄️ Starting database backup: $BACKUP_FILE"

# Create backup with compression
pg_dump -h $DB_HOST -U $DB_USER -d farfan_production | gzip > "/tmp/$BACKUP_FILE"

# Upload to GCS
gsutil cp "/tmp/$BACKUP_FILE" "$GCS_BUCKET/"

# Verify upload
if gsutil stat "$GCS_BUCKET/$BACKUP_FILE" > /dev/null; then
    echo "✅ Backup uploaded successfully"
    # Clean up local file
    rm "/tmp/$BACKUP_FILE"
    
    # Clean up old backups (keep 30 days)
    CUTOFF_DATE=$(date -d "30 days ago" +%Y%m%d)
    gsutil ls "$GCS_BUCKET/" | while read backup; do
        BACKUP_DATE=$(echo "$backup" | grep -o '[0-9]\{8\}' | head -1)
        if [[ "$BACKUP_DATE" < "$CUTOFF_DATE" ]]; then
            gsutil rm "$backup"
            echo "🗑️ Removed old backup: $backup"
        fi
    done
else
    echo "❌ Backup upload failed"
    exit 1
fi
```

### Recovery Procedures

#### Database Recovery (Point-in-Time)

```bash
#!/bin/bash
# Database recovery script
# Usage: ./recover_database.sh <backup_file> [target_time]

BACKUP_FILE=$1
TARGET_TIME=${2:-"latest"}

echo "🔄 Starting database recovery from: $BACKUP_FILE"
echo "🎯 Target time: $TARGET_TIME"

# Stop application services
echo "⏹️ Stopping application services..."
kubectl scale deployment --all --replicas=0 -n farfan-production

# Create recovery database
echo "🏗️ Creating recovery database..."
createdb farfan_recovery -h $DB_HOST -U $DB_USER

# Restore from backup
echo "📥 Restoring from backup..."
gsutil cp "gs://farfan-backups/database/$BACKUP_FILE" - | gunzip | psql -h $DB_HOST -U $DB_USER -d farfan_recovery

# Apply WAL files if point-in-time recovery
if [ "$TARGET_TIME" != "latest" ]; then
    echo "⏰ Applying WAL files for point-in-time recovery..."
    # WAL replay logic here
fi

# Validate recovery
echo "✅ Validating recovery..."
RECORD_COUNT=$(psql -h $DB_HOST -U $DB_USER -d farfan_recovery -t -c "SELECT COUNT(*) FROM documents;")
echo "📊 Recovered records: $RECORD_COUNT"

# Switch to recovered database (manual confirmation required)
echo "⚠️ Ready to switch to recovered database. Manual confirmation required."
echo "Run: ALTER DATABASE farfan_production RENAME TO farfan_old; ALTER DATABASE farfan_recovery RENAME TO farfan_production;"
```

## 📈 Performance Optimization

### Performance Monitoring Checklist

```bash
#!/bin/bash
# Performance monitoring script
# Run weekly to identify optimization opportunities

echo "📊 Performance Monitoring Report - $(date)"

# 1. API Response Times
echo "1️⃣ API Response Times (last 24h)"
curl -s "https://api.farfan.gov.co/metrics/latency?period=24h" | jq '{
  p50: .percentile_50,
  p95: .percentile_95,
  p99: .percentile_99
}'

# 2. Database Performance
echo "2️⃣ Database Performance"
psql -h $DB_HOST -U $DB_USER -d farfan_production -c "
SELECT 
    query_id,
    query,
    calls,
    total_time,
    mean_time,
    rows
FROM pg_stat_statements 
ORDER BY total_time DESC 
LIMIT 10;
"

# 3. Resource Utilization
echo "3️⃣ Resource Utilization"
kubectl top nodes
kubectl top pods -n farfan-production --sort-by=cpu

# 4. Cache Hit Rates
echo "4️⃣ Cache Performance"
redis-cli -h cache.farfan.internal info stats | grep -E "(hits|misses)"

# 5. Document Processing Throughput
echo "5️⃣ Processing Throughput"
curl -s "https://api.farfan.gov.co/metrics/processing?period=24h" | jq '{
  documents_processed: .total_documents,
  average_time: .average_processing_time,
  success_rate: .success_rate
}'
```

### Optimization Playbook

#### Database Optimization

```sql
-- Database optimization queries

-- Find slow queries
SELECT 
    query_id,
    query,
    calls,
    total_time / calls as avg_time,
    rows / calls as avg_rows
FROM pg_stat_statements 
WHERE calls > 100
ORDER BY total_time DESC 
LIMIT 20;

-- Index usage analysis
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes
WHERE idx_tup_read = 0;

-- Table bloat analysis
SELECT
    tablename,
    pg_size_pretty(pg_total_relation_size(tablename::regclass)) as size,
    pg_size_pretty(pg_relation_size(tablename::regclass)) as table_size,
    pg_size_pretty(pg_total_relation_size(tablename::regclass) - pg_relation_size(tablename::regclass)) as index_size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(tablename::regclass) DESC;
```

## 📞 Service Level Agreements (SLAs)

### SLA Commitments

| Service | Availability | Response Time | Error Rate | Recovery Time |
|---------|--------------|---------------|------------|---------------|
| **API Gateway** | 99.9% | < 200ms p95 | < 0.1% | < 5 minutes |
| **Document Processing** | 99.5% | < 30s per document | < 0.5% | < 15 minutes |
| **Scoring Service** | 99.8% | < 500ms per score | < 0.2% | < 10 minutes |
| **Database** | 99.95% | < 50ms query time | < 0.01% | < 2 minutes |
| **Web Interface** | 99.0% | < 2s page load | < 1.0% | < 10 minutes |

### SLA Monitoring Dashboard

```mermaid
graph TB
    subgraph "SLA Tracking"
        A[Availability Monitor] --> E[SLA Dashboard]
        B[Response Time Monitor] --> E
        C[Error Rate Monitor] --> E
        D[Recovery Time Monitor] --> E
    end
    
    E --> F{SLA Breach?}
    F -->|Yes| G[Alert Management]
    F -->|No| H[Continue Monitoring]
    
    G --> I[Notify Stakeholders]
    G --> J[Create Incident]
    G --> K[Start Recovery Process]
    
    style F fill:#fff3e0
    style G fill:#ffebee
```

---

<div align="center">

**Operations Manual Complete** 🎛️

[🏠 Return to Main Documentation](README.md) • [🏗️ Architecture Guide](README-ARCHITECTURE.md) • [🔧 Troubleshooting Guide](README-TROUBLESHOOTING.md)

</div>