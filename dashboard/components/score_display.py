"""
Dashboard score display component wrappers.

Provides a simple factory function to build a score display using Plotly/Dash.
If the richer implementation in pdt_dashboard_system is available, we delegate to it.
"""
from __future__ import annotations

from typing import Dict, Any

# Optional UI dependencies
try:  # pragma: no cover - optional
    from dash import html, dcc
    import plotly.graph_objects as go
except Exception:  # pragma: no cover
    html = None  # type: ignore
    dcc = None  # type: ignore
    go = None  # type: ignore

# Optional richer components
try:
    from .pdt_dashboard_system import ScoreDisplayComponents  # type: ignore
except Exception:  # pragma: no cover
    ScoreDisplayComponents = None  # type: ignore


def get_score_display_component(metrics: Dict[str, Any] | None = None):
    """Return a Dash component visualizing key scores.

    - If ScoreDisplayComponents is available, uses its gauge and cards.
    - Otherwise, returns a minimal number card using plotly/dash.
    """
    if ScoreDisplayComponents is not None and html and dcc:
        comp = ScoreDisplayComponents()
        value = float((metrics or {}).get("global", 0.0) * 100.0)
        gauge = comp.create_gauge_chart(value=value, title="Score Global")
        cards = comp.create_score_cards({"global": {"precision": 0.8, "recall": 0.75, "f1": 0.77}})
        return html.Div([gauge, cards])

    # Fallback minimal card
    if not (html and dcc and go):
        return None
    value = float((metrics or {}).get("global", 0.0) * 100.0)
    fig = go.Figure(go.Indicator(mode="number", value=value, title={"text": "Score Global"}))
    return html.Div([dcc.Graph(figure=fig)])
