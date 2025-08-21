"""
Shared Pydantic Schemas for Microservices Contract Management

This module provides shared schemas for request/response validation across
all FastAPI endpoints in the microservices ecosystem.
"""

from .base import *
from .events import *
from .versioning import *
from .validators import *