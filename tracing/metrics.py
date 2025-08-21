"""
Custom metrics collection and SLO monitoring for microservices.
"""

import time
import logging
from typing import Dict, Optional, Any, List
from collections import defaultdict, deque
from dataclasses import dataclass, field
from threading import Lock

from opentelemetry import metrics
from opentelemetry.metrics import Histogram, Counter, Gauge

logger = logging.getLogger(__name__)


@dataclass
class SLOViolation:
    """Record of an SLO violation"""
    slo_name: str
    timestamp: float
    endpoint: str
    threshold_value: float
    actual_value: float
    severity: str
    correlation_id: Optional[str] = None


@dataclass 
class PerformanceMetrics:
    """Performance metrics for an endpoint"""
    request_count: int = 0
    error_count: int = 0
    total_duration_ms: float = 0.0
    min_duration_ms: float = float('inf')
    max_duration_ms: float = 0.0
    response_times: deque = field(default_factory=lambda: deque(maxlen=1000))
    
    @property
    def error_rate(self) -> float:
        return self.error_count / max(1, self.request_count)
    
    @property
    def avg_duration_ms(self) -> float:
        return self.total_duration_ms / max(1, self.request_count)
    
    @property
    def p95_duration_ms(self) -> float:
        if not self.response_times:
            return 0.0
        sorted_times = sorted(self.response_times)
        index = int(0.95 * len(sorted_times))
        return sorted_times[min(index, len(sorted_times) - 1)]
    
    @property
    def p99_duration_ms(self) -> float:
        if not self.response_times:
            return 0.0
        sorted_times = sorted(self.response_times)
        index = int(0.99 * len(sorted_times))
        return sorted_times[min(index, len(sorted_times) - 1)]


class MetricsCollector:
    """Comprehensive metrics collector for microservices"""
    
    def __init__(self, meter_name: str = "pdt-ingestion-metrics"):
        self.meter = metrics.get_meter(meter_name)
        self._setup_instruments()
        
        # Thread-safe storage for custom metrics
        self._lock = Lock()
        self._endpoint_metrics: Dict[str, PerformanceMetrics] = defaultdict(PerformanceMetrics)
        self._slo_violations: List[SLOViolation] = []
        self._custom_metrics: Dict[str, Any] = {}
    
    def _setup_instruments(self):
        """Setup OpenTelemetry metric instruments"""
        # Request metrics
        self.request_counter = self.meter.create_counter(
            name="http_requests_total",
            description="Total number of HTTP requests",
            unit="1"
        )
        
        self.request_duration = self.meter.create_histogram(
            name="http_request_duration_milliseconds",
            description="HTTP request duration in milliseconds",
            unit="ms"
        )
        
        self.error_counter = self.meter.create_counter(
            name="http_errors_total",
            description="Total number of HTTP errors",
            unit="1"
        )
        
        # Processing metrics
        self.processing_duration = self.meter.create_histogram(
            name="pdt_processing_duration_seconds",
            description="PDT processing duration in seconds",
            unit="s"
        )
        
        self.processing_counter = self.meter.create_counter(
            name="pdt_processing_total",
            description="Total number of PDT processing attempts",
            unit="1"
        )
        
        # OCR metrics
        self.ocr_duration = self.meter.create_histogram(
            name="ocr_processing_duration_milliseconds",
            description="OCR processing duration in milliseconds",
            unit="ms"
        )
        
        self.ocr_pages_counter = self.meter.create_counter(
            name="ocr_pages_processed_total",
            description="Total number of pages processed with OCR",
            unit="1"
        )
        
        # Table extraction metrics
        self.table_extraction_duration = self.meter.create_histogram(
            name="table_extraction_duration_milliseconds",
            description="Table extraction duration in milliseconds", 
            unit="ms"
        )
        
        self.tables_found_counter = self.meter.create_counter(
            name="tables_found_total",
            description="Total number of tables found",
            unit="1"
        )
        
        # Quality metrics
        self.quality_score_gauge = self.meter.create_gauge(
            name="document_quality_score",
            description="Document quality score (0-1)",
            unit="1"
        )
        
        # SLO metrics
        self.slo_violation_counter = self.meter.create_counter(
            name="slo_violations_total",
            description="Total number of SLO violations",
            unit="1"
        )
        
        # System metrics
        self.memory_usage_gauge = self.meter.create_gauge(
            name="memory_usage_bytes",
            description="Current memory usage in bytes",
            unit="By"
        )
        
        self.cpu_usage_gauge = self.meter.create_gauge(
            name="cpu_usage_percent",
            description="Current CPU usage percentage",
            unit="%"
        )
    
    def record_request_duration(
        self, 
        method: str, 
        path: str, 
        status_code: int, 
        duration_ms: float,
        correlation_id: Optional[str] = None
    ) -> None:
        """Record HTTP request duration"""
        labels = {
            "method": method,
            "path": path,
            "status_code": str(status_code)
        }
        
        # Record in OpenTelemetry
        self.request_duration.record(duration_ms, labels)
        
        # Update local metrics
        with self._lock:
            endpoint_key = f"{method} {path}"
            metrics = self._endpoint_metrics[endpoint_key]
            metrics.request_count += 1
            metrics.total_duration_ms += duration_ms
            metrics.min_duration_ms = min(metrics.min_duration_ms, duration_ms)
            metrics.max_duration_ms = max(metrics.max_duration_ms, duration_ms)
            metrics.response_times.append(duration_ms)
            
            if status_code >= 400:
                metrics.error_count += 1
    
    def increment_request_counter(self, method: str, path: str, status_code: int) -> None:
        """Increment request counter"""
        labels = {
            "method": method,
            "path": path,
            "status_code": str(status_code)
        }
        
        self.request_counter.add(1, labels)
    
    def increment_error_counter(
        self, 
        method: str, 
        path: str, 
        error_type: str,
        correlation_id: Optional[str] = None
    ) -> None:
        """Increment error counter"""
        labels = {
            "method": method,
            "path": path,
            "error_type": error_type
        }
        
        self.error_counter.add(1, labels)
    
    def record_throughput(self, endpoint: str) -> None:
        """Record throughput for an endpoint"""
        # This could be implemented with a more sophisticated throughput calculation
        # For now, we just use the request counter
        pass
    
    def record_pdt_processing_duration(
        self, 
        duration_seconds: float, 
        success: bool,
        municipal_context: Optional[Dict[str, Any]] = None
    ) -> None:
        """Record PDT processing duration and status"""
        labels = {
            "success": str(success).lower()
        }
        
        if municipal_context:
            labels["municipality"] = municipal_context.get("municipality_name", "unknown")
            labels["department"] = municipal_context.get("department", "unknown")
        
        self.processing_duration.record(duration_seconds, labels)
        self.processing_counter.add(1, labels)
    
    def record_ocr_metrics(self, duration_ms: float, pages_processed: int) -> None:
        """Record OCR processing metrics"""
        self.ocr_duration.record(duration_ms)
        self.ocr_pages_counter.add(pages_processed)
    
    def record_table_extraction_metrics(self, duration_ms: float, tables_found: int) -> None:
        """Record table extraction metrics"""
        self.table_extraction_duration.record(duration_ms)
        self.tables_found_counter.add(tables_found)
    
    def record_quality_score(self, score: float, document_type: str = "pdt") -> None:
        """Record document quality score"""
        labels = {"document_type": document_type}
        self.quality_score_gauge.set(score, labels)
    
    def record_slo_violation(
        self,
        slo_name: str,
        endpoint: str,
        threshold_value: float,
        actual_value: float,
        severity: str = "warning",
        correlation_id: Optional[str] = None
    ) -> None:
        """Record an SLO violation"""
        labels = {
            "slo_name": slo_name,
            "endpoint": endpoint,
            "severity": severity
        }
        
        self.slo_violation_counter.add(1, labels)
        
        # Store violation details
        violation = SLOViolation(
            slo_name=slo_name,
            timestamp=time.time(),
            endpoint=endpoint,
            threshold_value=threshold_value,
            actual_value=actual_value,
            severity=severity,
            correlation_id=correlation_id
        )
        
        with self._lock:
            self._slo_violations.append(violation)
            # Keep only recent violations (last 1000)
            if len(self._slo_violations) > 1000:
                self._slo_violations = self._slo_violations[-1000:]
    
    def record_system_metrics(self, memory_bytes: int, cpu_percent: float) -> None:
        """Record system resource metrics"""
        self.memory_usage_gauge.set(memory_bytes)
        self.cpu_usage_gauge.set(cpu_percent)
    
    def get_endpoint_metrics(self, endpoint: Optional[str] = None) -> Dict[str, PerformanceMetrics]:
        """Get performance metrics for endpoints"""
        with self._lock:
            if endpoint:
                return {endpoint: self._endpoint_metrics.get(endpoint, PerformanceMetrics())}
            return dict(self._endpoint_metrics)
    
    def get_recent_slo_violations(self, limit: int = 50) -> List[SLOViolation]:
        """Get recent SLO violations"""
        with self._lock:
            return self._slo_violations[-limit:] if self._slo_violations else []
    
    def get_error_rate(self, endpoint: Optional[str] = None, window_minutes: int = 5) -> float:
        """Calculate error rate for an endpoint or globally"""
        current_time = time.time()
        window_start = current_time - (window_minutes * 60)
        
        # This is a simplified implementation
        # In a real system, you'd want to use a time-series database
        with self._lock:
            if endpoint and endpoint in self._endpoint_metrics:
                metrics = self._endpoint_metrics[endpoint]
                return metrics.error_rate
            else:
                total_requests = sum(m.request_count for m in self._endpoint_metrics.values())
                total_errors = sum(m.error_count for m in self._endpoint_metrics.values())
                return total_errors / max(1, total_requests)
    
    def reset_metrics(self) -> None:
        """Reset all metrics (useful for testing)"""
        with self._lock:
            self._endpoint_metrics.clear()
            self._slo_violations.clear()
            self._custom_metrics.clear()


class SLOMonitor:
    """SLO monitoring and alerting system"""
    
    def __init__(
        self, 
        metrics_collector: MetricsCollector,
        response_time_p95_threshold_ms: float = 1000.0,
        response_time_p99_threshold_ms: float = 2000.0,
        error_rate_threshold: float = 0.05,
        availability_target: float = 0.999
    ):
        self.metrics_collector = metrics_collector
        self.response_time_p95_threshold_ms = response_time_p95_threshold_ms
        self.response_time_p99_threshold_ms = response_time_p99_threshold_ms
        self.error_rate_threshold = error_rate_threshold
        self.availability_target = availability_target
    
    def check_slo_compliance(self, endpoint: Optional[str] = None) -> Dict[str, Any]:
        """Check SLO compliance for endpoints"""
        endpoint_metrics = self.metrics_collector.get_endpoint_metrics(endpoint)
        results = {}
        
        for endpoint_name, metrics in endpoint_metrics.items():
            if metrics.request_count == 0:
                continue
                
            compliance = {
                "endpoint": endpoint_name,
                "request_count": metrics.request_count,
                "error_rate": metrics.error_rate,
                "p95_response_time_ms": metrics.p95_duration_ms,
                "p99_response_time_ms": metrics.p99_duration_ms,
                "violations": []
            }
            
            # Check error rate SLO
            if metrics.error_rate > self.error_rate_threshold:
                compliance["violations"].append({
                    "slo": "error_rate",
                    "threshold": self.error_rate_threshold,
                    "actual": metrics.error_rate,
                    "severity": "error" if metrics.error_rate > self.error_rate_threshold * 2 else "warning"
                })
            
            # Check P95 response time SLO
            if metrics.p95_duration_ms > self.response_time_p95_threshold_ms:
                compliance["violations"].append({
                    "slo": "response_time_p95",
                    "threshold": self.response_time_p95_threshold_ms,
                    "actual": metrics.p95_duration_ms,
                    "severity": "warning"
                })
            
            # Check P99 response time SLO
            if metrics.p99_duration_ms > self.response_time_p99_threshold_ms:
                compliance["violations"].append({
                    "slo": "response_time_p99",
                    "threshold": self.response_time_p99_threshold_ms,
                    "actual": metrics.p99_duration_ms,
                    "severity": "error"
                })
            
            compliance["compliant"] = len(compliance["violations"]) == 0
            results[endpoint_name] = compliance
        
        return results
    
    def generate_slo_report(self) -> Dict[str, Any]:
        """Generate comprehensive SLO compliance report"""
        compliance_results = self.check_slo_compliance()
        recent_violations = self.metrics_collector.get_recent_slo_violations()
        
        report = {
            "timestamp": time.time(),
            "global_compliance": all(r["compliant"] for r in compliance_results.values()),
            "endpoint_compliance": compliance_results,
            "recent_violations_count": len(recent_violations),
            "recent_violations": recent_violations,
            "summary": {
                "total_endpoints": len(compliance_results),
                "compliant_endpoints": sum(1 for r in compliance_results.values() if r["compliant"]),
                "violation_types": {}
            }
        }
        
        # Summarize violation types
        for result in compliance_results.values():
            for violation in result["violations"]:
                slo_type = violation["slo"]
                if slo_type not in report["summary"]["violation_types"]:
                    report["summary"]["violation_types"][slo_type] = 0
                report["summary"]["violation_types"][slo_type] += 1
        
        return report


class CustomMetrics:
    """Helper class for recording custom business metrics"""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics_collector = metrics_collector
    
    def record_pdt_complexity_score(self, score: float, municipality: str) -> None:
        """Record PDT complexity score"""
        labels = {"municipality": municipality}
        self.metrics_collector.meter.create_gauge(
            name="pdt_complexity_score",
            description="PDT document complexity score"
        ).set(score, labels)
    
    def record_adaptive_scoring_accuracy(self, accuracy: float, model_type: str) -> None:
        """Record adaptive scoring model accuracy"""
        labels = {"model_type": model_type}
        self.metrics_collector.meter.create_gauge(
            name="adaptive_scoring_accuracy",
            description="Adaptive scoring model accuracy"
        ).set(accuracy, labels)
    
    def increment_recommendation_counter(self, category: str, priority: str) -> None:
        """Increment recommendation generation counter"""
        labels = {"category": category, "priority": priority}
        self.metrics_collector.meter.create_counter(
            name="recommendations_generated_total",
            description="Total recommendations generated"
        ).add(1, labels)