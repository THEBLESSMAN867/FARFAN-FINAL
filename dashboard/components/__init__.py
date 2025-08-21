"""
Dashboard components public API.

This package exposes lightweight factories for UI components and optionally
re-exports richer classes from pdt_dashboard_system when available.
"""
from __future__ import annotations

# Factories (safe, dependency-guarded)
from .score_display import get_score_display_component  # noqa: F401
from .evidence_viz import get_evidence_visualization_component  # noqa: F401
from .filters import get_dimensional_filters_component  # noqa: F401

# Optional re-exports from the consolidated module
try:  # pragma: no cover - optional
    from .pdt_dashboard_system import (
        ScoreDisplayComponents,
        EvidenceVisualizer,
        AdvancedFilters,
        OverviewLayout,
        EvidenceExplorerLayout,
        AdvancedDataProcessor,
        CacheManager,
        StreamingAggregator,
        OLAPCube,
        ProcessingConfig,
    )
except Exception:  # pragma: no cover
    # Define dummies for type checkers; not exported if unavailable
    ScoreDisplayComponents = EvidenceVisualizer = AdvancedFilters = None  # type: ignore
    OverviewLayout = EvidenceExplorerLayout = None  # type: ignore
    AdvancedDataProcessor = CacheManager = StreamingAggregator = OLAPCube = ProcessingConfig = None  # type: ignore

__all__ = [
    "get_score_display_component",
    "get_evidence_visualization_component",
    "get_dimensional_filters_component",
    # Optional rich components (may be missing at runtime)
    "ScoreDisplayComponents",
    "EvidenceVisualizer",
    "AdvancedFilters",
    "OverviewLayout",
    "EvidenceExplorerLayout",
    "AdvancedDataProcessor",
    "CacheManager",
    "StreamingAggregator",
    "OLAPCube",
    "ProcessingConfig",
]
