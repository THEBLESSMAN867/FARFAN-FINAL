# Troubleshooting Guide - F.A.R.F.A.N 1.0

<div align="center">

[![Troubleshooting](https://img.shields.io/badge/troubleshooting-comprehensive-blue.svg)](#diagnostic-workflows)
[![Resolution](https://img.shields.io/badge/resolution-systematic-green.svg)](#issue-resolution-database)
[![Support](https://img.shields.io/badge/support-24x7-orange.svg)](#escalation-procedures)

*Comprehensive issue resolution workflows with systematic diagnostic procedures*

</div>

## 🎯 Troubleshooting Overview

This guide provides systematic approaches to diagnosing and resolving issues in the F.A.R.F.A.N system. All procedures follow a structured methodology with clear decision trees, escalation paths, and resolution verification steps.

### 🚦 Issue Severity Classification

| Severity | Definition | Response Time | Escalation |
|----------|------------|---------------|------------|
| **Critical** | System down, data loss, security breach | Immediate | Level 2 within 5min |
| **High** | Major functionality impaired | 1 hour | Level 2 within 30min |
| **Medium** | Minor functionality issues | 4 hours | Level 2 within 2 hours |
| **Low** | Cosmetic issues, documentation | 24 hours | Standard workflow |

## 🔍 Diagnostic Decision Tree

```mermaid
graph TD
    A[Issue Reported] --> B{System Accessible?}
    
    B -->|No| C[CRITICAL: System Down]
    B -->|Yes| D{Error Messages Present?}
    
    C --> E[Follow System Down Procedure]
    
    D -->|Yes| F{Error Type?}
    D -->|No| G[Performance Issue Workflow]
    
    F -->|5xx| H[Server Error Workflow]
    F -->|4xx| I[Client Error Workflow]
    F -->|Database| J[Database Issue Workflow]
    F -->|Processing| K[Processing Error Workflow]
    
    G --> L[Performance Diagnostic]
    H --> M[Server Diagnostic]
    I --> N[Client Diagnostic]
    J --> O[Database Diagnostic]
    K --> P[Processing Diagnostic]
    
    style C fill:#ffebee
    style E fill:#ffebee
```

## 🚨 Critical Issues Resolution

### System Down Procedure (SEV-1)

**Immediate Actions (0-2 minutes):**

```bash
#!/bin/bash
# Critical system down response
# Run immediately when system down alert triggers

echo "🚨 CRITICAL: System down response initiated at $(date)"

# 1. Verify system status
SYSTEM_STATUS=$(curl -s -o /dev/null -w "%{http_code}" https://api.farfan.gov.co/health)
echo "System HTTP status: $SYSTEM_STATUS"

if [ "$SYSTEM_STATUS" != "200" ]; then
    echo "❌ System confirmed down"
    
    # 2. Check Kubernetes pods
    echo "🔍 Checking pod status..."
    kubectl get pods -n farfan-production --field-selector=status.phase!=Running
    
    # 3. Check ingress and services
    kubectl get ingress -n farfan-production
    kubectl get services -n farfan-production
    
    # 4. Check recent deployments
    kubectl rollout history deployment/farfan-api -n farfan-production | tail -5
    
    # 5. Emergency rollback if recent deployment
    LAST_DEPLOYMENT=$(kubectl rollout history deployment/farfan-api -n farfan-production | tail -2 | head -1 | awk '{print $1}')
    echo "Last deployment revision: $LAST_DEPLOYMENT"
    
    read -p "Rollback to previous version? (y/N): " -n 1 -r
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        kubectl rollout undo deployment/farfan-api -n farfan-production
        echo "🔄 Rollback initiated"
    fi
else
    echo "✅ System responding normally"
fi
```

### Database Connection Issues (SEV-1)

```mermaid
graph TD
    A[Database Connection Failed] --> B{Connection Pool Exhausted?}
    B -->|Yes| C[Scale Connection Pool]
    B -->|No| D{Database Responding?}
    
    D -->|No| E[Check Database Status]
    D -->|Yes| F[Check Network Connectivity]
    
    E --> G{Database Instance Up?}
    G -->|No| H[Restart Database Instance]
    G -->|Yes| I[Check Database Locks]
    
    C --> J[Monitor Connection Recovery]
    F --> K[Check Firewall Rules]
    I --> L[Kill Long Running Queries]
    
    style A fill:#ffebee
    style H fill:#ffebee
```

**Database Diagnostic Script:**

```bash
#!/bin/bash
# Database connection troubleshooting

echo "🗄️ Database connection diagnostics"

# Check database connectivity
DB_STATUS=$(pg_isready -h $DB_HOST -p $DB_PORT -U $DB_USER)
echo "Database status: $DB_STATUS"

if [[ $DB_STATUS == *"accepting connections"* ]]; then
    echo "✅ Database is accepting connections"
    
    # Check connection pool
    CONNECTION_COUNT=$(psql -h $DB_HOST -U $DB_USER -t -c "SELECT count(*) FROM pg_stat_activity;")
    MAX_CONNECTIONS=$(psql -h $DB_HOST -U $DB_USER -t -c "SHOW max_connections;")
    
    echo "Current connections: $CONNECTION_COUNT"
    echo "Max connections: $MAX_CONNECTIONS"
    
    if [ "$CONNECTION_COUNT" -gt $(( MAX_CONNECTIONS * 80 / 100 )) ]; then
        echo "⚠️ Connection pool near capacity"
        
        # Show active connections
        psql -h $DB_HOST -U $DB_USER -c "
        SELECT 
            pid,
            usename,
            application_name,
            client_addr,
            state,
            query_start,
            now() - query_start as duration
        FROM pg_stat_activity 
        WHERE state = 'active'
        ORDER BY duration DESC;
        "
        
        # Kill long running queries (> 30 minutes)
        psql -h $DB_HOST -U $DB_USER -c "
        SELECT pg_terminate_backend(pid)
        FROM pg_stat_activity
        WHERE now() - query_start > interval '30 minutes'
        AND state = 'active'
        AND pid != pg_backend_pid();
        "
    fi
else
    echo "❌ Database not accepting connections"
    # Restart database connection handling
    kubectl rollout restart deployment/farfan-api -n farfan-production
fi
```

## 🛠️ Performance Issues

### High Latency Diagnostic

**Performance Investigation Workflow:**

```mermaid
graph TD
    A[High Latency Reported] --> B[Identify Latency Source]
    B --> C{Response Time > 1s?}
    
    C -->|Yes| D[Check Database Performance]
    C -->|No| E[Check Application Performance]
    
    D --> F[Analyze Slow Queries]
    F --> G[Optimize Query Performance]
    
    E --> H[Check Memory Usage]
    H --> I[Check CPU Usage]
    I --> J[Check GC Performance]
```

**Performance Diagnostic Script:**

```bash
#!/bin/bash
# Performance diagnostic tool

echo "📊 Performance diagnostic started at $(date)"

# 1. API Response Time Check
echo "1️⃣ Checking API response times..."
for endpoint in "/health" "/api/v1/status" "/docs"; do
    RESPONSE_TIME=$(curl -o /dev/null -s -w "%{time_total}" "https://api.farfan.gov.co$endpoint")
    echo "  $endpoint: ${RESPONSE_TIME}s"
done

# 2. Database Performance
echo "2️⃣ Checking database performance..."
psql -h $DB_HOST -U $DB_USER -c "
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

# 3. Kubernetes Resource Usage
echo "3️⃣ Checking resource usage..."
kubectl top pods -n farfan-production --sort-by=cpu
kubectl top pods -n farfan-production --sort-by=memory

# 4. Application Metrics
echo "4️⃣ Checking application metrics..."
METRICS=$(curl -s http://prometheus:9090/api/v1/query?query=rate\(http_requests_total\[5m\]\))
echo "Request rate: $METRICS"

# 5. Queue Status
echo "5️⃣ Checking processing queues..."
QUEUE_LENGTH=$(redis-cli -h redis llen processing_queue)
echo "Queue length: $QUEUE_LENGTH"

if [ "$QUEUE_LENGTH" -gt 50 ]; then
    echo "⚠️ High queue length detected"
    # Scale up workers
    kubectl scale deployment document-processor --replicas=10 -n farfan-production
fi
```

### Memory Issues

**Memory Leak Detection:**

```python
#!/usr/bin/env python3
"""
Memory usage diagnostic tool
"""

import psutil
import requests
import time
from datetime import datetime

def monitor_memory_usage(duration_minutes=10, interval_seconds=30):
    """Monitor memory usage over time"""
    print(f"🧠 Memory monitoring started for {duration_minutes} minutes")
    
    start_time = time.time()
    end_time = start_time + (duration_minutes * 60)
    
    memory_samples = []
    
    while time.time() < end_time:
        # Get system memory
        memory = psutil.virtual_memory()
        
        # Get pod memory usage
        try:
            response = requests.get(
                "http://prometheus:9090/api/v1/query",
                params={
                    "query": "container_memory_usage_bytes{pod=~'farfan-api.*'}"
                }
            )
            pod_memory = response.json()
        except Exception as e:
            pod_memory = {"error": str(e)}
        
        sample = {
            "timestamp": datetime.now(),
            "system_memory_percent": memory.percent,
            "system_memory_available": memory.available,
            "pod_memory": pod_memory
        }
        
        memory_samples.append(sample)
        
        print(f"📊 {sample['timestamp']}: System memory: {memory.percent}%")
        
        time.sleep(interval_seconds)
    
    # Analyze memory trend
    if len(memory_samples) > 1:
        start_memory = memory_samples[0]['system_memory_percent']
        end_memory = memory_samples[-1]['system_memory_percent']
        memory_increase = end_memory - start_memory
        
        print(f"📈 Memory change: {memory_increase:.1f}%")
        
        if memory_increase > 10:
            print("⚠️ Potential memory leak detected")
            return "memory_leak_suspected"
    
    return "normal"

if __name__ == "__main__":
    result = monitor_memory_usage()
    if result == "memory_leak_suspected":
        print("🚨 Triggering memory leak investigation...")
        # Additional investigation steps would go here
```

## 🔧 Processing Issues

### Document Processing Failures

**Processing Error Decision Tree:**

```mermaid
graph TD
    A[Processing Failed] --> B{Error Type?}
    
    B -->|OCR Error| C[Check OCR Service]
    B -->|PDF Error| D[Check PDF Format]
    B -->|Timeout Error| E[Check Resource Limits]
    B -->|Storage Error| F[Check GCS Access]
    
    C --> G[Restart OCR Service]
    D --> H[Validate PDF Structure]
    E --> I[Increase Timeout/Resources]
    F --> J[Check Service Account Permissions]
    
    G --> K[Retry Processing]
    H --> K
    I --> K
    J --> K
```

**Processing Diagnostic Script:**

```bash
#!/bin/bash
# Processing failure diagnostic

JOB_ID=$1
echo "🔍 Investigating processing failure for job: $JOB_ID"

# 1. Get job details
JOB_INFO=$(curl -s "https://api.farfan.gov.co/api/v1/jobs/$JOB_ID")
echo "Job info: $JOB_INFO"

# 2. Check processing logs
kubectl logs -n farfan-production -l app=document-processor --tail=100 | grep $JOB_ID

# 3. Check specific error patterns
ERROR_TYPE=""
if grep -q "OCR failed" <<< "$JOB_INFO"; then
    ERROR_TYPE="ocr"
elif grep -q "PDF parsing" <<< "$JOB_INFO"; then
    ERROR_TYPE="pdf"
elif grep -q "timeout" <<< "$JOB_INFO"; then
    ERROR_TYPE="timeout"
elif grep -q "storage" <<< "$JOB_INFO"; then
    ERROR_TYPE="storage"
fi

echo "Error type detected: $ERROR_TYPE"

case $ERROR_TYPE in
    "ocr")
        echo "🔧 OCR Error - Checking Tesseract service"
        kubectl exec -it deployment/document-processor -n farfan-production -- tesseract --version
        ;;
    "pdf")
        echo "🔧 PDF Error - Checking PDF validation"
        # PDF validation logic here
        ;;
    "timeout")
        echo "🔧 Timeout Error - Checking resource limits"
        kubectl describe pod -l app=document-processor -n farfan-production | grep -A5 "Limits:"
        ;;
    "storage")
        echo "🔧 Storage Error - Checking GCS access"
        kubectl exec -it deployment/document-processor -n farfan-production -- gsutil ls gs://farfan-documents/
        ;;
esac

# 4. Retry processing if error is transient
if [[ "$ERROR_TYPE" == "timeout" || "$ERROR_TYPE" == "storage" ]]; then
    echo "🔄 Retrying processing..."
    curl -X POST "https://api.farfan.gov.co/api/v1/jobs/$JOB_ID/retry"
fi
```

## 📊 Issue Resolution Database

### Common Issues & Solutions

| Issue Category | Symptoms | Root Cause | Solution | Prevention |
|----------------|----------|------------|----------|------------|
| **API Timeouts** | 504 errors, slow responses | Resource exhaustion | Scale pods, optimize queries | Resource monitoring |
| **Database Locks** | Hanging requests | Long transactions | Kill blocking queries | Query optimization |
| **Memory Leaks** | OOM kills, degrading performance | Unclosed connections | Restart services, fix code | Memory profiling |
| **OCR Failures** | Processing errors | Image quality issues | Preprocess images | Input validation |
| **Storage Issues** | Upload/download failures | Network or permissions | Check connectivity | Access monitoring |

### Error Code Reference

#### HTTP Error Codes

| Code | Meaning | Investigation Steps | Typical Resolution |
|------|---------|-------------------|-------------------|
| **500** | Internal Server Error | Check application logs | Restart service, investigate root cause |
| **502** | Bad Gateway | Check upstream services | Verify service health, restart if needed |
| **503** | Service Unavailable | Check resource limits | Scale resources, check dependencies |
| **504** | Gateway Timeout | Check processing time | Increase timeouts, optimize performance |

#### Application Error Codes

```python
# Application-specific error codes
ERROR_CODES = {
    "PDF001": {
        "description": "PDF parsing failed",
        "investigation": ["Check PDF format", "Validate file integrity"],
        "resolution": ["Use different parser", "Request new file"]
    },
    "OCR001": {
        "description": "OCR processing timeout",
        "investigation": ["Check image quality", "Verify Tesseract status"],
        "resolution": ["Increase timeout", "Preprocess image"]
    },
    "DB001": {
        "description": "Database connection timeout", 
        "investigation": ["Check connection pool", "Verify database status"],
        "resolution": ["Restart connection pool", "Scale database"]
    },
    "QUEUE001": {
        "description": "Processing queue overload",
        "investigation": ["Check queue length", "Monitor worker capacity"],
        "resolution": ["Scale workers", "Optimize processing"]
    }
}
```

## 🔍 Diagnostic Tools

### Health Check Script

```bash
#!/bin/bash
# Comprehensive system health check

echo "🏥 F.A.R.F.A.N System Health Check - $(date)"

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

health_check() {
    local service=$1
    local check_cmd=$2
    local expected=$3
    
    result=$(eval $check_cmd)
    if [[ $result == *"$expected"* ]]; then
        echo -e "${GREEN}✅ $service: HEALTHY${NC}"
        return 0
    else
        echo -e "${RED}❌ $service: UNHEALTHY${NC}"
        echo "   Expected: $expected"
        echo "   Got: $result"
        return 1
    fi
}

# API Health
health_check "API Gateway" \
    "curl -s https://api.farfan.gov.co/health | jq -r '.status'" \
    "healthy"

# Database Health
health_check "Database" \
    "pg_isready -h $DB_HOST -p $DB_PORT -U $DB_USER" \
    "accepting connections"

# Redis Health
health_check "Redis Cache" \
    "redis-cli -h $REDIS_HOST ping" \
    "PONG"

# Kubernetes Health
health_check "Kubernetes Pods" \
    "kubectl get pods -n farfan-production --field-selector=status.phase=Running | wc -l" \
    "3"

# Storage Health
health_check "GCS Storage" \
    "gsutil ls gs://farfan-documents/ | head -1" \
    "gs://"

# Processing Queue Health
QUEUE_LENGTH=$(redis-cli -h $REDIS_HOST llen processing_queue)
if [ "$QUEUE_LENGTH" -lt 50 ]; then
    echo -e "${GREEN}✅ Processing Queue: NORMAL ($QUEUE_LENGTH jobs)${NC}"
else
    echo -e "${YELLOW}⚠️ Processing Queue: HIGH ($QUEUE_LENGTH jobs)${NC}"
fi

echo
echo "🎯 Health check complete"
```

### Log Analysis Tool

```python
#!/usr/bin/env python3
"""
Log analysis tool for F.A.R.F.A.N system
"""

import re
import json
from datetime import datetime, timedelta
from collections import defaultdict, Counter

class LogAnalyzer:
    def __init__(self, log_file_path):
        self.log_file = log_file_path
        self.error_patterns = {
            'database_timeout': r'database.*timeout',
            'ocr_failure': r'OCR.*failed',
            'memory_error': r'OutOfMemoryError|MemoryError',
            'connection_refused': r'Connection refused',
            'rate_limit': r'rate limit exceeded'
        }
    
    def analyze_logs(self, hours_back=24):
        """Analyze logs from the last N hours"""
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        
        error_counts = Counter()
        error_timeline = defaultdict(list)
        
        with open(self.log_file, 'r') as f:
            for line in f:
                try:
                    # Parse log entry (assuming JSON format)
                    log_entry = json.loads(line)
                    log_time = datetime.fromisoformat(log_entry.get('timestamp', ''))
                    
                    if log_time < cutoff_time:
                        continue
                    
                    message = log_entry.get('message', '')
                    level = log_entry.get('level', '')
                    
                    # Check for error patterns
                    if level in ['ERROR', 'CRITICAL']:
                        for pattern_name, pattern in self.error_patterns.items():
                            if re.search(pattern, message, re.IGNORECASE):
                                error_counts[pattern_name] += 1
                                error_timeline[pattern_name].append(log_time)
                
                except (json.JSONDecodeError, ValueError):
                    # Skip malformed log entries
                    continue
        
        return {
            'error_counts': dict(error_counts),
            'error_timeline': dict(error_timeline),
            'analysis_period': f'{hours_back} hours',
            'total_errors': sum(error_counts.values())
        }
    
    def generate_report(self, analysis):
        """Generate human-readable report"""
        print(f"📋 Log Analysis Report - {analysis['analysis_period']}")
        print(f"Total errors found: {analysis['total_errors']}")
        print()
        
        if analysis['error_counts']:
            print("🔍 Error breakdown:")
            for error_type, count in analysis['error_counts'].items():
                print(f"  {error_type}: {count}")
            
            print("\n📊 Recommended actions:")
            self._suggest_actions(analysis['error_counts'])
        else:
            print("✅ No significant errors found in the analyzed period")
    
    def _suggest_actions(self, error_counts):
        """Suggest actions based on error patterns"""
        suggestions = {
            'database_timeout': "Consider scaling database or optimizing queries",
            'ocr_failure': "Check OCR service health and image quality",
            'memory_error': "Monitor memory usage and consider scaling pods",
            'connection_refused': "Check service connectivity and network policies",
            'rate_limit': "Review rate limiting configuration"
        }
        
        for error_type, count in error_counts.items():
            if count > 5:  # Threshold for concerning error frequency
                print(f"  🎯 {error_type} ({count} occurrences): {suggestions.get(error_type, 'Investigate further')}")

if __name__ == "__main__":
    analyzer = LogAnalyzer('/var/log/farfan/application.log')
    analysis = analyzer.analyze_logs(hours_back=24)
    analyzer.generate_report(analysis)
```

## 📞 Escalation Procedures

### Escalation Matrix

```mermaid
graph TD
    A[Issue Reported] --> B{Severity Level}
    
    B -->|Critical/High| C[Level 1: On-Call Engineer]
    B -->|Medium/Low| D[Level 1: Support Team]
    
    C --> E{Resolved in 30min?}
    D --> F{Resolved in 4hr?}
    
    E -->|No| G[Level 2: Senior Engineer]
    E -->|Yes| H[Document Resolution]
    
    F -->|No| G
    F -->|Yes| H
    
    G --> I{Resolved in 2hr?}
    I -->|No| J[Level 3: Engineering Manager]
    I -->|Yes| H
    
    J --> K{System Impact?}
    K -->|High| L[Incident Commander]
    K -->|Medium| M[Product Manager]
    
    style A fill:#e3f2fd
    style G fill:#fff3e0
    style J fill:#ffebee
    style L fill:#ffebee
```

### Contact Information

| Level | Role | Primary Contact | Secondary Contact | Response Time |
|-------|------|----------------|-------------------|---------------|
| **Level 1** | Support Engineer | Slack: @support-oncall | Email: support@farfan.gov.co | 15 minutes |
| **Level 2** | Senior Engineer | Slack: @senior-oncall | Phone: +1-555-0123 | 30 minutes |
| **Level 3** | Engineering Manager | Phone: +1-555-0124 | Slack: @eng-manager | 1 hour |
| **Level 4** | Incident Commander | Phone: +1-555-0125 | Email: incident@farfan.gov.co | Immediate |

### Incident Communication Template

```markdown
# Incident Report: [INCIDENT_ID]

**Status**: [INVESTIGATING/IDENTIFIED/MONITORING/RESOLVED]  
**Severity**: [CRITICAL/HIGH/MEDIUM/LOW]  
**Start Time**: [YYYY-MM-DD HH:MM UTC]  
**Duration**: [X hours Y minutes]

## Summary
Brief description of the incident and impact.

## Impact
- **Users Affected**: [Number/Percentage]
- **Services Affected**: [List of services]
- **Business Impact**: [Revenue/SLA impact]

## Timeline
- **HH:MM** - Issue first detected
- **HH:MM** - Investigation started
- **HH:MM** - Root cause identified
- **HH:MM** - Fix implemented
- **HH:MM** - System restored

## Root Cause
Detailed explanation of what caused the incident.

## Resolution
Steps taken to resolve the incident.

## Follow-up Actions
- [ ] Post-incident review scheduled
- [ ] Code changes required
- [ ] Process improvements identified
- [ ] Documentation updates needed

## Communication Channels
- Slack: #incidents
- Status Page: https://status.farfan.gov.co
- Support Email: support@farfan.gov.co
```

---

<div align="center">

**Troubleshooting Guide Complete** 🔧

[🏠 Return to Main Documentation](README.md) • [🛠️ Operations Manual](README-OPERATIONS.md) • [🔄 Maintenance Guide](README-MAINTENANCE.md)

</div>