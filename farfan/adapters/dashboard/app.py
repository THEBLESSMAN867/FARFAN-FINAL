"""
Main Dash application with multi-page routing and responsive layouts.
"""

import dash
from dash import dcc, html, Input, Output, State, callback
import dash_bootstrap_components as dbc
from dashboard.layouts.overview import get_overview_layout
from dashboard.layouts.detailed_analysis import get_detailed_analysis_layout
from dashboard.layouts.evidence_explorer import get_evidence_explorer_layout
from dashboard.layouts.comprehensive_analysis import get_comprehensive_analysis_layout
from dashboard.data.connection import DatabaseConnection
from dashboard.data.pdt_data_adapter import PDTDataAdapter

# Initialize Dash app with Bootstrap theme for responsive design
app = dash.Dash(
    __name__,
    external_stylesheets=[
        dbc.themes.BOOTSTRAP, 
        dbc.icons.FONT_AWESOME,
        "/assets/dashboard.css"  # Custom strategic color and typography system
    ],
    suppress_callback_exceptions=True,
    meta_tags=[
        {"name": "viewport", "content": "width=device-width, initial-scale=1"}
    ]
)

app.title = "Multi-Criteria Analysis Dashboard"

# Initialize database connection and PDT adapter
db = DatabaseConnection()
pdt_adapter = PDTDataAdapter()

# Import callbacks after app initialization
from dashboard.callbacks import pdt_analysis_callbacks

# Navigation component
navbar = dbc.NavbarSimple(
    children=[
        dbc.NavItem(dbc.NavLink("Overview", href="/", id="nav-overview")),
        dbc.NavItem(dbc.NavLink("Traditional Analysis", href="/analysis", id="nav-analysis")),
        dbc.NavItem(dbc.NavLink("PDT Analysis", href="/pdt-analysis", id="nav-pdt-analysis")),
        dbc.NavItem(dbc.NavLink("Evidence Explorer", href="/evidence", id="nav-evidence")),
    ],
    brand="Multi-Criteria Analysis Dashboard",
    brand_href="/",
    color="primary",
    dark=True,
    fluid=True,
)

# Main app layout with routing
app.layout = dbc.Container([
    dcc.Location(id="url", refresh=False),
    navbar,
    html.Div(id="page-content", className="mt-4"),
    # Store components for sharing data between callbacks
    dcc.Store(id="scores-data", storage_type="session"),
    dcc.Store(id="evidence-data", storage_type="session"),
    dcc.Store(id="filter-state", storage_type="session"),
], fluid=True, className="px-0")


@callback(
    Output("page-content", "children"),
    Input("url", "pathname")
)
def display_page(pathname):
    """Route handler for different pages."""
    if pathname == "/analysis":
        return get_detailed_analysis_layout()
    elif pathname == "/pdt-analysis":
        return get_comprehensive_analysis_layout()
    elif pathname == "/evidence":
        return get_evidence_explorer_layout()
    else:  # Default to overview
        return get_overview_layout()


@callback(
    [Output("nav-overview", "active"),
     Output("nav-analysis", "active"),
     Output("nav-pdt-analysis", "active"),
     Output("nav-evidence", "active")],
    Input("url", "pathname")
)
def update_nav_active(pathname):
    """Update active navigation item based on current page."""
    return (
        pathname == "/",
        pathname == "/analysis",
        pathname == "/pdt-analysis",
        pathname == "/evidence"
    )


if __name__ == "__main__":
    app.run_server(debug=True, host="0.0.0.0", port=8050)