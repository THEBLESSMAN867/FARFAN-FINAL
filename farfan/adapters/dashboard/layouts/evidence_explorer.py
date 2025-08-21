"""
Evidence explorer page layout for deep-dive into evidence data and relationships.
"""

from dash import html, dcc, callback, Input, Output, State
import dash_bootstrap_components as dbc
from dashboard.components.evidence_viz import get_evidence_visualization_component
from dashboard.components.filters import get_dimensional_filters_component
from dashboard.data.connection import DatabaseConnection


def get_evidence_explorer_layout() -> html.Div:
    """Get the evidence explorer page layout."""
    
    db = DatabaseConnection()
    filter_options = db.get_dimensional_filters()
    
    return dbc.Container([
        # Page header
        dbc.Row([
            dbc.Col([
                html.H2("Evidence Explorer", className="mb-4"),
                html.P("Explore evidence data, relationships, and quality metrics with advanced filtering and visualization tools.", 
                       className="text-muted mb-4")
            ])
        ]),
        
        # Main content area
        dbc.Row([
            # Filters sidebar
            dbc.Col([
                get_dimensional_filters_component(filter_options),
                
                # Evidence-specific filters
                html.Hr(className="my-3"),
                html.Div([
                    html.H6("Evidence Filters", className="mb-3"),
                    
                    html.Label("Quality Threshold", className="form-label"),
                    dcc.Slider(
                        id="quality-threshold-slider",
                        min=0,
                        max=1,
                        step=0.1,
                        value=0.5,
                        marks={i/10: f"{i/10:.1f}" for i in range(0, 11, 2)},
                        className="mb-3"
                    ),
                    
                    html.Label("Evidence Relationship", className="form-label"),
                    dcc.Dropdown(
                        id="evidence-relationship-filter",
                        options=[
                            {"label": "Supports", "value": "supports"},
                            {"label": "Contradicts", "value": "contradicts"},
                            {"label": "Neutral", "value": "neutral"},
                            {"label": "All", "value": "all"}
                        ],
                        value="all",
                        className="mb-3"
                    ),
                    
                    dbc.Switch(
                        id="show-relationships-switch",
                        label="Show Evidence Relationships",
                        value=True,
                        className="mb-3"
                    )
                ])
            ], width=3, className="pe-4"),
            
            # Main evidence content
            dbc.Col([
                # Evidence exploration tabs
                dbc.Tabs([
                    dbc.Tab(label="Evidence Overview", tab_id="evidence-overview-tab"),
                    dbc.Tab(label="Relationship Network", tab_id="network-tab"),
                    dbc.Tab(label="Quality Analysis", tab_id="quality-tab"),
                    dbc.Tab(label="Evidence Search", tab_id="search-tab")
                ], id="evidence-tabs", active_tab="evidence-overview-tab"),
                
                html.Hr(className="my-3"),
                
                # Tab content
                html.Div(id="evidence-tab-content")
            ], width=9)
        ]),
        
        # Evidence analysis tools
        dbc.Row([
            dbc.Col([
                html.Hr(className="my-4"),
                html.H5("Evidence Analysis Tools", className="mb-3"),
                dbc.ButtonGroup([
                    dbc.Button([
                        html.I(className="fas fa-search me-2"),
                        "Advanced Search"
                    ], id="advanced-search-btn", color="outline-primary", size="sm"),
                    dbc.Button([
                        html.I(className="fas fa-project-diagram me-2"),
                        "Relationship Mapping"
                    ], id="relationship-mapping-btn", color="outline-secondary", size="sm"),
                    dbc.Button([
                        html.I(className="fas fa-chart-pie me-2"),
                        "Quality Report"
                    ], id="quality-report-btn", color="outline-info", size="sm"),
                    dbc.Button([
                        html.I(className="fas fa-file-export me-2"),
                        "Export Evidence"
                    ], id="export-evidence-btn", color="outline-success", size="sm")
                ])
            ], width=12)
        ])
    ], fluid=True)


def get_evidence_overview_content() -> html.Div:
    """Get the evidence overview tab content."""
    return html.Div([
        # Main evidence visualization component
        get_evidence_visualization_component(),
        
        # Additional summary statistics
        dbc.Row([
            dbc.Col([
                html.H5("Evidence Summary Statistics", className="mb-3"),
                html.Div(id="evidence-summary-stats")
            ], width=12)
        ], className="mt-4")
    ])


def get_network_content() -> html.Div:
    """Get the relationship network tab content."""
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H5("Evidence Relationship Network", className="mb-3"),
                html.P("Interactive network visualization showing relationships between evidence items, plans, and criteria.", 
                       className="text-muted"),
                
                # Placeholder for D3.js network visualization
                html.Div([
                    html.Div(
                        id="evidence-network-d3",
                        className="border rounded p-4",
                        style={"height": "600px", "background-color": "#f8f9fa"},
                        children=[
                            html.Div([
                                html.I(className="fas fa-project-diagram fa-3x text-muted mb-3"),
                                html.H5("D3.js Network Visualization", className="text-muted"),
                                html.P("Advanced network visualization will be integrated here", 
                                       className="text-muted"),
                                html.P("Features will include:", className="text-muted"),
                                html.Ul([
                                    html.Li("Interactive node manipulation"),
                                    html.Li("Dynamic relationship filtering"),
                                    html.Li("Evidence clustering"),
                                    html.Li("Plan-evidence connections"),
                                    html.Li("Criteria impact visualization")
                                ], className="text-muted text-start")
                            ], className="text-center pt-5")
                        ]
                    )
                ]),
                
                # Network controls
                html.Div([
                    html.H6("Network Controls", className="mb-3 mt-4"),
                    dbc.Row([
                        dbc.Col([
                            html.Label("Layout Algorithm", className="form-label"),
                            dcc.Dropdown(
                                id="network-layout-selector",
                                options=[
                                    {"label": "Force-Directed", "value": "force"},
                                    {"label": "Hierarchical", "value": "hierarchical"},
                                    {"label": "Circular", "value": "circular"},
                                    {"label": "Grid", "value": "grid"}
                                ],
                                value="force",
                                className="mb-3"
                            )
                        ], width=3),
                        dbc.Col([
                            html.Label("Node Size By", className="form-label"),
                            dcc.Dropdown(
                                id="node-size-selector",
                                options=[
                                    {"label": "Relevance Score", "value": "relevance"},
                                    {"label": "Confidence Level", "value": "confidence"},
                                    {"label": "Connection Count", "value": "connections"},
                                    {"label": "Uniform", "value": "uniform"}
                                ],
                                value="relevance",
                                className="mb-3"
                            )
                        ], width=3),
                        dbc.Col([
                            html.Label("Color By", className="form-label"),
                            dcc.Dropdown(
                                id="node-color-selector",
                                options=[
                                    {"label": "Evidence Type", "value": "evidence_type"},
                                    {"label": "Source Type", "value": "source_type"},
                                    {"label": "Plan", "value": "plan_id"},
                                    {"label": "Quality Score", "value": "quality"}
                                ],
                                value="evidence_type",
                                className="mb-3"
                            )
                        ], width=3),
                        dbc.Col([
                            html.Label("Relationship Strength", className="form-label"),
                            dcc.Slider(
                                id="relationship-strength-slider",
                                min=0,
                                max=1,
                                step=0.1,
                                value=0.3,
                                marks={i/10: f"{i/10:.1f}" for i in range(0, 11, 5)},
                                className="mb-3"
                            )
                        ], width=3)
                    ])
                ])
            ], width=12)
        ])
    ])


def get_quality_analysis_content() -> html.Div:
    """Get the quality analysis tab content."""
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H5("Evidence Quality Metrics", className="mb-3"),
                dcc.Graph(id="quality-distribution-chart")
            ], width=6),
            dbc.Col([
                html.H5("Quality by Source Type", className="mb-3"),
                dcc.Graph(id="quality-by-source-chart")
            ], width=6)
        ]),
        
        dbc.Row([
            dbc.Col([
                html.H5("Confidence vs Relevance Analysis", className="mb-3"),
                dcc.Graph(id="confidence-relevance-scatter")
            ], width=6),
            dbc.Col([
                html.H5("Quality Trends Over Time", className="mb-3"),
                dcc.Graph(id="quality-trends-chart")
            ], width=6)
        ], className="mt-4"),
        
        dbc.Row([
            dbc.Col([
                html.H5("Quality Assessment Summary", className="mb-3"),
                html.Div(id="quality-assessment-table")
            ], width=12)
        ], className="mt-4")
    ])


def get_evidence_search_content() -> html.Div:
    """Get the evidence search tab content."""
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H5("Advanced Evidence Search", className="mb-3"),
                
                # Search interface
                dbc.InputGroup([
                    dbc.Input(
                        id="evidence-search-input",
                        placeholder="Search evidence summaries, metadata, or keywords...",
                        type="text"
                    ),
                    dbc.Button([
                        html.I(className="fas fa-search")
                    ], id="evidence-search-btn", color="primary")
                ], className="mb-3"),
                
                # Search filters
                dbc.Row([
                    dbc.Col([
                        html.Label("Search In", className="form-label"),
                        dcc.Checklist(
                            id="search-fields-checklist",
                            options=[
                                {"label": "Summary", "value": "summary"},
                                {"label": "Metadata", "value": "metadata"},
                                {"label": "Source", "value": "source_type"},
                                {"label": "Evidence Type", "value": "evidence_type"}
                            ],
                            value=["summary", "metadata"],
                            className="mb-3"
                        )
                    ], width=3),
                    dbc.Col([
                        html.Label("Match Type", className="form-label"),
                        dcc.RadioItems(
                            id="search-match-type",
                            options=[
                                {"label": "Any words", "value": "any"},
                                {"label": "All words", "value": "all"},
                                {"label": "Exact phrase", "value": "exact"}
                            ],
                            value="any",
                            className="mb-3"
                        )
                    ], width=3),
                    dbc.Col([
                        html.Label("Sort By", className="form-label"),
                        dcc.Dropdown(
                            id="search-sort-selector",
                            options=[
                                {"label": "Relevance", "value": "relevance"},
                                {"label": "Date (Newest)", "value": "date_desc"},
                                {"label": "Date (Oldest)", "value": "date_asc"},
                                {"label": "Confidence", "value": "confidence"},
                                {"label": "Quality Score", "value": "quality"}
                            ],
                            value="relevance",
                            className="mb-3"
                        )
                    ], width=3),
                    dbc.Col([
                        html.Label("Results Per Page", className="form-label"),
                        dcc.Dropdown(
                            id="search-results-per-page",
                            options=[
                                {"label": "10", "value": 10},
                                {"label": "25", "value": 25},
                                {"label": "50", "value": 50},
                                {"label": "100", "value": 100}
                            ],
                            value=25,
                            className="mb-3"
                        )
                    ], width=3)
                ])
            ], width=12)
        ]),
        
        # Search results
        dbc.Row([
            dbc.Col([
                html.H6("Search Results", className="mb-3"),
                html.Div(id="evidence-search-results"),
                
                # Pagination
                html.Div(id="evidence-search-pagination", className="mt-3")
            ], width=12)
        ])
    ])


@callback(
    Output("evidence-tab-content", "children"),
    Input("evidence-tabs", "active_tab")
)
def render_evidence_tab_content(active_tab):
    """Render content based on active evidence tab."""
    if active_tab == "network-tab":
        return get_network_content()
    elif active_tab == "quality-tab":
        return get_quality_analysis_content()
    elif active_tab == "search-tab":
        return get_evidence_search_content()
    else:  # evidence-overview-tab
        return get_evidence_overview_content()