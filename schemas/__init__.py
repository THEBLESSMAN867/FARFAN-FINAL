"""
Comprehensive microservices contract system with versioned schemas.
"""

from .contract_models import *
from .version_metadata import *
from .event_schemas import *
from .api_models import *

__version__ = "1.0.0"
__contract_version__ = "v1"

__all__ = [
    # Version metadata
    "ContractVersion",
    "SchemaMetadata", 
    "BackwardCompatibilityMarker",
    
    # Contract models
    "ServiceContract",
    "RequestContract",
    "ResponseContract",
    "EventContract",
    "ErrorContract",
    
    # Inter-service communication
    "InterServiceMessage",
    "ServiceRequest",
    "ServiceResponse",
    "EventPayload",
    
    # Quality gates
    "QualityGate",
    "SLOThreshold",
    "ValidationRule",
    
    # API models (existing)
    "PDTProcessingRequest",
    "PDTProcessingResponse",
    "ModelTrainingRequest",
    "ModelTrainingResponse",
    "SystemStatusResponse",
    "ErrorResponse"
]