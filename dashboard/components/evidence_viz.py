"""
Evidence visualization component wrappers for the dashboard.
Uses advanced components from pdt_dashboard_system when available,
or provides minimal Plotly/Dash fallbacks otherwise.
"""
from __future__ import annotations

from typing import Optional

# Optional UI dependencies
try:  # pragma: no cover - optional
    from dash import html, dcc
    import plotly.express as px
except Exception:  # pragma: no cover
    html = None  # type: ignore
    dcc = None  # type: ignore
    px = None  # type: ignore

# Optional richer components
try:
    from .pdt_dashboard_system import EvidenceVisualizer  # type: ignore
except Exception:  # pragma: no cover
    EvidenceVisualizer = None  # type: ignore


def get_evidence_visualization_component(df=None, relationships=None) -> Optional[object]:
    """Return a Dash component for visualizing evidence.

    Prefers EvidenceVisualizer from pdt_dashboard_system if available; otherwise builds a
    simple scatter/histogram view using Plotly Express.
    """
    if EvidenceVisualizer is not None and html and dcc:
        vis = EvidenceVisualizer()
        # Minimal fallback path: if df provided and has expected columns
        if df is not None and hasattr(df, "__len__"):
            try:
                return vis.create_temporal_heatmap(df)
            except Exception:
                pass
        # Return an empty container if data not provided
        return html.Div([html.P("No evidence data to visualize")])

    # Simple fallback using px
    if not (html and dcc and px and df is not None):
        return None
    cols = list(getattr(df, "columns", []))
    x = cols[0] if cols else None
    y = cols[1] if len(cols) > 1 else None
    if x and y:
        fig = px.scatter(df, x=x, y=y, title="Evidence Scatter (fallback)")
        return html.Div([dcc.Graph(figure=fig)])
    return html.Div([html.P("Evidence visualization unavailable")])
