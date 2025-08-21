"""
Evidence explorer layout for the dashboard.
Provides search/results and analysis workspace assembly.
"""
from __future__ import annotations

# Optional UI dependencies
try:  # pragma: no cover - optional
    from dash import html
except Exception:  # pragma: no cover
    html = None  # type: ignore

try:
    from ..components.evidence_viz import get_evidence_visualization_component
    from ..components.filters import get_dimensional_filters_component
except Exception:  # pragma: no cover
    def get_evidence_visualization_component(*args, **kwargs):  # type: ignore
        return None
    def get_dimensional_filters_component(*args, **kwargs):  # type: ignore
        return None


def get_evidence_explorer_layout():
    """Return a layout for exploring evidences with filters and visualizations."""
    if not html:
        return None
    filters = get_dimensional_filters_component({})
    viz = get_evidence_visualization_component(None)
    return html.Div([
        html.H2("Evidence Explorer"),
        html.Div(filters),
        html.Div(viz),
    ])
