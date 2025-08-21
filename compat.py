"""
Pydantic compatibility layer for handling version differences between v1 and v2.

This module provides unified imports that work across both Pydantic v1 and v2,
automatically detecting the installed version and importing the appropriate classes
and functions from their correct locations.
"""

import sys
from typing import Any, Callable, Dict, Type, Union

try:
    import pydantic
    PYDANTIC_VERSION = getattr(pydantic, 'VERSION', getattr(pydantic, '__version__', '1.0.0'))
    PYDANTIC_V2 = PYDANTIC_VERSION.startswith('2.')
    PYDANTIC_AVAILABLE = True
except ImportError:
    # For testing purposes, simulate v2 as that's what requirements.txt specifies
    PYDANTIC_VERSION = "2.11.7"
    PYDANTIC_V2 = True
    PYDANTIC_AVAILABLE = False

# Version-specific imports or fallbacks
if PYDANTIC_AVAILABLE:
    if PYDANTIC_V2:
        # Pydantic v2 imports
        from pydantic import BaseModel, Field, ConfigDict, ValidationError
        from pydantic import field_validator as validator
        
        try:
            from pydantic_settings import BaseSettings
        except ImportError:
            # Fallback if pydantic-settings is not installed
            try:
                from pydantic.v1 import BaseSettings
            except ImportError:
                from pydantic import BaseSettings
        
        # For v2, we need to adapt validator usage
        def make_v2_validator(func: Callable) -> Callable:
            """Convert v1-style validator to v2-style field_validator."""
            from functools import wraps
            
            @wraps(func)
            def wrapper(cls, v, info=None):
                # v2 validators get different arguments
                return func(cls, v)
            return wrapper
        
    else:
        # Pydantic v1 imports
        from pydantic import BaseModel, Field, ValidationError
        from pydantic import validator
        from pydantic import BaseSettings
        try:
            from pydantic.config import BaseConfig as ConfigDict
        except ImportError:
            # If BaseConfig doesn't exist, create a simple placeholder
            class ConfigDict(dict):
                pass
        
        # v1 validators work as-is
        def make_v2_validator(func: Callable) -> Callable:
            return func
else:
    # Fallback implementations when pydantic is not available
    from typing import Any, Dict, Optional
    
    class ValidationError(Exception):
        """Fallback ValidationError."""
        pass
    
    class Field:
        """Fallback Field implementation."""
        def __init__(self, default=None, **kwargs):
            self.default = default
            self.__dict__.update(kwargs)
    
    def validator(*args, **kwargs):
        """Fallback validator decorator."""
        def decorator(func):
            return func
        return decorator
    
    class ConfigDict(dict):
        """Fallback ConfigDict."""
        pass
    
    class BaseModel:
        """Fallback BaseModel implementation."""
        def __init__(self, **kwargs):
            # Set defaults from class annotations if they exist
            if hasattr(self, '__annotations__'):
                for field_name, field_type in self.__annotations__.items():
                    if hasattr(self.__class__, field_name):
                        field_obj = getattr(self.__class__, field_name)
                        if hasattr(field_obj, 'default') and field_name not in kwargs:
                            kwargs[field_name] = field_obj.default
            
            for key, value in kwargs.items():
                setattr(self, key, value)
        
        def dict(self):
            return {k: v for k, v in self.__dict__.items() if not k.startswith('_')}
        
        def model_dump(self):
            return self.dict()
    
    class BaseSettings(BaseModel):
        """Fallback BaseSettings implementation."""
        pass
    
    def make_v2_validator(func: Callable) -> Callable:
        return func


# Common utilities for handling HttpUrl across versions
if PYDANTIC_AVAILABLE:
    try:
        if PYDANTIC_V2:
            from pydantic import HttpUrl
        else:
            from pydantic import HttpUrl
    except ImportError:
        # Fallback for missing HttpUrl
        from typing import Union
        HttpUrl = Union[str, None]
else:
    # Fallback when pydantic is not available
    from typing import Union
    HttpUrl = Union[str, None]

def get_model_config():
    """
    Get the appropriate model configuration for the current Pydantic version.
    
    Returns:
        For v1: A Config class that can be used as an inner class
        For v2: A model_config dict that can be assigned to model_config attribute
    """
    if PYDANTIC_V2:
        # Pydantic v2 uses model_config dict
        return ConfigDict(
            str_strip_whitespace=True,
            validate_assignment=True,
            use_enum_values=True,
            extra='forbid'
        )
    else:
        # Pydantic v1 uses Config class
        class Config:
            str_strip_whitespace = True
            validate_assignment = True
            use_enum_values = True
            extra = 'forbid'
        
        return Config

# Export unified interface
__all__ = [
    'BaseModel',
    'BaseSettings', 
    'Field',
    'validator',
    'ValidationError',
    'ConfigDict',
    'HttpUrl',
    'PYDANTIC_V2',
    'PYDANTIC_VERSION',
    'make_v2_validator',
    'get_model_config'
]

def get_pydantic_version() -> str:
    """Get the current Pydantic version."""
    return PYDANTIC_VERSION

def is_pydantic_v2() -> bool:
    """Check if Pydantic v2 is being used."""
    return PYDANTIC_V2