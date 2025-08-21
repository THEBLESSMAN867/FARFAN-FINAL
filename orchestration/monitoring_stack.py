"""
Comprehensive monitoring and observability stack with OpenTelemetry, Prometheus, and Grafana
"""

import logging
import time
import asyncio
import json
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from contextlib import contextmanager
from functools import wraps

# OpenTelemetry imports
from opentelemetry import trace, metrics
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.propagators.b3 import B3MultiFormat

# Prometheus imports
from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, push_to_gateway
from prometheus_client.exposition import start_http_server

from .circuit_breaker import CircuitBreaker

logger = logging.getLogger(__name__)


@dataclass
class TraceContext:
    """Distributed trace context"""
    trace_id: str
    span_id: str
    parent_span_id: Optional[str] = None
    baggage: Dict[str, str] = field(default_factory=dict)
    correlation_id: Optional[str] = None


@dataclass
class MetricPoint:
    """Metric data point"""
    name: str
    value: float
    labels: Dict[str, str] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metric_type: str = "gauge"  # gauge, counter, histogram


class CircuitBreakerMetrics:
    """Circuit breaker with integrated metrics"""
    
    def __init__(self, name: str, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.name = name
        self.circuit_breaker = CircuitBreaker(failure_threshold, recovery_timeout)
        
        # Metrics
        self.call_counter = Counter(
            f'circuit_breaker_calls_total',
            'Total circuit breaker calls',
            ['circuit_breaker', 'status']
        )
        
        self.failure_counter = Counter(
            f'circuit_breaker_failures_total',
            'Total circuit breaker failures',
            ['circuit_breaker']
        )
        
        self.state_gauge = Gauge(
            f'circuit_breaker_state',
            'Circuit breaker state (0=closed, 1=open, 2=half_open)',
            ['circuit_breaker']
        )
    
    def call(self, func: Callable, *args, **kwargs):
        """Call function with circuit breaker and metrics"""
        try:
            result = self.circuit_breaker.call(func, *args, **kwargs)
            self.call_counter.labels(circuit_breaker=self.name, status='success').inc()
            return result
        
        except Exception as e:
            self.call_counter.labels(circuit_breaker=self.name, status='failure').inc()
            self.failure_counter.labels(circuit_breaker=self.name).inc()
            raise
        
        finally:
            # Update state gauge
            state_map = {'closed': 0, 'open': 1, 'half_open': 2}
            self.state_gauge.labels(circuit_breaker=self.name).set(
                state_map.get(self.circuit_breaker.state, 0)
            )


class DistributedTracer:
    """Distributed tracing with OpenTelemetry"""
    
    def __init__(self, 
                 service_name: str,
                 jaeger_endpoint: str = None,
                 otlp_endpoint: str = None):
        
        self.service_name = service_name
        
        # Configure resource
        resource = Resource.create({
            "service.name": service_name,
            "service.version": "1.0.0"
        })
        
        # Set up tracer provider
        trace.set_tracer_provider(TracerProvider(resource=resource))
        self.tracer = trace.get_tracer(__name__)
        
        # Configure exporters
        if jaeger_endpoint:
            jaeger_exporter = JaegerExporter(
                agent_host_name=jaeger_endpoint.split(':')[0],
                agent_port=int(jaeger_endpoint.split(':')[1]) if ':' in jaeger_endpoint else 14268,
            )
            trace.get_tracer_provider().add_span_processor(
                BatchSpanProcessor(jaeger_exporter)
            )
        
        if otlp_endpoint:
            otlp_exporter = OTLPSpanExporter(endpoint=otlp_endpoint)
            trace.get_tracer_provider().add_span_processor(
                BatchSpanProcessor(otlp_exporter)
            )
        
        # Set up propagators
        from opentelemetry.propagate import set_global_textmap
        set_global_textmap(B3MultiFormat())
        
        logger.info(f"Initialized distributed tracing for {service_name}")
    
    @contextmanager
    def start_span(self, name: str, attributes: Dict[str, Any] = None):
        """Start a new span"""
        with self.tracer.start_as_current_span(name) as span:
            if attributes:
                for key, value in attributes.items():
                    span.set_attribute(key, str(value))
            
            # Add correlation ID if available
            correlation_id = getattr(asyncio.current_task(), 'correlation_id', None)
            if correlation_id:
                span.set_attribute('correlation.id', correlation_id)
            
            yield span
    
    def trace_function(self, operation_name: str = None):
        """Decorator to trace function calls"""
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                span_name = operation_name or f"{func.__module__}.{func.__name__}"
                
                with self.start_span(span_name) as span:
                    try:
                        result = func(*args, **kwargs)
                        span.set_attribute("result.type", type(result).__name__)
                        return result
                    except Exception as e:
                        span.record_exception(e)
                        span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                        raise
            
            return wrapper
        return decorator
    
    def trace_async_function(self, operation_name: str = None):
        """Decorator to trace async function calls"""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                span_name = operation_name or f"{func.__module__}.{func.__name__}"
                
                with self.start_span(span_name) as span:
                    try:
                        result = await func(*args, **kwargs)
                        span.set_attribute("result.type", type(result).__name__)
                        return result
                    except Exception as e:
                        span.record_exception(e)
                        span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                        raise
            
            return wrapper
        return decorator


class MetricsCollector:
    """Prometheus metrics collector"""
    
    def __init__(self, registry: CollectorRegistry = None):
        self.registry = registry or CollectorRegistry()
        
        # Core workflow metrics
        self.workflow_counter = Counter(
            'workflow_executions_total',
            'Total workflow executions',
            ['workflow_id', 'status'],
            registry=self.registry
        )
        
        self.workflow_duration = Histogram(
            'workflow_duration_seconds',
            'Workflow execution duration',
            ['workflow_id'],
            registry=self.registry
        )
        
        self.active_workflows = Gauge(
            'active_workflows',
            'Current active workflows',
            ['workflow_id'],
            registry=self.registry
        )
        
        # Event processing metrics
        self.event_counter = Counter(
            'events_processed_total',
            'Total events processed',
            ['event_type', 'status'],
            registry=self.registry
        )
        
        self.event_queue_size = Gauge(
            'event_queue_size',
            'Current event queue size',
            ['queue_name'],
            registry=self.registry
        )
        
        # System health metrics
        self.system_health = Gauge(
            'system_health_score',
            'Overall system health score',
            registry=self.registry
        )
        
        self.error_rate = Gauge(
            'error_rate',
            'Current error rate',
            ['component'],
            registry=self.registry
        )
    
    def record_workflow_execution(self, workflow_id: str, duration: float, status: str):
        """Record workflow execution metrics"""
        self.workflow_counter.labels(workflow_id=workflow_id, status=status).inc()
        self.workflow_duration.labels(workflow_id=workflow_id).observe(duration)
    
    def update_active_workflows(self, workflow_counts: Dict[str, int]):
        """Update active workflow counts"""
        for workflow_id, count in workflow_counts.items():
            self.active_workflows.labels(workflow_id=workflow_id).set(count)
    
    def record_event_processing(self, event_type: str, status: str):
        """Record event processing metrics"""
        self.event_counter.labels(event_type=event_type, status=status).inc()
    
    def update_queue_sizes(self, queue_sizes: Dict[str, int]):
        """Update event queue size metrics"""
        for queue_name, size in queue_sizes.items():
            self.event_queue_size.labels(queue_name=queue_name).set(size)
    
    def update_system_health(self, health_score: float):
        """Update overall system health score"""
        self.system_health.set(health_score)
    
    def update_error_rates(self, error_rates: Dict[str, float]):
        """Update component error rates"""
        for component, rate in error_rates.items():
            self.error_rate.labels(component=component).set(rate)


class DeadLetterQueue:
    """Dead letter queue implementation with monitoring"""
    
    def __init__(self, name: str, max_retries: int = 3):
        self.name = name
        self.max_retries = max_retries
        self.failed_items: List[Dict[str, Any]] = []
        
        # Metrics
        self.dlq_counter = Counter(
            'dead_letter_queue_items_total',
            'Items sent to dead letter queue',
            ['queue_name', 'reason']
        )
        
        self.dlq_size = Gauge(
            'dead_letter_queue_size',
            'Current dead letter queue size',
            ['queue_name']
        )
    
    async def send_to_dlq(self, item: Dict[str, Any], reason: str):
        """Send an item to the dead letter queue"""
        dlq_item = {
            'original_item': item,
            'reason': reason,
            'timestamp': datetime.utcnow().isoformat(),
            'retry_count': item.get('retry_count', 0),
            'queue_name': self.name
        }
        
        self.failed_items.append(dlq_item)
        self.dlq_counter.labels(queue_name=self.name, reason=reason).inc()
        self.dlq_size.labels(queue_name=self.name).set(len(self.failed_items))
        
        logger.warning(f"Item sent to DLQ {self.name}: {reason}")
    
    async def retry_failed_items(self, retry_callback: Callable):
        """Retry processing failed items"""
        items_to_retry = []
        
        for item in self.failed_items:
            if item['retry_count'] < self.max_retries:
                items_to_retry.append(item)
        
        for item in items_to_retry:
            try:
                await retry_callback(item['original_item'])
                self.failed_items.remove(item)
                logger.info(f"Successfully retried item from DLQ {self.name}")
            
            except Exception as e:
                item['retry_count'] += 1
                logger.error(f"Failed to retry item from DLQ {self.name}: {e}")
        
        self.dlq_size.labels(queue_name=self.name).set(len(self.failed_items))
    
    def get_failed_items(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get failed items from the queue"""
        return self.failed_items[:limit]


class MonitoringStack:
    """
    Comprehensive monitoring and observability stack
    """
    
    def __init__(self,
                 service_name: str,
                 jaeger_endpoint: str = None,
                 otlp_endpoint: str = None,
                 prometheus_port: int = 8000,
                 pushgateway_endpoint: str = None):
        
        self.service_name = service_name
        
        # Initialize components
        self.tracer = DistributedTracer(
            service_name=service_name,
            jaeger_endpoint=jaeger_endpoint,
            otlp_endpoint=otlp_endpoint
        )
        
        self.metrics_registry = CollectorRegistry()
        self.metrics = MetricsCollector(self.metrics_registry)
        
        # Circuit breakers with metrics
        self.circuit_breakers: Dict[str, CircuitBreakerMetrics] = {}
        
        # Dead letter queues
        self.dead_letter_queues: Dict[str, DeadLetterQueue] = {}
        
        # Start Prometheus HTTP server
        if prometheus_port:
            start_http_server(prometheus_port, registry=self.metrics_registry)
            logger.info(f"Started Prometheus metrics server on port {prometheus_port}")
        
        # Configure pushgateway if provided
        self.pushgateway_endpoint = pushgateway_endpoint
        
        # Instrument common libraries
        self._setup_auto_instrumentation()
        
        # Start background monitoring tasks
        asyncio.create_task(self._monitoring_loop())
    
    def _setup_auto_instrumentation(self):
        """Setup automatic instrumentation for common libraries"""
        try:
            FastAPIInstrumentor().instrument()
            RequestsInstrumentor().instrument()
            HTTPXClientInstrumentor().instrument()
            SQLAlchemyInstrumentor().instrument()
            logger.info("Enabled auto-instrumentation")
        except Exception as e:
            logger.warning(f"Failed to setup auto-instrumentation: {e}")
    
    def create_circuit_breaker(self, name: str, 
                             failure_threshold: int = 5, 
                             recovery_timeout: int = 60) -> CircuitBreakerMetrics:
        """Create a circuit breaker with integrated metrics"""
        cb = CircuitBreakerMetrics(name, failure_threshold, recovery_timeout)
        self.circuit_breakers[name] = cb
        return cb
    
    def create_dead_letter_queue(self, name: str, max_retries: int = 3) -> DeadLetterQueue:
        """Create a dead letter queue"""
        dlq = DeadLetterQueue(name, max_retries)
        self.dead_letter_queues[name] = dlq
        return dlq
    
    @contextmanager
    def trace_workflow(self, workflow_id: str, execution_id: str):
        """Trace an entire workflow execution"""
        start_time = time.time()
        
        with self.tracer.start_span(f"workflow.{workflow_id}") as span:
            span.set_attribute("workflow.id", workflow_id)
            span.set_attribute("execution.id", execution_id)
            
            try:
                yield span
                
                # Record successful execution
                duration = time.time() - start_time
                self.metrics.record_workflow_execution(workflow_id, duration, "success")
                
            except Exception as e:
                # Record failed execution
                duration = time.time() - start_time
                self.metrics.record_workflow_execution(workflow_id, duration, "failure")
                
                span.record_exception(e)
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                raise
    
    def trace_event_processing(self, event_type: str):
        """Decorator for tracing event processing"""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                with self.tracer.start_span(f"event.{event_type}") as span:
                    span.set_attribute("event.type", event_type)
                    
                    try:
                        result = await func(*args, **kwargs)
                        self.metrics.record_event_processing(event_type, "success")
                        return result
                    
                    except Exception as e:
                        self.metrics.record_event_processing(event_type, "failure")
                        span.record_exception(e)
                        span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                        raise
            
            return wrapper
        return decorator
    
    def get_system_health_status(self) -> Dict[str, Any]:
        """Get comprehensive system health status"""
        health_data = {
            "service_name": self.service_name,
            "timestamp": datetime.utcnow().isoformat(),
            "circuit_breakers": {},
            "dead_letter_queues": {},
            "metrics_summary": self._get_metrics_summary()
        }
        
        # Circuit breaker statuses
        for name, cb in self.circuit_breakers.items():
            health_data["circuit_breakers"][name] = {
                "state": cb.circuit_breaker.state,
                "failure_count": cb.circuit_breaker.failure_count,
                "last_failure": cb.circuit_breaker.last_failure_time
            }
        
        # Dead letter queue statuses
        for name, dlq in self.dead_letter_queues.items():
            health_data["dead_letter_queues"][name] = {
                "size": len(dlq.failed_items),
                "max_retries": dlq.max_retries
            }
        
        return health_data
    
    def _get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of current metrics"""
        # This would collect current metric values
        # For now, return placeholder data
        return {
            "active_workflows": 0,
            "total_events_processed": 0,
            "error_rate": 0.0,
            "average_response_time": 0.0
        }
    
    async def _monitoring_loop(self):
        """Background monitoring and health check loop"""
        while True:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                # Calculate system health score
                health_score = self._calculate_health_score()
                self.metrics.update_system_health(health_score)
                
                # Push metrics to gateway if configured
                if self.pushgateway_endpoint:
                    try:
                        push_to_gateway(
                            self.pushgateway_endpoint,
                            job=self.service_name,
                            registry=self.metrics_registry
                        )
                    except Exception as e:
                        logger.warning(f"Failed to push metrics to gateway: {e}")
                
                # Retry failed DLQ items
                for dlq in self.dead_letter_queues.values():
                    await dlq.retry_failed_items(self._default_retry_callback)
            
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(30)
    
    def _calculate_health_score(self) -> float:
        """Calculate overall system health score (0-100)"""
        score = 100.0
        
        # Reduce score for open circuit breakers
        for cb in self.circuit_breakers.values():
            if cb.circuit_breaker.state == 'open':
                score -= 10
            elif cb.circuit_breaker.state == 'half_open':
                score -= 5
        
        # Reduce score for items in dead letter queues
        for dlq in self.dead_letter_queues.values():
            if len(dlq.failed_items) > 0:
                score -= min(20, len(dlq.failed_items) * 2)
        
        return max(0, score)
    
    async def _default_retry_callback(self, item: Dict[str, Any]):
        """Default retry callback for DLQ items"""
        # This would be implemented based on the specific item type
        logger.info(f"Default retry for DLQ item: {item}")
        pass