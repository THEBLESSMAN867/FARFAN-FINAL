"""
Query Optimization public API

This package provides a stable root import path for the Query Optimizer under the
orchestrator/choreographer domain. The canonical implementation lives in
farfan_v2.core.models.query_optimization_query_optimizer.

Usage:
    from query_optimization import QueryOptimizer, OptimizerConfig
"""
from __future__ import annotations

try:
    # Canonical implementation
    from farfan_v2.core.models.query_optimization_query_optimizer import (
        QueryOptimizer,
        OptimizerConfig,
        ExplainPlan,
        PhaseMetrics,
        SystemLoad,
    )
except Exception as _e:  # Fallback for environments missing farfan_v2
    # Provide a minimal placeholder to avoid import errors; real functionality requires canonical module
    class QueryOptimizer:  # type: ignore
        def __init__(self, *args, **kwargs):
            raise ImportError(
                "Canonical QueryOptimizer not available. Ensure farfan_v2.core.models.query_optimization_query_optimizer is in PYTHONPATH."
            )

    class OptimizerConfig:  # type: ignore
        pass

    class ExplainPlan:  # type: ignore
        pass

    class PhaseMetrics:  # type: ignore
        pass

    class SystemLoad:  # type: ignore
        pass

__all__ = [
    "QueryOptimizer",
    "OptimizerConfig",
    "ExplainPlan",
    "PhaseMetrics",
    "SystemLoad",
]
