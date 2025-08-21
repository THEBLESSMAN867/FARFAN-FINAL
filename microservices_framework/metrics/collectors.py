"""
Custom metrics collectors for Ray cluster operations and business-specific metrics.
"""

import ray
import psutil
import time
import logging
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from dataclasses import dataclass, field
from collections import defaultdict
import threading

from .prometheus_exporter import PrometheusExporter, MetricDefinition, MetricType

logger = logging.getLogger(__name__)

@dataclass
class RayClusterMetrics:
    """Ray cluster metrics snapshot"""
    nodes_total: int = 0
    nodes_active: int = 0
    cpu_cores_total: int = 0
    cpu_cores_used: int = 0
    memory_total_gb: float = 0.0
    memory_used_gb: float = 0.0
    object_store_total_gb: float = 0.0
    object_store_used_gb: float = 0.0
    tasks_running: int = 0
    tasks_pending: int = 0
    actors_total: int = 0
    actors_running: int = 0
    timestamp: datetime = field(default_factory=datetime.now)


class RayMetricsCollector:
    """Collector for Ray cluster metrics"""
    
    def __init__(self, exporter: PrometheusExporter, collection_interval: float = 30.0):
        self.exporter = exporter
        self.collection_interval = collection_interval
        self.is_collecting = False
        self.collection_thread = None
        self._setup_ray_metrics()
    
    def _setup_ray_metrics(self) -> None:
        """Setup Ray-specific Prometheus metrics"""
        # Cluster-level metrics
        self.exporter.register_metric(MetricDefinition(
            name="ray_cluster_nodes_total",
            description="Total number of Ray nodes",
            metric_type=MetricType.GAUGE,
            labels=["cluster_id", "node_type"]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="ray_cluster_cpu_cores",
            description="Ray cluster CPU cores",
            metric_type=MetricType.GAUGE,
            labels=["cluster_id", "status"]  # total, used, available
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="ray_cluster_memory_bytes",
            description="Ray cluster memory in bytes",
            metric_type=MetricType.GAUGE,
            labels=["cluster_id", "status"]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="ray_cluster_object_store_bytes",
            description="Ray object store memory in bytes",
            metric_type=MetricType.GAUGE,
            labels=["cluster_id", "status"]
        ))
        
        # Task metrics
        self.exporter.register_metric(MetricDefinition(
            name="ray_tasks_total",
            description="Total number of Ray tasks",
            metric_type=MetricType.GAUGE,
            labels=["cluster_id", "status"]  # running, pending, finished, failed
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="ray_task_execution_time_seconds",
            description="Ray task execution time",
            metric_type=MetricType.HISTOGRAM,
            labels=["cluster_id", "task_name", "status"],
            buckets=[0.1, 0.5, 1, 5, 10, 30, 60, 120, 300, 600]
        ))
        
        # Actor metrics
        self.exporter.register_metric(MetricDefinition(
            name="ray_actors_total",
            description="Total number of Ray actors",
            metric_type=MetricType.GAUGE,
            labels=["cluster_id", "actor_class", "status"]
        ))
        
        # Node-level metrics
        self.exporter.register_metric(MetricDefinition(
            name="ray_node_cpu_utilization",
            description="Ray node CPU utilization",
            metric_type=MetricType.GAUGE,
            labels=["cluster_id", "node_id", "node_ip"]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="ray_node_memory_utilization",
            description="Ray node memory utilization",
            metric_type=MetricType.GAUGE,
            labels=["cluster_id", "node_id", "node_ip"]
        ))
    
    def start_collection(self) -> None:
        """Start automatic metrics collection"""
        if self.is_collecting:
            logger.warning("Ray metrics collection already started")
            return
        
        self.is_collecting = True
        self.collection_thread = threading.Thread(target=self._collection_loop, daemon=True)
        self.collection_thread.start()
        logger.info("Ray metrics collection started")
    
    def stop_collection(self) -> None:
        """Stop automatic metrics collection"""
        self.is_collecting = False
        if self.collection_thread:
            self.collection_thread.join(timeout=5)
        logger.info("Ray metrics collection stopped")
    
    def _collection_loop(self) -> None:
        """Main collection loop"""
        while self.is_collecting:
            try:
                self.collect_metrics()
                time.sleep(self.collection_interval)
            except Exception as e:
                logger.error(f"Error in Ray metrics collection: {e}")
                time.sleep(self.collection_interval)
    
    def collect_metrics(self) -> RayClusterMetrics:
        """Collect current Ray cluster metrics"""
        try:
            if not ray.is_initialized():
                logger.warning("Ray not initialized, skipping metrics collection")
                return RayClusterMetrics()
            
            # Get cluster state
            cluster_resources = ray.cluster_resources()
            cluster_state = ray.nodes()
            
            # Calculate cluster metrics
            metrics = self._calculate_cluster_metrics(cluster_resources, cluster_state)
            
            # Update Prometheus metrics
            self._update_prometheus_metrics(metrics)
            
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to collect Ray metrics: {e}")
            return RayClusterMetrics()
    
    def _calculate_cluster_metrics(
        self, 
        resources: Dict[str, float], 
        nodes: List[Dict[str, Any]]
    ) -> RayClusterMetrics:
        """Calculate cluster metrics from Ray state"""
        metrics = RayClusterMetrics()
        
        # Node counts
        metrics.nodes_total = len(nodes)
        metrics.nodes_active = sum(1 for node in nodes if node["Alive"])
        
        # Resource totals
        metrics.cpu_cores_total = int(resources.get("CPU", 0))
        metrics.memory_total_gb = resources.get("memory", 0) / (1024**3)
        metrics.object_store_total_gb = resources.get("object_store_memory", 0) / (1024**3)
        
        # Calculate used resources (approximation)
        # This would need more detailed Ray state information for accuracy
        metrics.cpu_cores_used = int(metrics.cpu_cores_total * 0.3)  # Placeholder
        metrics.memory_used_gb = metrics.memory_total_gb * 0.3  # Placeholder
        metrics.object_store_used_gb = metrics.object_store_total_gb * 0.2  # Placeholder
        
        return metrics
    
    def _update_prometheus_metrics(self, metrics: RayClusterMetrics) -> None:
        """Update Prometheus metrics with collected data"""
        cluster_id = "default"  # This should be configurable
        
        # Node metrics
        self.exporter.set_gauge("ray_cluster_nodes_total", metrics.nodes_total, {
            "cluster_id": cluster_id,
            "node_type": "all"
        })
        
        # CPU metrics
        self.exporter.set_gauge("ray_cluster_cpu_cores", metrics.cpu_cores_total, {
            "cluster_id": cluster_id,
            "status": "total"
        })
        self.exporter.set_gauge("ray_cluster_cpu_cores", metrics.cpu_cores_used, {
            "cluster_id": cluster_id,
            "status": "used"
        })
        self.exporter.set_gauge("ray_cluster_cpu_cores", metrics.cpu_cores_total - metrics.cpu_cores_used, {
            "cluster_id": cluster_id,
            "status": "available"
        })
        
        # Memory metrics (convert to bytes)
        self.exporter.set_gauge("ray_cluster_memory_bytes", metrics.memory_total_gb * (1024**3), {
            "cluster_id": cluster_id,
            "status": "total"
        })
        self.exporter.set_gauge("ray_cluster_memory_bytes", metrics.memory_used_gb * (1024**3), {
            "cluster_id": cluster_id,
            "status": "used"
        })
        
        # Object store metrics
        self.exporter.set_gauge("ray_cluster_object_store_bytes", metrics.object_store_total_gb * (1024**3), {
            "cluster_id": cluster_id,
            "status": "total"
        })
        self.exporter.set_gauge("ray_cluster_object_store_bytes", metrics.object_store_used_gb * (1024**3), {
            "cluster_id": cluster_id,
            "status": "used"
        })


class PDTBusinessMetricsCollector:
    """Collector for PDT-specific business metrics"""
    
    def __init__(self, exporter: PrometheusExporter):
        self.exporter = exporter
        self._setup_business_metrics()
    
    def _setup_business_metrics(self) -> None:
        """Setup PDT business metrics"""
        # Document processing metrics
        self.exporter.register_metric(MetricDefinition(
            name="pdt_documents_total",
            description="Total PDT documents processed",
            metric_type=MetricType.COUNTER,
            labels=["municipality", "department", "status", "processing_type"]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="pdt_document_pages",
            description="Number of pages in processed PDT documents",
            metric_type=MetricType.HISTOGRAM,
            labels=["municipality", "document_type"],
            buckets=[1, 5, 10, 20, 50, 100, 200, 500, 1000]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="pdt_ocr_usage_ratio",
            description="Ratio of pages requiring OCR processing",
            metric_type=MetricType.HISTOGRAM,
            labels=["municipality"],
            buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
        ))
        
        # Quality metrics
        self.exporter.register_metric(MetricDefinition(
            name="pdt_quality_completeness",
            description="PDT document completeness score",
            metric_type=MetricType.HISTOGRAM,
            labels=["municipality", "department"],
            buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="pdt_quality_coherence",
            description="PDT document coherence score",
            metric_type=MetricType.HISTOGRAM,
            labels=["municipality", "department"],
            buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
        ))
        
        # Scoring metrics
        self.exporter.register_metric(MetricDefinition(
            name="pdt_dimension_scores",
            description="PDT evaluation dimension scores",
            metric_type=MetricType.HISTOGRAM,
            labels=["municipality", "dimension", "scoring_type"],
            buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="pdt_decalogo_scores",
            description="PDT Decálogo point scores", 
            metric_type=MetricType.HISTOGRAM,
            labels=["municipality", "decalogo_point"],
            buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
        ))
        
        # Municipal context metrics
        self.exporter.register_metric(MetricDefinition(
            name="pdt_municipality_population",
            description="Municipality population for processed PDTs",
            metric_type=MetricType.GAUGE,
            labels=["municipality", "department"]
        ))
    
    def record_document_processed(
        self,
        municipality: str,
        department: str,
        processing_status: str,
        processing_type: str = "standard",
        pages_count: Optional[int] = None,
        ocr_ratio: Optional[float] = None,
        completeness_score: Optional[float] = None,
        coherence_score: Optional[float] = None
    ) -> None:
        """Record PDT document processing metrics"""
        # Document count
        self.exporter.increment_counter("pdt_documents_total", {
            "municipality": municipality,
            "department": department,
            "status": processing_status,
            "processing_type": processing_type
        })
        
        # Pages count
        if pages_count is not None:
            self.exporter.observe_histogram("pdt_document_pages", pages_count, {
                "municipality": municipality,
                "document_type": "pdt"
            })
        
        # OCR usage
        if ocr_ratio is not None:
            self.exporter.observe_histogram("pdt_ocr_usage_ratio", ocr_ratio, {
                "municipality": municipality
            })
        
        # Quality scores
        if completeness_score is not None:
            self.exporter.observe_histogram("pdt_quality_completeness", completeness_score, {
                "municipality": municipality,
                "department": department
            })
        
        if coherence_score is not None:
            self.exporter.observe_histogram("pdt_quality_coherence", coherence_score, {
                "municipality": municipality,
                "department": department
            })
    
    def record_dimension_score(
        self,
        municipality: str,
        dimension: str,
        score: float,
        scoring_type: str = "manual"
    ) -> None:
        """Record PDT dimension evaluation score"""
        self.exporter.observe_histogram("pdt_dimension_scores", score, {
            "municipality": municipality,
            "dimension": dimension,
            "scoring_type": scoring_type
        })
    
    def record_decalogo_score(
        self,
        municipality: str,
        decalogo_point: str,
        score: float
    ) -> None:
        """Record PDT Decálogo point score"""
        self.exporter.observe_histogram("pdt_decalogo_scores", score, {
            "municipality": municipality,
            "decalogo_point": decalogo_point
        })
    
    def update_municipality_context(
        self,
        municipality: str,
        department: str,
        population: int
    ) -> None:
        """Update municipality context metrics"""
        self.exporter.set_gauge("pdt_municipality_population", population, {
            "municipality": municipality,
            "department": department
        })


class SystemResourceCollector:
    """Collector for system resource metrics"""
    
    def __init__(self, exporter: PrometheusExporter, collection_interval: float = 15.0):
        self.exporter = exporter
        self.collection_interval = collection_interval
        self.is_collecting = False
        self.collection_thread = None
        self._setup_system_metrics()
    
    def _setup_system_metrics(self) -> None:
        """Setup system resource metrics"""
        self.exporter.register_metric(MetricDefinition(
            name="system_cpu_utilization",
            description="System CPU utilization percentage",
            metric_type=MetricType.GAUGE,
            labels=["service", "cpu"]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="system_memory_usage_bytes",
            description="System memory usage in bytes",
            metric_type=MetricType.GAUGE,
            labels=["service", "type"]  # total, used, available
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="system_disk_usage_bytes",
            description="System disk usage in bytes",
            metric_type=MetricType.GAUGE,
            labels=["service", "device", "type"]
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="system_network_bytes_total",
            description="System network I/O bytes",
            metric_type=MetricType.COUNTER,
            labels=["service", "interface", "direction"]  # sent, received
        ))
        
        self.exporter.register_metric(MetricDefinition(
            name="process_file_descriptors",
            description="Number of open file descriptors",
            metric_type=MetricType.GAUGE,
            labels=["service"]
        ))
    
    def start_collection(self) -> None:
        """Start automatic system metrics collection"""
        if self.is_collecting:
            return
        
        self.is_collecting = True
        self.collection_thread = threading.Thread(target=self._collection_loop, daemon=True)
        self.collection_thread.start()
        logger.info("System resource collection started")
    
    def stop_collection(self) -> None:
        """Stop automatic system metrics collection"""
        self.is_collecting = False
        if self.collection_thread:
            self.collection_thread.join(timeout=5)
        logger.info("System resource collection stopped")
    
    def _collection_loop(self) -> None:
        """Main collection loop"""
        while self.is_collecting:
            try:
                self.collect_metrics()
                time.sleep(self.collection_interval)
            except Exception as e:
                logger.error(f"Error in system metrics collection: {e}")
                time.sleep(self.collection_interval)
    
    def collect_metrics(self) -> None:
        """Collect current system metrics"""
        try:
            process = psutil.Process()
            service_name = self.exporter.service_name
            
            # CPU utilization
            cpu_percent = psutil.cpu_percent(interval=1)
            self.exporter.set_gauge("system_cpu_utilization", cpu_percent, {
                "service": service_name,
                "cpu": "total"
            })
            
            # Memory usage
            memory = psutil.virtual_memory()
            self.exporter.set_gauge("system_memory_usage_bytes", memory.total, {
                "service": service_name,
                "type": "total"
            })
            self.exporter.set_gauge("system_memory_usage_bytes", memory.used, {
                "service": service_name,
                "type": "used"
            })
            self.exporter.set_gauge("system_memory_usage_bytes", memory.available, {
                "service": service_name,
                "type": "available"
            })
            
            # Disk usage
            disk = psutil.disk_usage('/')
            self.exporter.set_gauge("system_disk_usage_bytes", disk.total, {
                "service": service_name,
                "device": "/",
                "type": "total"
            })
            self.exporter.set_gauge("system_disk_usage_bytes", disk.used, {
                "service": service_name,
                "device": "/", 
                "type": "used"
            })
            
            # File descriptors
            try:
                fds = process.num_fds()
                self.exporter.set_gauge("process_file_descriptors", fds, {
                    "service": service_name
                })
            except AttributeError:
                # Windows doesn't have num_fds
                pass
            
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")


# Factory functions

def create_ray_metrics_collector(
    exporter: PrometheusExporter,
    collection_interval: float = 30.0,
    auto_start: bool = True
) -> RayMetricsCollector:
    """Create and optionally start Ray metrics collector"""
    collector = RayMetricsCollector(exporter, collection_interval)
    if auto_start:
        collector.start_collection()
    return collector

def create_business_metrics_collector(exporter: PrometheusExporter) -> PDTBusinessMetricsCollector:
    """Create PDT business metrics collector"""
    return PDTBusinessMetricsCollector(exporter)

def create_system_metrics_collector(
    exporter: PrometheusExporter,
    collection_interval: float = 15.0,
    auto_start: bool = True
) -> SystemResourceCollector:
    """Create and optionally start system metrics collector"""
    collector = SystemResourceCollector(exporter, collection_interval)
    if auto_start:
        collector.start_collection()
    return collector