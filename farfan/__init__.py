"""
F.A.R.F.A.N - Technical Document Processing System

A comprehensive system for processing and analyzing technical documents,
specifically designed for PDT (Planes de Desarrollo Territorial) files.
"""

__version__ = "1.2.0"
__author__ = "PDT Processing Team"

from farfan.core import *
from farfan.schemas import *

# Main system components
__all__ = [
    "core",
    "microservices", 
    "adapters",
    "schemas",
    "utils"
]