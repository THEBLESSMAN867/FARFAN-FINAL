"""
Service Level Objectives (SLO) and Service Level Indicators (SLI) 
implementation with specific thresholds for latency, availability, and error rates.
"""

import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import statistics
from collections import deque, defaultdict

from .prometheus_exporter import PrometheusExporter, MetricDefinition, MetricType

logger = logging.getLogger(__name__)

class SLOStatus(str, Enum):
    """SLO compliance status"""
    HEALTHY = "healthy"
    AT_RISK = "at_risk" 
    VIOLATED = "violated"
    NO_DATA = "no_data"


class SLIMetricType(str, Enum):
    """Types of SLI metrics"""
    AVAILABILITY = "availability"
    LATENCY = "latency"
    ERROR_RATE = "error_rate"
    THROUGHPUT = "throughput"
    QUALITY = "quality"
    CUSTOM = "custom"


@dataclass
class SLIThreshold:
    """SLI threshold configuration"""
    metric_type: SLIMetricType
    target_value: float  # Target SLI value (e.g., 0.99 for 99% availability)
    warning_threshold: float  # Warning threshold (e.g., 0.98 for 98%)
    critical_threshold: float  # Critical threshold (e.g., 0.95 for 95%)
    measurement_window: timedelta = field(default_factory=lambda: timedelta(minutes=5))
    evaluation_period: timedelta = field(default_factory=lambda: timedelta(hours=1))
    
    def evaluate_status(self, current_value: float) -> SLOStatus:
        """Evaluate SLO status based on current value"""
        if current_value >= self.target_value:
            return SLOStatus.HEALTHY
        elif current_value >= self.warning_threshold:
            return SLOStatus.AT_RISK
        elif current_value >= self.critical_threshold:
            return SLOStatus.VIOLATED
        else:
            return SLOStatus.VIOLATED


@dataclass 
class SLOConfiguration:
    """Service Level Objective configuration"""
    slo_id: str
    name: str
    description: str
    service_name: str
    sli_threshold: SLIThreshold
    
    # Time-based configuration
    evaluation_window: timedelta = field(default_factory=lambda: timedelta(hours=1))
    error_budget_period: timedelta = field(default_factory=lambda: timedelta(days=30))
    
    # Alerting configuration
    alert_on_warning: bool = True
    alert_on_violation: bool = True
    alert_cooldown: timedelta = field(default_factory=lambda: timedelta(minutes=15))
    
    # Tags and metadata
    tags: Dict[str, str] = field(default_factory=dict)
    owner: str = ""
    priority: str = "medium"


class SLICollector:
    """Collector for Service Level Indicators"""
    
    def __init__(self, exporter: PrometheusExporter):
        self.exporter = exporter
        self._data_windows: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self._setup_sli_metrics()
    
    def _setup_sli_metrics(self) -> None:
        """Setup SLI metrics in Prometheus"""
        # Availability metrics
        self.exporter.register_metric(MetricDefinition(
            name="sli_availability",
            description="Service availability SLI",
            metric_type=MetricType.GAUGE,
            labels=["service", "endpoint", "window"]
        ))
        
        # Latency metrics
        self.exporter.register_metric(MetricDefinition(
            name="sli_latency_percentile",
            description="Service latency percentiles SLI",
            metric_type=MetricType.GAUGE,
            labels=["service", "endpoint", "percentile", "window"]
        ))
        
        # Error rate metrics
        self.exporter.register_metric(MetricDefinition(
            name="sli_error_rate",
            description="Service error rate SLI",
            metric_type=MetricType.GAUGE,
            labels=["service", "endpoint", "window"]
        ))
        
        # Throughput metrics
        self.exporter.register_metric(MetricDefinition(
            name="sli_throughput",
            description="Service throughput SLI",
            metric_type=MetricType.GAUGE,
            labels=["service", "endpoint", "window"]
        ))
        
        # Quality metrics (business-specific)
        self.exporter.register_metric(MetricDefinition(
            name="sli_quality_score",
            description="Service quality score SLI",
            metric_type=MetricType.GAUGE,
            labels=["service", "quality_metric", "window"]
        ))
        
        # SLO compliance metrics
        self.exporter.register_metric(MetricDefinition(
            name="slo_status",
            description="SLO compliance status (1=healthy, 0.5=at_risk, 0=violated)",
            metric_type=MetricType.GAUGE,
            labels=["service", "slo_name", "slo_id"]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="error_budget_remaining",
            description="Remaining error budget as ratio (0-1)",
            metric_type=MetricType.GAUGE,
            labels=["service", "slo_name", "slo_id"]
        ))
    
    def record_request_success(
        self,
        endpoint: str,
        latency_seconds: float,
        timestamp: Optional[datetime] = None
    ) -> None:
        """Record a successful request"""
        ts = timestamp or datetime.now()
        
        self._data_windows[f"{endpoint}_requests"].append({
            'timestamp': ts,
            'success': True,
            'latency': latency_seconds
        })
    
    def record_request_failure(
        self,
        endpoint: str,
        error_type: str,
        latency_seconds: float,
        timestamp: Optional[datetime] = None
    ) -> None:
        """Record a failed request"""
        ts = timestamp or datetime.now()
        
        self._data_windows[f"{endpoint}_requests"].append({
            'timestamp': ts,
            'success': False,
            'error_type': error_type,
            'latency': latency_seconds
        })
    
    def record_quality_metric(
        self,
        metric_name: str,
        value: float,
        timestamp: Optional[datetime] = None
    ) -> None:
        """Record a quality metric value"""
        ts = timestamp or datetime.now()
        
        self._data_windows[f"quality_{metric_name}"].append({
            'timestamp': ts,
            'value': value
        })
    
    def calculate_availability_sli(
        self,
        endpoint: str,
        window: timedelta = timedelta(minutes=5)
    ) -> float:
        """Calculate availability SLI for an endpoint"""
        cutoff_time = datetime.now() - window
        requests = self._data_windows[f"{endpoint}_requests"]
        
        recent_requests = [
            req for req in requests 
            if req['timestamp'] >= cutoff_time
        ]
        
        if not recent_requests:
            return 1.0  # No data means 100% available
        
        successful_requests = sum(1 for req in recent_requests if req['success'])
        availability = successful_requests / len(recent_requests)
        
        # Update Prometheus metric
        self.exporter.set_gauge("sli_availability", availability, {
            "service": self.exporter.service_name,
            "endpoint": endpoint,
            "window": f"{window.total_seconds()}s"
        })
        
        return availability
    
    def calculate_latency_sli(
        self,
        endpoint: str,
        percentiles: List[float] = [50.0, 95.0, 99.0, 99.9],
        window: timedelta = timedelta(minutes=5)
    ) -> Dict[float, float]:
        """Calculate latency percentiles SLI for an endpoint"""
        cutoff_time = datetime.now() - window
        requests = self._data_windows[f"{endpoint}_requests"]
        
        recent_requests = [
            req for req in requests 
            if req['timestamp'] >= cutoff_time and req['success']
        ]
        
        if not recent_requests:
            return {p: 0.0 for p in percentiles}
        
        latencies = [req['latency'] for req in recent_requests]
        latency_percentiles = {}
        
        for percentile in percentiles:
            value = statistics.quantiles(latencies, n=100)[int(percentile)] if len(latencies) > 1 else latencies[0]
            latency_percentiles[percentile] = value
            
            # Update Prometheus metric
            self.exporter.set_gauge("sli_latency_percentile", value, {
                "service": self.exporter.service_name,
                "endpoint": endpoint,
                "percentile": f"p{percentile}",
                "window": f"{window.total_seconds()}s"
            })
        
        return latency_percentiles
    
    def calculate_error_rate_sli(
        self,
        endpoint: str,
        window: timedelta = timedelta(minutes=5)
    ) -> float:
        """Calculate error rate SLI for an endpoint"""
        cutoff_time = datetime.now() - window
        requests = self._data_windows[f"{endpoint}_requests"]
        
        recent_requests = [
            req for req in requests 
            if req['timestamp'] >= cutoff_time
        ]
        
        if not recent_requests:
            return 0.0  # No data means 0% error rate
        
        failed_requests = sum(1 for req in recent_requests if not req['success'])
        error_rate = failed_requests / len(recent_requests)
        
        # Update Prometheus metric
        self.exporter.set_gauge("sli_error_rate", error_rate, {
            "service": self.exporter.service_name,
            "endpoint": endpoint,
            "window": f"{window.total_seconds()}s"
        })
        
        return error_rate
    
    def calculate_throughput_sli(
        self,
        endpoint: str,
        window: timedelta = timedelta(minutes=5)
    ) -> float:
        """Calculate throughput (requests per second) SLI for an endpoint"""
        cutoff_time = datetime.now() - window
        requests = self._data_windows[f"{endpoint}_requests"]
        
        recent_requests = [
            req for req in requests 
            if req['timestamp'] >= cutoff_time
        ]
        
        throughput = len(recent_requests) / window.total_seconds()
        
        # Update Prometheus metric
        self.exporter.set_gauge("sli_throughput", throughput, {
            "service": self.exporter.service_name,
            "endpoint": endpoint,
            "window": f"{window.total_seconds()}s"
        })
        
        return throughput
    
    def calculate_quality_sli(
        self,
        metric_name: str,
        window: timedelta = timedelta(minutes=5),
        aggregation: str = "average"
    ) -> float:
        """Calculate quality metric SLI"""
        cutoff_time = datetime.now() - window
        values = self._data_windows[f"quality_{metric_name}"]
        
        recent_values = [
            val['value'] for val in values 
            if val['timestamp'] >= cutoff_time
        ]
        
        if not recent_values:
            return 0.0
        
        if aggregation == "average":
            quality_sli = statistics.mean(recent_values)
        elif aggregation == "median":
            quality_sli = statistics.median(recent_values)
        elif aggregation == "min":
            quality_sli = min(recent_values)
        elif aggregation == "max":
            quality_sli = max(recent_values)
        else:
            quality_sli = statistics.mean(recent_values)
        
        # Update Prometheus metric
        self.exporter.set_gauge("sli_quality_score", quality_sli, {
            "service": self.exporter.service_name,
            "quality_metric": metric_name,
            "window": f"{window.total_seconds()}s"
        })
        
        return quality_sli


class SLOMonitor:
    """Monitor and evaluate Service Level Objectives"""
    
    def __init__(self, sli_collector: SLICollector):
        self.sli_collector = sli_collector
        self.slo_configurations: Dict[str, SLOConfiguration] = {}
        self.slo_violations: Dict[str, List[datetime]] = defaultdict(list)
        self.last_alert_time: Dict[str, datetime] = {}
    
    def register_slo(self, config: SLOConfiguration) -> None:
        """Register a new SLO configuration"""
        self.slo_configurations[config.slo_id] = config
        logger.info(f"Registered SLO: {config.name} ({config.slo_id})")
    
    def evaluate_slo(self, slo_id: str) -> Optional[SLOStatus]:
        """Evaluate a specific SLO"""
        if slo_id not in self.slo_configurations:
            logger.warning(f"SLO configuration not found: {slo_id}")
            return None
        
        config = self.slo_configurations[slo_id]
        current_sli = self._calculate_current_sli(config)
        
        if current_sli is None:
            return SLOStatus.NO_DATA
        
        status = config.sli_threshold.evaluate_status(current_sli)
        
        # Update Prometheus metrics
        status_value = {
            SLOStatus.HEALTHY: 1.0,
            SLOStatus.AT_RISK: 0.5,
            SLOStatus.VIOLATED: 0.0,
            SLOStatus.NO_DATA: -1.0
        }[status]
        
        self.sli_collector.exporter.set_gauge("slo_status", status_value, {
            "service": config.service_name,
            "slo_name": config.name,
            "slo_id": slo_id
        })
        
        # Calculate and update error budget
        error_budget = self._calculate_error_budget(config, current_sli)
        self.sli_collector.exporter.set_gauge("error_budget_remaining", error_budget, {
            "service": config.service_name,
            "slo_name": config.name,
            "slo_id": slo_id
        })
        
        # Handle violations and alerts
        if status == SLOStatus.VIOLATED:
            self._handle_slo_violation(config, current_sli)
        elif status == SLOStatus.AT_RISK and config.alert_on_warning:
            self._handle_slo_warning(config, current_sli)
        
        return status
    
    def evaluate_all_slos(self) -> Dict[str, SLOStatus]:
        """Evaluate all registered SLOs"""
        results = {}
        for slo_id in self.slo_configurations:
            results[slo_id] = self.evaluate_slo(slo_id)
        return results
    
    def _calculate_current_sli(self, config: SLOConfiguration) -> Optional[float]:
        """Calculate current SLI value based on configuration"""
        threshold = config.sli_threshold
        
        if threshold.metric_type == SLIMetricType.AVAILABILITY:
            # Assume we're monitoring the main service endpoint
            return self.sli_collector.calculate_availability_sli(
                "main",  # This should be configurable
                threshold.measurement_window
            )
        
        elif threshold.metric_type == SLIMetricType.LATENCY:
            # Use P95 latency as default
            latencies = self.sli_collector.calculate_latency_sli(
                "main",
                [95.0],
                threshold.measurement_window
            )
            # Convert to availability-like metric (1.0 - (latency_violation_rate))
            # This is a simplified implementation
            p95_latency = latencies.get(95.0, 0.0)
            # Assume SLI target is "95% of requests < X seconds"
            # This would need proper implementation based on actual requirements
            return 1.0 - min(p95_latency / 5.0, 1.0)  # Assuming 5s is max acceptable
        
        elif threshold.metric_type == SLIMetricType.ERROR_RATE:
            error_rate = self.sli_collector.calculate_error_rate_sli(
                "main",
                threshold.measurement_window
            )
            return 1.0 - error_rate  # Convert error rate to success rate
        
        elif threshold.metric_type == SLIMetricType.QUALITY:
            # This would be business-specific
            return self.sli_collector.calculate_quality_sli(
                "document_quality",
                threshold.measurement_window
            )
        
        return None
    
    def _calculate_error_budget(self, config: SLOConfiguration, current_sli: float) -> float:
        """Calculate remaining error budget"""
        target_availability = config.sli_threshold.target_value
        error_budget_total = 1.0 - target_availability
        
        # This is a simplified calculation
        # In practice, you'd track error budget consumption over the error_budget_period
        current_error_rate = 1.0 - current_sli
        error_budget_consumed = min(current_error_rate / error_budget_total, 1.0)
        
        return max(1.0 - error_budget_consumed, 0.0)
    
    def _handle_slo_violation(self, config: SLOConfiguration, current_sli: float) -> None:
        """Handle SLO violation"""
        now = datetime.now()
        self.slo_violations[config.slo_id].append(now)
        
        # Check alert cooldown
        last_alert = self.last_alert_time.get(config.slo_id)
        if last_alert and (now - last_alert) < config.alert_cooldown:
            return
        
        if config.alert_on_violation:
            self._send_alert(
                config,
                "VIOLATION",
                f"SLO {config.name} violated. Current SLI: {current_sli:.4f}, Target: {config.sli_threshold.target_value:.4f}"
            )
            self.last_alert_time[config.slo_id] = now
    
    def _handle_slo_warning(self, config: SLOConfiguration, current_sli: float) -> None:
        """Handle SLO warning (at risk)"""
        now = datetime.now()
        
        # Check alert cooldown
        last_alert = self.last_alert_time.get(f"{config.slo_id}_warning")
        if last_alert and (now - last_alert) < config.alert_cooldown:
            return
        
        self._send_alert(
            config,
            "WARNING", 
            f"SLO {config.name} at risk. Current SLI: {current_sli:.4f}, Warning threshold: {config.sli_threshold.warning_threshold:.4f}"
        )
        self.last_alert_time[f"{config.slo_id}_warning"] = now
    
    def _send_alert(self, config: SLOConfiguration, severity: str, message: str) -> None:
        """Send alert (placeholder implementation)"""
        logger.warning(f"SLO Alert [{severity}] {config.service_name}: {message}")
        
        # In a real implementation, this would integrate with:
        # - PagerDuty
        # - Slack
        # - Email notifications
        # - Custom webhook endpoints
        
        # Update metrics to track alerts
        self.sli_collector.exporter.increment_counter("slo_alerts_total", {
            "service": config.service_name,
            "slo_name": config.name,
            "severity": severity.lower()
        })


# Pre-configured SLO templates

class StandardSLOs:
    """Standard SLO configurations for common use cases"""
    
    @staticmethod
    def web_service_availability(service_name: str, target: float = 0.999) -> SLOConfiguration:
        """Standard availability SLO for web services (99.9%)"""
        return SLOConfiguration(
            slo_id=f"{service_name}_availability",
            name=f"{service_name} Availability",
            description="Service availability SLO - percentage of successful requests",
            service_name=service_name,
            sli_threshold=SLIThreshold(
                metric_type=SLIMetricType.AVAILABILITY,
                target_value=target,
                warning_threshold=target - 0.005,  # 0.5% buffer
                critical_threshold=target - 0.01,  # 1% buffer
                measurement_window=timedelta(minutes=5),
                evaluation_period=timedelta(hours=1)
            ),
            evaluation_window=timedelta(hours=1),
            error_budget_period=timedelta(days=30)
        )
    
    @staticmethod
    def web_service_latency(service_name: str, target: float = 0.95) -> SLOConfiguration:
        """Standard latency SLO for web services (95% of requests < 2s)"""
        return SLOConfiguration(
            slo_id=f"{service_name}_latency",
            name=f"{service_name} Latency",
            description="Service latency SLO - 95% of requests under 2 seconds",
            service_name=service_name,
            sli_threshold=SLIThreshold(
                metric_type=SLIMetricType.LATENCY,
                target_value=target,
                warning_threshold=target - 0.02,  # 2% buffer
                critical_threshold=target - 0.05,  # 5% buffer
                measurement_window=timedelta(minutes=5),
                evaluation_period=timedelta(hours=1)
            ),
            evaluation_window=timedelta(hours=1),
            error_budget_period=timedelta(days=30)
        )
    
    @staticmethod
    def document_processing_quality(service_name: str, target: float = 0.9) -> SLOConfiguration:
        """Quality SLO for document processing services"""
        return SLOConfiguration(
            slo_id=f"{service_name}_quality",
            name=f"{service_name} Quality",
            description="Document processing quality SLO - average quality score > 0.9",
            service_name=service_name,
            sli_threshold=SLIThreshold(
                metric_type=SLIMetricType.QUALITY,
                target_value=target,
                warning_threshold=target - 0.05,  # 5% buffer
                critical_threshold=target - 0.1,   # 10% buffer
                measurement_window=timedelta(minutes=15),
                evaluation_period=timedelta(hours=4)
            ),
            evaluation_window=timedelta(hours=4),
            error_budget_period=timedelta(days=7)  # Shorter period for quality metrics
        )


# Factory functions

def create_sli_collector(exporter: PrometheusExporter) -> SLICollector:
    """Create SLI collector instance"""
    return SLICollector(exporter)

def create_slo_monitor(sli_collector: SLICollector) -> SLOMonitor:
    """Create SLO monitor instance"""
    return SLOMonitor(sli_collector)