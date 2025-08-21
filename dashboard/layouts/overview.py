"""
Overview layout for the dashboard.
Composes score display and filters into a simple layout.
"""
from __future__ import annotations

# Optional UI dependencies
try:  # pragma: no cover - optional
    from dash import html
except Exception:  # pragma: no cover
    html = None  # type: ignore

try:
    from ..components.score_display import get_score_display_component
    from ..components.filters import get_dimensional_filters_component
except Exception:  # pragma: no cover
    def get_score_display_component(*args, **kwargs):  # type: ignore
        return None
    def get_dimensional_filters_component(*args, **kwargs):  # type: ignore
        return None


def get_overview_layout():
    """Return a Dash layout containing high-level metrics and filters."""
    if not html:
        return None
    score = get_score_display_component({"global": 0.72})
    filters = get_dimensional_filters_component({})
    return html.Div([
        html.H2("Overview"),
        html.Div(score),
        html.Div(filters),
    ])
