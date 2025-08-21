"""
Dimensional filters component wrappers for the dashboard.
Uses AdvancedFilters from pdt_dashboard_system when available, with a safe fallback.
"""
from __future__ import annotations

from typing import Dict, Any

# Optional UI dependencies
try:  # pragma: no cover - optional
    from dash import html
except Exception:  # pragma: no cover
    html = None  # type: ignore

# Optional richer components
try:
    from .pdt_dashboard_system import AdvancedFilters  # type: ignore
except Exception:  # pragma: no cover
    AdvancedFilters = None  # type: ignore


def get_dimensional_filters_component(context: Dict[str, Any] | None = None):
    """Return a Dash component with dimensional filters.

    Attempts to use AdvancedFilters if available; otherwise returns a placeholder.
    """
    if AdvancedFilters is not None and html:
        try:
            af = AdvancedFilters()
            return af.create_composite_filter_layout()
        except Exception:
            pass
    if not html:
        return None
    return html.Div([html.P("Filters unavailable (missing dependencies)")])
