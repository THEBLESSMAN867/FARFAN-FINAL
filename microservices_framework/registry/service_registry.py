"""
Service registry for microservices discovery and registration.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
import hashlib
from urllib.parse import urlparse

from ..contracts.base import ServiceRegistration, ServiceEndpoint, ServiceStatus, HealthCheckResponse

logger = logging.getLogger(__name__)

class RegistrationStatus(str, Enum):
    """Service registration status"""
    REGISTERING = "registering"
    ACTIVE = "active"
    INACTIVE = "inactive"
    UNHEALTHY = "unhealthy"
    DEREGISTERING = "deregistering"


@dataclass
class ServiceInstance:
    """Service instance with extended metadata"""
    registration: ServiceRegistration
    status: RegistrationStatus = RegistrationStatus.REGISTERING
    
    # Health tracking
    last_heartbeat: datetime = field(default_factory=datetime.now)
    health_check_url: Optional[str] = None
    consecutive_failures: int = 0
    
    # Performance metrics
    average_response_time_ms: float = 0.0
    success_rate: float = 1.0
    current_load: float = 0.0  # 0.0 to 1.0
    
    # Discovery metadata
    discovered_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ServiceInstance':
        """Create from dictionary"""
        registration_data = data.pop('registration')
        registration = ServiceRegistration(**registration_data)
        
        # Handle datetime fields
        for field_name in ['last_heartbeat', 'discovered_at', 'last_updated']:
            if field_name in data and isinstance(data[field_name], str):
                data[field_name] = datetime.fromisoformat(data[field_name])
        
        return cls(registration=registration, **data)


class ServiceRegistry:
    """In-memory service registry with persistence support"""
    
    def __init__(
        self,
        name: str = "default",
        heartbeat_timeout: timedelta = timedelta(minutes=2),
        health_check_interval: timedelta = timedelta(minutes=1),
        cleanup_interval: timedelta = timedelta(minutes=5),
        enable_persistence: bool = False,
        persistence_path: Optional[str] = None
    ):
        self.name = name
        self.heartbeat_timeout = heartbeat_timeout
        self.health_check_interval = health_check_interval
        self.cleanup_interval = cleanup_interval
        self.enable_persistence = enable_persistence
        self.persistence_path = persistence_path or f"registry_{name}.json"
        
        # Registry storage
        self.services: Dict[str, ServiceInstance] = {}
        self.service_groups: Dict[str, Set[str]] = {}  # Group name -> service IDs
        
        # Event handlers
        self.registration_handlers: List[Callable[[ServiceInstance], None]] = []
        self.deregistration_handlers: List[Callable[[ServiceInstance], None]] = []
        self.health_change_handlers: List[Callable[[ServiceInstance, ServiceStatus], None]] = []
        
        # Background tasks
        self._background_tasks: Set[asyncio.Task] = set()
        self._shutdown_event = asyncio.Event()
        
        # Load persisted data
        if self.enable_persistence:
            self._load_from_persistence()
    
    async def start(self) -> None:
        """Start registry background tasks"""
        # Start health checking
        health_task = asyncio.create_task(self._health_check_loop())
        self._background_tasks.add(health_task)
        
        # Start cleanup
        cleanup_task = asyncio.create_task(self._cleanup_loop())
        self._background_tasks.add(cleanup_task)
        
        # Start persistence
        if self.enable_persistence:
            persist_task = asyncio.create_task(self._persistence_loop())
            self._background_tasks.add(persist_task)
        
        logger.info(f"Service registry '{self.name}' started")
    
    async def stop(self) -> None:
        """Stop registry and cleanup"""
        self._shutdown_event.set()
        
        # Wait for background tasks to complete
        if self._background_tasks:
            await asyncio.gather(*self._background_tasks, return_exceptions=True)
        
        # Final persistence save
        if self.enable_persistence:
            self._save_to_persistence()
        
        logger.info(f"Service registry '{self.name}' stopped")
    
    async def register_service(self, registration: ServiceRegistration) -> bool:
        """Register a new service"""
        try:
            service_id = registration.service_id
            
            # Create service instance
            instance = ServiceInstance(
                registration=registration,
                status=RegistrationStatus.ACTIVE,
                health_check_url=self._build_health_check_url(registration)
            )
            
            # Store in registry
            self.services[service_id] = instance
            
            # Add to service groups
            self._add_to_groups(instance)
            
            # Notify handlers
            for handler in self.registration_handlers:
                try:
                    handler(instance)
                except Exception as e:
                    logger.error(f"Error in registration handler: {e}")
            
            logger.info(f"Registered service: {registration.service_name} ({service_id})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to register service {registration.service_id}: {e}")
            return False
    
    async def deregister_service(self, service_id: str) -> bool:
        """Deregister a service"""
        try:
            if service_id not in self.services:
                logger.warning(f"Service not found for deregistration: {service_id}")
                return False
            
            instance = self.services[service_id]
            instance.status = RegistrationStatus.DEREGISTERING
            
            # Remove from groups
            self._remove_from_groups(instance)
            
            # Notify handlers
            for handler in self.deregistration_handlers:
                try:
                    handler(instance)
                except Exception as e:
                    logger.error(f"Error in deregistration handler: {e}")
            
            # Remove from registry
            del self.services[service_id]
            
            logger.info(f"Deregistered service: {service_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to deregister service {service_id}: {e}")
            return False
    
    async def update_heartbeat(self, service_id: str) -> bool:
        """Update service heartbeat"""
        if service_id in self.services:
            instance = self.services[service_id]
            instance.last_heartbeat = datetime.now()
            instance.last_updated = datetime.now()
            
            # Reset consecutive failures on successful heartbeat
            if instance.consecutive_failures > 0:
                instance.consecutive_failures = 0
                if instance.status == RegistrationStatus.UNHEALTHY:
                    instance.status = RegistrationStatus.ACTIVE
                    self._notify_health_change(instance, ServiceStatus.HEALTHY)
            
            return True
        return False
    
    def get_service(self, service_id: str) -> Optional[ServiceInstance]:
        """Get service by ID"""
        return self.services.get(service_id)
    
    def get_services_by_name(self, service_name: str) -> List[ServiceInstance]:
        """Get all instances of a service by name"""
        return [
            instance for instance in self.services.values()
            if instance.registration.service_name == service_name
            and instance.status == RegistrationStatus.ACTIVE
        ]
    
    def get_services_by_capability(self, capability: str) -> List[ServiceInstance]:
        """Get services that have a specific capability"""
        return [
            instance for instance in self.services.values()
            if capability in instance.registration.capabilities
            and instance.status == RegistrationStatus.ACTIVE
        ]
    
    def get_services_by_tag(self, tag_key: str, tag_value: str) -> List[ServiceInstance]:
        """Get services with specific tag"""
        return [
            instance for instance in self.services.values()
            if instance.registration.tags.get(tag_key) == tag_value
            and instance.status == RegistrationStatus.ACTIVE
        ]
    
    def get_all_services(self, include_inactive: bool = False) -> List[ServiceInstance]:
        """Get all registered services"""
        if include_inactive:
            return list(self.services.values())
        else:
            return [
                instance for instance in self.services.values()
                if instance.status == RegistrationStatus.ACTIVE
            ]
    
    def get_service_endpoint(self, service_id: str, endpoint_path: str) -> Optional[ServiceEndpoint]:
        """Get specific endpoint from service"""
        instance = self.get_service(service_id)
        if not instance:
            return None
        
        for endpoint in instance.registration.endpoints:
            if endpoint.path == endpoint_path:
                return endpoint
        return None
    
    def find_service_for_endpoint(self, endpoint_path: str, method: str = "GET") -> Optional[ServiceInstance]:
        """Find a service that provides a specific endpoint"""
        for instance in self.get_all_services():
            for endpoint in instance.registration.endpoints:
                if endpoint.path == endpoint_path and endpoint.method.upper() == method.upper():
                    return instance
        return None
    
    def get_load_balanced_service(self, service_name: str, strategy: str = "round_robin") -> Optional[ServiceInstance]:
        """Get service instance using load balancing strategy"""
        instances = self.get_services_by_name(service_name)
        
        if not instances:
            return None
        
        if strategy == "round_robin":
            # Simple round-robin (would need state for true round-robin)
            return min(instances, key=lambda x: x.current_load)
        
        elif strategy == "least_loaded":
            return min(instances, key=lambda x: x.current_load)
        
        elif strategy == "best_response_time":
            return min(instances, key=lambda x: x.average_response_time_ms)
        
        elif strategy == "highest_success_rate":
            return max(instances, key=lambda x: x.success_rate)
        
        else:
            # Default to first available
            return instances[0]
    
    async def _health_check_loop(self) -> None:
        """Background health checking loop"""
        while not self._shutdown_event.is_set():
            try:
                await self._perform_health_checks()
                await asyncio.sleep(self.health_check_interval.total_seconds())
            except Exception as e:
                logger.error(f"Error in health check loop: {e}")
                await asyncio.sleep(10)  # Back off on error
    
    async def _perform_health_checks(self) -> None:
        """Perform health checks on all registered services"""
        health_check_tasks = []
        
        for service_id, instance in self.services.items():
            if instance.status in [RegistrationStatus.ACTIVE, RegistrationStatus.UNHEALTHY]:
                task = asyncio.create_task(self._check_service_health(service_id, instance))
                health_check_tasks.append(task)
        
        if health_check_tasks:
            await asyncio.gather(*health_check_tasks, return_exceptions=True)
    
    async def _check_service_health(self, service_id: str, instance: ServiceInstance) -> None:
        """Check health of a single service"""
        try:
            if not instance.health_check_url:
                # No health check URL, just check heartbeat timeout
                self._check_heartbeat_timeout(instance)
                return
            
            # Perform HTTP health check
            health_status = await self._perform_http_health_check(instance.health_check_url)
            
            if health_status == ServiceStatus.HEALTHY:
                if instance.status == RegistrationStatus.UNHEALTHY:
                    instance.status = RegistrationStatus.ACTIVE
                    instance.consecutive_failures = 0
                    self._notify_health_change(instance, health_status)
            else:
                instance.consecutive_failures += 1
                if instance.consecutive_failures >= 3:  # Configurable threshold
                    if instance.status == RegistrationStatus.ACTIVE:
                        instance.status = RegistrationStatus.UNHEALTHY
                        self._notify_health_change(instance, health_status)
            
            instance.last_updated = datetime.now()
            
        except Exception as e:
            logger.error(f"Health check failed for {service_id}: {e}")
            instance.consecutive_failures += 1
    
    async def _perform_http_health_check(self, health_url: str) -> ServiceStatus:
        """Perform HTTP health check"""
        try:
            import httpx
            
            async with httpx.AsyncClient() as client:
                response = await client.get(health_url, timeout=10)
                
                if response.status_code == 200:
                    # Try to parse response for detailed health info
                    try:
                        health_data = response.json()
                        if isinstance(health_data, dict):
                            status = health_data.get('status', 'healthy')
                            if status in ['healthy', 'ok', 'up']:
                                return ServiceStatus.HEALTHY
                            elif status in ['degraded', 'warning']:
                                return ServiceStatus.DEGRADED
                            else:
                                return ServiceStatus.UNHEALTHY
                    except:
                        # Plain text or invalid JSON, assume healthy if 200
                        return ServiceStatus.HEALTHY
                else:
                    return ServiceStatus.UNHEALTHY
                    
        except Exception:
            return ServiceStatus.UNHEALTHY
    
    def _check_heartbeat_timeout(self, instance: ServiceInstance) -> None:
        """Check if service heartbeat has timed out"""
        now = datetime.now()
        time_since_heartbeat = now - instance.last_heartbeat
        
        if time_since_heartbeat > self.heartbeat_timeout:
            if instance.status == RegistrationStatus.ACTIVE:
                instance.status = RegistrationStatus.INACTIVE
                instance.consecutive_failures += 1
                self._notify_health_change(instance, ServiceStatus.UNHEALTHY)
    
    async def _cleanup_loop(self) -> None:
        """Background cleanup loop"""
        while not self._shutdown_event.is_set():
            try:
                self._cleanup_inactive_services()
                await asyncio.sleep(self.cleanup_interval.total_seconds())
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
                await asyncio.sleep(30)
    
    def _cleanup_inactive_services(self) -> None:
        """Clean up inactive services"""
        now = datetime.now()
        cleanup_threshold = timedelta(hours=1)  # Configurable
        
        to_remove = []
        
        for service_id, instance in self.services.items():
            if instance.status == RegistrationStatus.INACTIVE:
                time_inactive = now - instance.last_updated
                if time_inactive > cleanup_threshold:
                    to_remove.append(service_id)
        
        for service_id in to_remove:
            instance = self.services[service_id]
            self._remove_from_groups(instance)
            del self.services[service_id]
            logger.info(f"Cleaned up inactive service: {service_id}")
    
    def _add_to_groups(self, instance: ServiceInstance) -> None:
        """Add service to relevant groups"""
        service_name = instance.registration.service_name
        
        if service_name not in self.service_groups:
            self.service_groups[service_name] = set()
        
        self.service_groups[service_name].add(instance.registration.service_id)
    
    def _remove_from_groups(self, instance: ServiceInstance) -> None:
        """Remove service from groups"""
        service_name = instance.registration.service_name
        service_id = instance.registration.service_id
        
        if service_name in self.service_groups:
            self.service_groups[service_name].discard(service_id)
            
            # Remove empty groups
            if not self.service_groups[service_name]:
                del self.service_groups[service_name]
    
    def _build_health_check_url(self, registration: ServiceRegistration) -> Optional[str]:
        """Build health check URL from service registration"""
        try:
            parsed_url = urlparse(registration.service_url)
            if parsed_url.scheme and parsed_url.netloc:
                return f"{registration.service_url}/health"
        except:
            pass
        return None
    
    def _notify_health_change(self, instance: ServiceInstance, new_status: ServiceStatus) -> None:
        """Notify handlers of health status change"""
        for handler in self.health_change_handlers:
            try:
                handler(instance, new_status)
            except Exception as e:
                logger.error(f"Error in health change handler: {e}")
    
    async def _persistence_loop(self) -> None:
        """Background persistence loop"""
        while not self._shutdown_event.is_set():
            try:
                self._save_to_persistence()
                await asyncio.sleep(60)  # Save every minute
            except Exception as e:
                logger.error(f"Error in persistence loop: {e}")
                await asyncio.sleep(60)
    
    def _save_to_persistence(self) -> None:
        """Save registry state to persistent storage"""
        try:
            if not self.enable_persistence:
                return
            
            data = {
                'services': {
                    service_id: instance.to_dict() 
                    for service_id, instance in self.services.items()
                },
                'service_groups': {
                    group: list(services) 
                    for group, services in self.service_groups.items()
                },
                'saved_at': datetime.now().isoformat()
            }
            
            with open(self.persistence_path, 'w') as f:
                json.dump(data, f, indent=2, default=str)
                
        except Exception as e:
            logger.error(f"Failed to save registry to persistence: {e}")
    
    def _load_from_persistence(self) -> None:
        """Load registry state from persistent storage"""
        try:
            with open(self.persistence_path, 'r') as f:
                data = json.load(f)
            
            # Load services
            for service_id, service_data in data.get('services', {}).items():
                try:
                    instance = ServiceInstance.from_dict(service_data)
                    # Mark as inactive initially (will be activated by heartbeat)
                    instance.status = RegistrationStatus.INACTIVE
                    self.services[service_id] = instance
                except Exception as e:
                    logger.error(f"Failed to load service {service_id}: {e}")
            
            # Load service groups
            for group, service_ids in data.get('service_groups', {}).items():
                self.service_groups[group] = set(service_ids)
            
            logger.info(f"Loaded {len(self.services)} services from persistence")
            
        except FileNotFoundError:
            logger.info("No persistence file found, starting with empty registry")
        except Exception as e:
            logger.error(f"Failed to load registry from persistence: {e}")
    
    # Event handler registration
    
    def on_service_registered(self, handler: Callable[[ServiceInstance], None]) -> None:
        """Register service registration event handler"""
        self.registration_handlers.append(handler)
    
    def on_service_deregistered(self, handler: Callable[[ServiceInstance], None]) -> None:
        """Register service deregistration event handler"""
        self.deregistration_handlers.append(handler)
    
    def on_health_changed(self, handler: Callable[[ServiceInstance, ServiceStatus], None]) -> None:
        """Register health status change event handler"""
        self.health_change_handlers.append(handler)


# Factory function
def create_service_registry(
    name: str = "default",
    enable_persistence: bool = True,
    **kwargs
) -> ServiceRegistry:
    """Create service registry instance"""
    return ServiceRegistry(name=name, enable_persistence=enable_persistence, **kwargs)