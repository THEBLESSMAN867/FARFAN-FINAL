"""
Distributed tracing context management and propagation utilities.
"""

import logging
from typing import Dict, List, Optional, Any, Callable, TypeVar, ContextManager
from contextlib import contextmanager
from threading import local
from dataclasses import dataclass, field

from opentelemetry import trace, baggage, propagate, context
from opentelemetry.trace import Status, StatusCode, SpanKind, Span
from opentelemetry.context import Context
from opentelemetry.baggage import set_baggage, get_baggage, get_all as get_all_baggage

logger = logging.getLogger(__name__)

# Type variables
T = TypeVar('T')

@dataclass
class TracingContext:
    """Enhanced tracing context with additional metadata"""
    trace_id: str
    span_id: str
    baggage_items: Dict[str, str] = field(default_factory=dict)
    custom_attributes: Dict[str, Any] = field(default_factory=dict)
    service_name: str = ""
    operation_name: str = ""
    
    @classmethod
    def from_current_context(cls) -> Optional['TracingContext']:
        """Create TracingContext from current OpenTelemetry context"""
        current_span = trace.get_current_span()
        
        if not current_span or not current_span.is_recording():
            return None
        
        span_context = current_span.get_span_context()
        
        return cls(
            trace_id=format(span_context.trace_id, '032x'),
            span_id=format(span_context.span_id, '016x'),
            baggage_items=get_all_baggage(),
            service_name=current_span.resource.attributes.get('service.name', ''),
            operation_name=current_span.name
        )
    
    def to_headers(self) -> Dict[str, str]:
        """Convert to HTTP headers for propagation"""
        headers = {}
        
        # Use OpenTelemetry propagator
        propagate.inject(headers)
        
        # Add custom headers
        headers['X-Service-Name'] = self.service_name
        headers['X-Operation-Name'] = self.operation_name
        
        return headers
    
    @classmethod
    def from_headers(cls, headers: Dict[str, str]) -> Optional['TracingContext']:
        """Create from HTTP headers"""
        try:
            # Extract context using propagator
            extracted_context = propagate.extract(headers)
            
            if extracted_context:
                # Get span from context
                span = trace.get_current_span()
                span_context = span.get_span_context()
                
                return cls(
                    trace_id=format(span_context.trace_id, '032x'),
                    span_id=format(span_context.span_id, '016x'),
                    baggage_items=get_all_baggage(),
                    service_name=headers.get('X-Service-Name', ''),
                    operation_name=headers.get('X-Operation-Name', '')
                )
        except Exception as e:
            logger.debug(f"Could not extract tracing context from headers: {e}")
        
        return None


class DistributedTracingManager:
    """Manager for distributed tracing operations"""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.tracer = trace.get_tracer(__name__)
        self._thread_local = local()
    
    @contextmanager
    def trace_operation(
        self,
        operation_name: str,
        span_kind: SpanKind = SpanKind.INTERNAL,
        attributes: Optional[Dict[str, Any]] = None,
        baggage_items: Optional[Dict[str, str]] = None
    ):
        """Context manager for tracing operations with full context management"""
        
        with self.tracer.start_as_current_span(
            operation_name,
            kind=span_kind
        ) as span:
            # Add service name
            span.set_attribute("service.name", self.service_name)
            span.set_attribute("operation.name", operation_name)
            
            # Add custom attributes
            if attributes:
                for key, value in attributes.items():
                    span.set_attribute(key, value)
            
            # Set baggage items
            if baggage_items:
                for key, value in baggage_items.items():
                    set_baggage(key, value)
            
            try:
                yield OperationTracer(span, self.service_name)
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise
    
    def create_child_span(
        self,
        name: str,
        parent_context: Optional[TracingContext] = None,
        span_kind: SpanKind = SpanKind.INTERNAL,
        attributes: Optional[Dict[str, Any]] = None
    ) -> Span:
        """Create child span with explicit parent context"""
        
        if parent_context:
            # Create span with parent context
            # This is a simplified version - full implementation would
            # require proper context reconstruction from TracingContext
            pass
        
        span = self.tracer.start_span(name, kind=span_kind)
        
        # Add attributes
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        
        return span
    
    def inject_context(self, carrier: Dict[str, str]) -> None:
        """Inject current context into carrier (e.g., HTTP headers)"""
        propagate.inject(carrier)
    
    def extract_context(self, carrier: Dict[str, str]) -> Context:
        """Extract context from carrier"""
        return propagate.extract(carrier)
    
    @contextmanager
    def use_context(self, extracted_context: Context):
        """Use extracted context for operations"""
        token = context.attach(extracted_context)
        try:
            yield
        finally:
            context.detach(token)


class OperationTracer:
    """Tracer for individual operations within a span"""
    
    def __init__(self, span: Span, service_name: str):
        self.span = span
        self.service_name = service_name
        self.step_counter = 0
    
    def add_step(self, step_name: str, attributes: Optional[Dict[str, Any]] = None) -> None:
        """Add a processing step to the operation"""
        self.step_counter += 1
        
        event_attributes = {
            "step.number": self.step_counter,
            "step.name": step_name
        }
        
        if attributes:
            event_attributes.update(attributes)
        
        self.span.add_event(f"step_{self.step_counter}: {step_name}", event_attributes)
    
    def set_result(self, result_summary: str, **metadata) -> None:
        """Set operation result"""
        self.span.set_attribute("operation.result", result_summary)
        
        for key, value in metadata.items():
            self.span.set_attribute(f"result.{key}", value)
    
    def record_metric(self, name: str, value: float, unit: str = "") -> None:
        """Record metric for the operation"""
        self.span.set_attribute(f"metric.{name}", value)
        if unit:
            self.span.set_attribute(f"metric.{name}.unit", unit)
    
    def mark_error(self, error: Exception, recoverable: bool = False) -> None:
        """Mark operation as error"""
        self.span.record_exception(error)
        self.span.set_status(Status(StatusCode.ERROR, str(error)))
        self.span.set_attribute("error.recoverable", recoverable)
    
    def mark_success(self, message: str = "Operation completed successfully") -> None:
        """Mark operation as successful"""
        self.span.set_status(Status(StatusCode.OK, message))
        self.span.set_attribute("operation.success", True)


class CrossServiceTracer:
    """Specialized tracer for cross-service operations"""
    
    def __init__(self, source_service: str, target_service: str):
        self.source_service = source_service
        self.target_service = target_service
        self.tracer = trace.get_tracer(__name__)
    
    @contextmanager
    def trace_service_call(
        self,
        operation: str,
        method: str = "POST",
        endpoint: str = "",
        timeout: Optional[float] = None
    ):
        """Trace call to another service"""
        span_name = f"{self.source_service} -> {self.target_service}.{operation}"
        
        with self.tracer.start_as_current_span(span_name, kind=SpanKind.CLIENT) as span:
            # Add service call attributes
            span.set_attribute("service.source", self.source_service)
            span.set_attribute("service.target", self.target_service)
            span.set_attribute("service.operation", operation)
            span.set_attribute("http.method", method)
            span.set_attribute("http.endpoint", endpoint)
            
            if timeout:
                span.set_attribute("request.timeout_seconds", timeout)
            
            # Add baggage for cross-service correlation
            set_baggage("service.caller", self.source_service)
            set_baggage("service.operation", operation)
            
            try:
                yield ServiceCallTracer(span, self.target_service)
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise


class ServiceCallTracer:
    """Tracer for individual service calls"""
    
    def __init__(self, span: Span, target_service: str):
        self.span = span
        self.target_service = target_service
    
    def set_request_info(self, **request_data) -> None:
        """Set request information"""
        for key, value in request_data.items():
            self.span.set_attribute(f"request.{key}", value)
    
    def set_response_info(self, status_code: int, **response_data) -> None:
        """Set response information"""
        self.span.set_attribute("http.status_code", status_code)
        
        for key, value in response_data.items():
            self.span.set_attribute(f"response.{key}", value)
        
        # Set span status based on HTTP status code
        if status_code >= 400:
            self.span.set_status(Status(StatusCode.ERROR, f"HTTP {status_code}"))
        else:
            self.span.set_status(Status(StatusCode.OK))
    
    def record_latency(self, latency_ms: float) -> None:
        """Record call latency"""
        self.span.set_attribute("latency.ms", latency_ms)
        
        # Add latency classification
        if latency_ms > 5000:
            self.span.set_attribute("latency.classification", "very_slow")
            self.span.add_event("high_latency_detected", {"latency_ms": latency_ms})
        elif latency_ms > 1000:
            self.span.set_attribute("latency.classification", "slow")
        else:
            self.span.set_attribute("latency.classification", "normal")


# Context Propagation Utilities

class ContextCarrier:
    """Utility for context propagation across async boundaries"""
    
    def __init__(self):
        self.context_data = {}
        self.baggage_data = {}
    
    def capture_current(self) -> 'ContextCarrier':
        """Capture current tracing context"""
        # Inject into carrier
        propagate.inject(self.context_data)
        self.baggage_data = get_all_baggage()
        
        return self
    
    def restore(self) -> ContextManager:
        """Restore captured context"""
        extracted_context = propagate.extract(self.context_data)
        
        @contextmanager
        def context_manager():
            token = context.attach(extracted_context)
            
            # Restore baggage
            for key, value in self.baggage_data.items():
                set_baggage(key, value)
            
            try:
                yield
            finally:
                context.detach(token)
        
        return context_manager()


class BatchOperationTracer:
    """Tracer for batch operations across multiple items"""
    
    def __init__(self, operation_name: str, batch_size: int, service_name: str):
        self.operation_name = operation_name
        self.batch_size = batch_size
        self.service_name = service_name
        self.tracer = trace.get_tracer(__name__)
        self.processed_items = 0
        self.failed_items = 0
    
    @contextmanager
    def trace_batch(self):
        """Trace entire batch operation"""
        span_name = f"batch.{self.operation_name}"
        
        with self.tracer.start_as_current_span(span_name, kind=SpanKind.INTERNAL) as span:
            span.set_attribute("batch.operation", self.operation_name)
            span.set_attribute("batch.size", self.batch_size)
            span.set_attribute("service.name", self.service_name)
            
            try:
                yield BatchItemTracer(span, self)
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise
            finally:
                # Add final batch statistics
                span.set_attribute("batch.processed", self.processed_items)
                span.set_attribute("batch.failed", self.failed_items)
                span.set_attribute("batch.success_rate", 
                    self.processed_items / max(1, self.processed_items + self.failed_items))


class BatchItemTracer:
    """Tracer for individual items within a batch"""
    
    def __init__(self, batch_span: Span, batch_tracer: BatchOperationTracer):
        self.batch_span = batch_span
        self.batch_tracer = batch_tracer
        self.tracer = trace.get_tracer(__name__)
    
    @contextmanager
    def trace_item(self, item_id: str):
        """Trace processing of individual item"""
        span_name = f"batch.item.{item_id}"
        
        with self.tracer.start_as_current_span(span_name, kind=SpanKind.INTERNAL) as span:
            span.set_attribute("batch.item.id", item_id)
            span.set_attribute("batch.item.index", self.batch_tracer.processed_items + self.batch_tracer.failed_items)
            
            try:
                yield span
                self.batch_tracer.processed_items += 1
                span.set_status(Status(StatusCode.OK))
            except Exception as e:
                self.batch_tracer.failed_items += 1
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise


# Factory functions

def create_distributed_tracer(service_name: str) -> DistributedTracingManager:
    """Create a distributed tracing manager for a service"""
    return DistributedTracingManager(service_name)

def create_cross_service_tracer(source_service: str, target_service: str) -> CrossServiceTracer:
    """Create a cross-service tracer"""
    return CrossServiceTracer(source_service, target_service)

def capture_context() -> ContextCarrier:
    """Capture current tracing context for propagation"""
    return ContextCarrier().capture_current()

def create_batch_tracer(operation_name: str, batch_size: int, service_name: str) -> BatchOperationTracer:
    """Create a batch operation tracer"""
    return BatchOperationTracer(operation_name, batch_size, service_name)