"""
Automated quality gates for schema compatibility and performance benchmarks.

This module provides automated validation of schema changes, performance
regression detection, and deployment approval gates based on predefined
quality criteria.
"""

from .schema_gates import *
from .performance_gates import *
from .compatibility_gates import *
from .deployment_gates import *