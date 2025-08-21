"""
Prometheus metrics exporters and instrumentation for microservices.
"""

import time
import logging
from typing import Dict, List, Optional, Any, Callable, Union
from functools import wraps
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum

from prometheus_client import (
    Counter, Histogram, Gauge, Summary, Info,
    CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST,
    start_http_server, push_to_gateway, delete_from_gateway
)
from prometheus_client.multiprocess import MultiProcessCollector
from prometheus_client.parser import text_string_to_metric_families

logger = logging.getLogger(__name__)

class MetricType(str, Enum):
    """Types of Prometheus metrics"""
    COUNTER = "counter"
    HISTOGRAM = "histogram"
    GAUGE = "gauge"
    SUMMARY = "summary"
    INFO = "info"


@dataclass
class MetricDefinition:
    """Definition of a Prometheus metric"""
    name: str
    description: str
    metric_type: MetricType
    labels: List[str] = None
    buckets: List[float] = None  # For histograms
    objectives: Dict[float, float] = None  # For summaries
    
    def __post_init__(self):
        if self.labels is None:
            self.labels = []


class PrometheusExporter:
    """Centralized Prometheus metrics exporter"""
    
    def __init__(
        self,
        service_name: str,
        service_version: str = "1.0.0",
        registry: Optional[CollectorRegistry] = None,
        namespace: str = "",
        enable_multiprocess: bool = False
    ):
        self.service_name = service_name
        self.service_version = service_version
        self.namespace = namespace
        self.registry = registry or CollectorRegistry()
        self.enable_multiprocess = enable_multiprocess
        
        # Metric storage
        self.counters: Dict[str, Counter] = {}
        self.histograms: Dict[str, Histogram] = {}
        self.gauges: Dict[str, Gauge] = {}
        self.summaries: Dict[str, Summary] = {}
        self.infos: Dict[str, Info] = {}
        
        # Standard service metrics
        self._create_standard_metrics()
        
        # HTTP server for metrics endpoint
        self.http_server = None
        
        logger.info(f"Prometheus exporter initialized for service: {service_name}")
    
    def _create_standard_metrics(self) -> None:
        """Create standard service metrics"""
        standard_labels = ["service", "version"]
        
        # Service info
        self.register_metric(MetricDefinition(
            name="service_info",
            description="Service information",
            metric_type=MetricType.INFO,
            labels=standard_labels
        ))
        self.infos["service_info"].info({
            "service": self.service_name,
            "version": self.service_version
        })
        
        # Request metrics
        self.register_metric(MetricDefinition(
            name="http_requests_total",
            description="Total HTTP requests",
            metric_type=MetricType.COUNTER,
            labels=["service", "method", "endpoint", "status_code"]
        ))
        
        self.register_metric(MetricDefinition(
            name="http_request_duration_seconds",
            description="HTTP request duration in seconds",
            metric_type=MetricType.HISTOGRAM,
            labels=["service", "method", "endpoint", "status_code"],
            buckets=[0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0]
        ))
        
        self.register_metric(MetricDefinition(
            name="http_request_size_bytes",
            description="HTTP request size in bytes",
            metric_type=MetricType.HISTOGRAM,
            labels=["service", "method", "endpoint"],
            buckets=[64, 256, 1024, 4096, 16384, 65536, 262144, 1048576, 4194304]
        ))
        
        self.register_metric(MetricDefinition(
            name="http_response_size_bytes",
            description="HTTP response size in bytes",
            metric_type=MetricType.HISTOGRAM,
            labels=["service", "method", "endpoint"],
            buckets=[64, 256, 1024, 4096, 16384, 65536, 262144, 1048576, 4194304]
        ))
        
        # Service health metrics
        self.register_metric(MetricDefinition(
            name="service_up",
            description="Service availability (1 = up, 0 = down)",
            metric_type=MetricType.GAUGE,
            labels=["service"]
        ))
        self.gauges["service_up"].labels(service=self.service_name).set(1)
        
        # Error metrics
        self.register_metric(MetricDefinition(
            name="errors_total",
            description="Total number of errors",
            metric_type=MetricType.COUNTER,
            labels=["service", "error_type", "severity"]
        ))
    
    def register_metric(self, definition: MetricDefinition) -> None:
        """Register a new metric"""
        metric_name = f"{self.namespace}_{definition.name}" if self.namespace else definition.name
        
        try:
            if definition.metric_type == MetricType.COUNTER:
                metric = Counter(
                    metric_name,
                    definition.description,
                    definition.labels,
                    registry=self.registry
                )
                self.counters[definition.name] = metric
                
            elif definition.metric_type == MetricType.HISTOGRAM:
                metric = Histogram(
                    metric_name,
                    definition.description,
                    definition.labels,
                    buckets=definition.buckets,
                    registry=self.registry
                )
                self.histograms[definition.name] = metric
                
            elif definition.metric_type == MetricType.GAUGE:
                metric = Gauge(
                    metric_name,
                    definition.description,
                    definition.labels,
                    registry=self.registry
                )
                self.gauges[definition.name] = metric
                
            elif definition.metric_type == MetricType.SUMMARY:
                metric = Summary(
                    metric_name,
                    definition.description,
                    definition.labels,
                    registry=self.registry
                )
                self.summaries[definition.name] = metric
                
            elif definition.metric_type == MetricType.INFO:
                metric = Info(
                    metric_name,
                    definition.description,
                    registry=self.registry
                )
                self.infos[definition.name] = metric
            
            logger.debug(f"Registered metric: {metric_name}")
            
        except Exception as e:
            logger.error(f"Failed to register metric {metric_name}: {e}")
    
    def increment_counter(self, name: str, labels: Dict[str, str] = None, value: float = 1) -> None:
        """Increment a counter metric"""
        if name in self.counters:
            if labels:
                self.counters[name].labels(**labels).inc(value)
            else:
                self.counters[name].inc(value)
    
    def observe_histogram(self, name: str, value: float, labels: Dict[str, str] = None) -> None:
        """Observe a value in a histogram metric"""
        if name in self.histograms:
            if labels:
                self.histograms[name].labels(**labels).observe(value)
            else:
                self.histograms[name].observe(value)
    
    def set_gauge(self, name: str, value: float, labels: Dict[str, str] = None) -> None:
        """Set a gauge metric value"""
        if name in self.gauges:
            if labels:
                self.gauges[name].labels(**labels).set(value)
            else:
                self.gauges[name].set(value)
    
    def increment_gauge(self, name: str, value: float = 1, labels: Dict[str, str] = None) -> None:
        """Increment a gauge metric"""
        if name in self.gauges:
            if labels:
                self.gauges[name].labels(**labels).inc(value)
            else:
                self.gauges[name].inc(value)
    
    def observe_summary(self, name: str, value: float, labels: Dict[str, str] = None) -> None:
        """Observe a value in a summary metric"""
        if name in self.summaries:
            if labels:
                self.summaries[name].labels(**labels).observe(value)
            else:
                self.summaries[name].observe(value)
    
    def set_info(self, name: str, labels: Dict[str, str]) -> None:
        """Set info metric labels"""
        if name in self.infos:
            self.infos[name].info(labels)
    
    def record_http_request(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        duration_seconds: float,
        request_size_bytes: Optional[int] = None,
        response_size_bytes: Optional[int] = None
    ) -> None:
        """Record HTTP request metrics"""
        labels = {
            "service": self.service_name,
            "method": method,
            "endpoint": endpoint,
            "status_code": str(status_code)
        }
        
        # Request count
        self.increment_counter("http_requests_total", labels)
        
        # Request duration
        self.observe_histogram("http_request_duration_seconds", duration_seconds, labels)
        
        # Request/response sizes
        if request_size_bytes is not None:
            size_labels = {k: v for k, v in labels.items() if k != "status_code"}
            self.observe_histogram("http_request_size_bytes", request_size_bytes, size_labels)
        
        if response_size_bytes is not None:
            size_labels = {k: v for k, v in labels.items() if k != "status_code"}
            self.observe_histogram("http_response_size_bytes", response_size_bytes, size_labels)
    
    def record_error(self, error_type: str, severity: str = "error") -> None:
        """Record an error occurrence"""
        labels = {
            "service": self.service_name,
            "error_type": error_type,
            "severity": severity
        }
        self.increment_counter("errors_total", labels)
    
    def get_metrics(self) -> str:
        """Get metrics in Prometheus format"""
        if self.enable_multiprocess:
            registry = CollectorRegistry()
            MultiProcessCollector(registry)
            return generate_latest(registry)
        else:
            return generate_latest(self.registry).decode('utf-8')
    
    def start_metrics_server(self, port: int = 8000, addr: str = "0.0.0.0") -> None:
        """Start HTTP server for metrics endpoint"""
        try:
            if self.enable_multiprocess:
                # Use multiprocess registry
                registry = CollectorRegistry()
                MultiProcessCollector(registry)
            else:
                registry = self.registry
            
            self.http_server = start_http_server(port, addr, registry)
            logger.info(f"Metrics server started on {addr}:{port}")
        except Exception as e:
            logger.error(f"Failed to start metrics server: {e}")
    
    def push_to_gateway(
        self,
        gateway_url: str,
        job_name: Optional[str] = None,
        grouping_key: Optional[Dict[str, str]] = None
    ) -> None:
        """Push metrics to Prometheus Pushgateway"""
        try:
            job = job_name or self.service_name
            grouping = grouping_key or {"service": self.service_name}
            
            if self.enable_multiprocess:
                registry = CollectorRegistry()
                MultiProcessCollector(registry)
            else:
                registry = self.registry
            
            push_to_gateway(gateway_url, job=job, registry=registry, grouping_key=grouping)
            logger.debug(f"Pushed metrics to gateway: {gateway_url}")
        except Exception as e:
            logger.error(f"Failed to push metrics to gateway: {e}")
    
    def delete_from_gateway(
        self,
        gateway_url: str,
        job_name: Optional[str] = None,
        grouping_key: Optional[Dict[str, str]] = None
    ) -> None:
        """Delete metrics from Prometheus Pushgateway"""
        try:
            job = job_name or self.service_name
            grouping = grouping_key or {"service": self.service_name}
            
            delete_from_gateway(gateway_url, job=job, grouping_key=grouping)
            logger.debug(f"Deleted metrics from gateway: {gateway_url}")
        except Exception as e:
            logger.error(f"Failed to delete metrics from gateway: {e}")


# Decorators for automatic metrics collection

def track_requests(
    exporter: PrometheusExporter,
    endpoint_override: Optional[str] = None
):
    """Decorator to automatically track HTTP request metrics"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            endpoint = endpoint_override or func.__name__
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                # Extract status code from result if possible
                status_code = 200
                if hasattr(result, 'status_code'):
                    status_code = result.status_code
                elif isinstance(result, dict) and 'status_code' in result:
                    status_code = result['status_code']
                
                exporter.record_http_request(
                    method="POST",  # Default, should be detected from context
                    endpoint=endpoint,
                    status_code=status_code,
                    duration_seconds=duration
                )
                
                return result
                
            except Exception as e:
                duration = time.time() - start_time
                exporter.record_http_request(
                    method="POST",
                    endpoint=endpoint,
                    status_code=500,
                    duration_seconds=duration
                )
                exporter.record_error(type(e).__name__)
                raise
        
        return wrapper
    return decorator


def track_function_duration(
    exporter: PrometheusExporter,
    metric_name: str,
    labels: Optional[Dict[str, str]] = None
):
    """Decorator to track function execution duration"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                function_labels = labels or {}
                function_labels.update({
                    "function": func.__name__,
                    "service": exporter.service_name
                })
                
                exporter.observe_histogram(metric_name, duration, function_labels)
                return result
                
            except Exception as e:
                duration = time.time() - start_time
                error_labels = labels or {}
                error_labels.update({
                    "function": func.__name__,
                    "service": exporter.service_name,
                    "error": type(e).__name__
                })
                
                exporter.observe_histogram(metric_name, duration, error_labels)
                exporter.record_error(type(e).__name__)
                raise
        
        return wrapper
    return decorator


@contextmanager
def track_operation_duration(
    exporter: PrometheusExporter,
    metric_name: str,
    labels: Optional[Dict[str, str]] = None
):
    """Context manager to track operation duration"""
    start_time = time.time()
    
    try:
        yield
        duration = time.time() - start_time
        exporter.observe_histogram(metric_name, duration, labels)
    except Exception as e:
        duration = time.time() - start_time
        error_labels = (labels or {}).copy()
        error_labels["error"] = type(e).__name__
        exporter.observe_histogram(metric_name, duration, error_labels)
        exporter.record_error(type(e).__name__)
        raise


# Business Logic Metrics

class BusinessMetricsCollector:
    """Collector for business-specific metrics"""
    
    def __init__(self, exporter: PrometheusExporter):
        self.exporter = exporter
        self._setup_business_metrics()
    
    def _setup_business_metrics(self) -> None:
        """Setup business-specific metrics"""
        # Document processing metrics
        self.exporter.register_metric(MetricDefinition(
            name="documents_processed_total",
            description="Total number of documents processed",
            metric_type=MetricType.COUNTER,
            labels=["service", "document_type", "status"]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="document_processing_duration_seconds",
            description="Document processing duration in seconds",
            metric_type=MetricType.HISTOGRAM,
            labels=["service", "document_type"],
            buckets=[1, 5, 10, 30, 60, 120, 300, 600, 1200]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="document_size_bytes",
            description="Size of processed documents in bytes",
            metric_type=MetricType.HISTOGRAM,
            labels=["service", "document_type"],
            buckets=[1024, 10240, 102400, 1048576, 10485760, 52428800, 104857600]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="quality_score",
            description="Document quality score",
            metric_type=MetricType.HISTOGRAM,
            labels=["service", "document_type", "municipality"],
            buckets=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
        ))
        
        # Ray cluster metrics
        self.exporter.register_metric(MetricDefinition(
            name="ray_tasks_submitted_total",
            description="Total number of Ray tasks submitted",
            metric_type=MetricType.COUNTER,
            labels=["service", "task_type"]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="ray_task_duration_seconds",
            description="Ray task execution duration in seconds",
            metric_type=MetricType.HISTOGRAM,
            labels=["service", "task_type", "status"],
            buckets=[0.1, 0.5, 1, 5, 10, 30, 60, 120, 300]
        ))
    
    def record_document_processed(
        self,
        document_type: str,
        status: str,
        processing_duration: float,
        document_size: int,
        quality_score: Optional[float] = None,
        municipality: Optional[str] = None
    ) -> None:
        """Record document processing metrics"""
        base_labels = {
            "service": self.exporter.service_name,
            "document_type": document_type
        }
        
        # Document count
        count_labels = base_labels.copy()
        count_labels["status"] = status
        self.exporter.increment_counter("documents_processed_total", count_labels)
        
        # Processing duration
        self.exporter.observe_histogram("document_processing_duration_seconds", processing_duration, base_labels)
        
        # Document size
        self.exporter.observe_histogram("document_size_bytes", document_size, base_labels)
        
        # Quality score
        if quality_score is not None:
            quality_labels = base_labels.copy()
            if municipality:
                quality_labels["municipality"] = municipality
            self.exporter.observe_histogram("quality_score", quality_score, quality_labels)
    
    def record_ray_task(
        self,
        task_type: str,
        duration: float,
        status: str = "success"
    ) -> None:
        """Record Ray task metrics"""
        labels = {
            "service": self.exporter.service_name,
            "task_type": task_type
        }
        
        # Task count
        self.exporter.increment_counter("ray_tasks_submitted_total", labels)
        
        # Task duration
        duration_labels = labels.copy()
        duration_labels["status"] = status
        self.exporter.observe_histogram("ray_task_duration_seconds", duration, duration_labels)


# Factory function
def create_prometheus_exporter(
    service_name: str,
    service_version: str = "1.0.0",
    namespace: str = "",
    enable_multiprocess: bool = False
) -> PrometheusExporter:
    """Factory function to create Prometheus exporter"""
    return PrometheusExporter(
        service_name=service_name,
        service_version=service_version,
        namespace=namespace,
        enable_multiprocess=enable_multiprocess
    )