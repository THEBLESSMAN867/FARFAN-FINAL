"""
Detailed analysis layout for the dashboard.
Combines score details and evidence visualizations.
"""
from __future__ import annotations

# Optional UI dependencies
try:  # pragma: no cover - optional
    from dash import html
except Exception:  # pragma: no cover
    html = None  # type: ignore

try:
    from ..components.score_display import get_score_display_component
    from ..components.evidence_viz import get_evidence_visualization_component
except Exception:  # pragma: no cover
    def get_score_display_component(*args, **kwargs):  # type: ignore
        return None
    def get_evidence_visualization_component(*args, **kwargs):  # type: ignore
        return None


def get_detailed_analysis_layout():
    """Return a layout focused on detailed score analysis and evidences."""
    if not html:
        return None
    score = get_score_display_component({"global": 0.63})
    evidence = get_evidence_visualization_component(None)
    return html.Div([
        html.H2("Detailed Analysis"),
        html.Div(score),
        html.Div(evidence),
    ])
