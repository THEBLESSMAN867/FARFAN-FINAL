"""
Mapping functionality for data transformation and field mapping
"""

from typing import Dict, Any, List, Optional, Union, Callable
from dataclasses import dataclass
from abc import ABC, abstractmethod


@dataclass
class FieldMapping:
    """Represents a field mapping configuration"""
    source_field: str
    target_field: str
    transform_function: Optional[Callable] = None
    default_value: Any = None
    required: bool = True


class MappingEngine(ABC):
    """Abstract base class for mapping engines"""
    
    @abstractmethod
    def map_data(self, source_data: Dict[str, Any], 
                 mapping_config: List[FieldMapping]) -> Dict[str, Any]:
        """Map source data to target structure"""
        pass


class SimpleMappingEngine(MappingEngine):
    """Simple implementation of mapping engine"""
    
    def map_data(self, source_data: Dict[str, Any], 
                 mapping_config: List[FieldMapping]) -> Dict[str, Any]:
        """Map source data using provided configuration"""
        result = {}
        
        for mapping in mapping_config:
            source_value = source_data.get(mapping.source_field)
            
            if source_value is None and mapping.required:
                if mapping.default_value is not None:
                    source_value = mapping.default_value
                else:
                    raise ValueError(f"Required field {mapping.source_field} not found")
            
            if source_value is not None:
                if mapping.transform_function:
                    try:
                        result[mapping.target_field] = mapping.transform_function(source_value)
                    except Exception as e:
                        raise ValueError(f"Transform failed for {mapping.source_field}: {e}")
                else:
                    result[mapping.target_field] = source_value
        
        return result


class DataMapper:
    """Main data mapping utility class"""
    
    def __init__(self, engine: MappingEngine = None):
        self.engine = engine or SimpleMappingEngine()
    
    def create_mapping(self, source_field: str, target_field: str,
                      transform_fn: Optional[Callable] = None,
                      default: Any = None, required: bool = True) -> FieldMapping:
        """Create a field mapping configuration"""
        return FieldMapping(
            source_field=source_field,
            target_field=target_field, 
            transform_function=transform_fn,
            default_value=default,
            required=required
        )
    
    def apply_mapping(self, data: Dict[str, Any], 
                     mappings: List[FieldMapping]) -> Dict[str, Any]:
        """Apply mappings to data"""
        return self.engine.map_data(data, mappings)
    
    def batch_map(self, data_list: List[Dict[str, Any]],
                  mappings: List[FieldMapping]) -> List[Dict[str, Any]]:
        """Apply mappings to a list of data items"""
        return [self.apply_mapping(item, mappings) for item in data_list]


# Common transform functions
def to_upper(value: str) -> str:
    """Transform string to uppercase"""
    return str(value).upper()


def to_lower(value: str) -> str:
    """Transform string to lowercase"""
    return str(value).lower()


def to_int(value: Union[str, int, float]) -> int:
    """Transform value to integer"""
    return int(value)


def to_float(value: Union[str, int, float]) -> float:
    """Transform value to float"""
    return float(value)


# Default mapper instance
default_mapper = DataMapper()

__all__ = [
    "FieldMapping",
    "MappingEngine", 
    "SimpleMappingEngine",
    "DataMapper",
    "default_mapper",
    "to_upper",
    "to_lower", 
    "to_int",
    "to_float"
]