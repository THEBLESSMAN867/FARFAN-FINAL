"""
Main Dash application for the Multi-Criteria Analysis Dashboard.

This file is dependency-tolerant. If Dash/Bootstrap are not installed, an
`app` placeholder is still defined so that imports succeed in constrained envs.
"""
from __future__ import annotations

# Optional UI dependencies
try:  # pragma: no cover - optional
    import dash
    from dash import html, dcc
    import dash_bootstrap_components as dbc
except Exception:  # pragma: no cover
    dash = None  # type: ignore
    html = None  # type: ignore
    dcc = None  # type: ignore
    dbc = None  # type: ignore

# Layout providers
try:
    from .layouts.overview import get_overview_layout
    from .layouts.detailed_analysis import get_detailed_analysis_layout
    from .layouts.evidence_explorer import get_evidence_explorer_layout
except Exception:  # pragma: no cover
    def get_overview_layout():  # type: ignore
        return None
    def get_detailed_analysis_layout():  # type: ignore
        return None
    def get_evidence_explorer_layout():  # type: ignore
        return None


if dash and html and dcc:
    external = [dbc.themes.BOOTSTRAP] if dbc else []
    app = dash.Dash(__name__, external_stylesheets=external)
    app.title = "PDT Dashboard"

    tabs_children = []
    ov = get_overview_layout()
    da = get_detailed_analysis_layout()
    ee = get_evidence_explorer_layout()
    if ov is not None:
        tabs_children.append(dcc.Tab(label="Overview", children=ov))
    if da is not None:
        tabs_children.append(dcc.Tab(label="Detailed", children=da))
    if ee is not None:
        tabs_children.append(dcc.Tab(label="Explorer", children=ee))

    if tabs_children:
        content = dcc.Tabs(children=tabs_children)
    else:
        content = html.Div([html.P("Dashboard UI dependencies not fully available.")])

    app.layout = html.Div([
        html.H1("Multi-Criteria Analysis Dashboard"),
        content
    ])
else:  # Fallback placeholder
    class _PlaceholderApp:
        title = "PDT Dashboard (placeholder)"
    app = _PlaceholderApp()  # type: ignore
