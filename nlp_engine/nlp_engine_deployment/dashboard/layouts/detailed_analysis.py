"""
Detailed analysis page layout with comprehensive visualization components.
"""

from dash import html, dcc, callback, Input, Output, State
import dash_bootstrap_components as dbc
from dashboard.components.score_display import get_score_display_component
from dashboard.components.filters import get_dimensional_filters_component
from dashboard.data.connection import DatabaseConnection


def get_detailed_analysis_layout() -> html.Div:
    """Get the detailed analysis page layout."""
    
    db = DatabaseConnection()
    filter_options = db.get_dimensional_filters()
    
    return dbc.Container([
        # Page header
        dbc.Row([
            dbc.Col([
                html.H2("Detailed Analysis", className="mb-4"),
                html.P("In-depth analysis of multi-criteria scores with interactive visualizations and drill-down capabilities.", 
                       className="text-muted mb-4")
            ])
        ]),
        
        # Main content area
        dbc.Row([
            # Filters sidebar
            dbc.Col([
                get_dimensional_filters_component(filter_options),
                
                # Plan selection for detailed view
                html.Hr(className="my-3"),
                html.Div([
                    html.H6("Plan Selection", className="mb-2"),
                    dcc.Dropdown(
                        id="detailed-plan-selector",
                        placeholder="Select a plan for detailed view...",
                        className="mb-3"
                    ),
                    dbc.Switch(
                        id="comparison-mode-switch",
                        label="Comparison Mode",
                        value=False,
                        className="mb-3"
                    )
                ])
            ], width=3, className="pe-4"),
            
            # Main analysis content
            dbc.Col([
                # Analysis mode tabs
                dbc.Tabs([
                    dbc.Tab(label="Score Analysis", tab_id="scores-tab"),
                    dbc.Tab(label="Performance Comparison", tab_id="comparison-tab"),
                    dbc.Tab(label="Sensitivity Analysis", tab_id="sensitivity-tab"),
                    dbc.Tab(label="What-If Analysis", tab_id="whatif-tab")
                ], id="analysis-tabs", active_tab="scores-tab"),
                
                html.Hr(className="my-3"),
                
                # Tab content
                html.Div(id="analysis-tab-content")
            ], width=9)
        ]),
        
        # Additional analysis tools
        dbc.Row([
            dbc.Col([
                html.Hr(className="my-4"),
                html.H5("Analysis Tools", className="mb-3"),
                dbc.ButtonGroup([
                    dbc.Button([
                        html.I(className="fas fa-calculator me-2"),
                        "Custom Weights"
                    ], id="custom-weights-btn", color="outline-primary", size="sm"),
                    dbc.Button([
                        html.I(className="fas fa-chart-line me-2"),
                        "Trend Analysis"
                    ], id="trend-analysis-btn", color="outline-secondary", size="sm"),
                    dbc.Button([
                        html.I(className="fas fa-cogs me-2"),
                        "Scenario Builder"
                    ], id="scenario-builder-btn", color="outline-info", size="sm")
                ])
            ], width=12)
        ])
    ], fluid=True)


def get_scores_analysis_content() -> html.Div:
    """Get the scores analysis tab content."""
    return html.Div([
        # Score display component with all visualizations
        get_score_display_component(),
        
        # Additional detailed charts
        dbc.Row([
            dbc.Col([
                html.H5("Score Breakdown Analysis", className="mb-3"),
                dcc.Graph(id="detailed-score-breakdown")
            ], width=12)
        ], className="mt-4")
    ])


def get_comparison_content() -> html.Div:
    """Get the performance comparison tab content."""
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H5("Plan Comparison", className="mb-3"),
                dcc.Graph(id="plan-comparison-radar")
            ], width=6),
            dbc.Col([
                html.H5("Criteria Comparison", className="mb-3"),
                dcc.Graph(id="criteria-comparison-bar")
            ], width=6)
        ]),
        
        dbc.Row([
            dbc.Col([
                html.H5("Performance Matrix", className="mb-3"),
                dcc.Graph(id="performance-matrix")
            ], width=12)
        ], className="mt-4")
    ])


def get_sensitivity_analysis_content() -> html.Div:
    """Get the sensitivity analysis tab content."""
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H5("Weight Sensitivity", className="mb-3"),
                html.P("Analyze how changes in criteria weights affect overall rankings.", 
                       className="text-muted"),
                dcc.Graph(id="weight-sensitivity-chart")
            ], width=6),
            dbc.Col([
                html.H5("Score Sensitivity", className="mb-3"),
                html.P("Examine the impact of score variations on final results.", 
                       className="text-muted"),
                dcc.Graph(id="score-sensitivity-chart")
            ], width=6)
        ]),
        
        dbc.Row([
            dbc.Col([
                html.H5("Sensitivity Controls", className="mb-3"),
                html.Div([
                    html.Label("Weight Adjustment Range", className="form-label"),
                    dcc.RangeSlider(
                        id="weight-sensitivity-range",
                        min=0.5,
                        max=1.5,
                        step=0.1,
                        value=[0.8, 1.2],
                        marks={i/10: f"{i/10:.1f}" for i in range(5, 16, 5)},
                        className="mb-3"
                    ),
                    
                    html.Label("Score Variation (%)", className="form-label"),
                    dcc.Slider(
                        id="score-variation-slider",
                        min=0,
                        max=50,
                        step=5,
                        value=10,
                        marks={i: f"{i}%" for i in range(0, 51, 10)},
                        className="mb-3"
                    )
                ])
            ], width=12)
        ], className="mt-4")
    ])


def get_whatif_analysis_content() -> html.Div:
    """Get the what-if analysis tab content."""
    return html.Div([
        dbc.Row([
            dbc.Col([
                html.H5("Scenario Builder", className="mb-3"),
                html.P("Create custom scenarios by adjusting scores and weights.", 
                       className="text-muted"),
                
                html.Div([
                    html.Label("Scenario Name", className="form-label"),
                    dbc.Input(
                        id="scenario-name-input",
                        placeholder="Enter scenario name...",
                        className="mb-3"
                    ),
                    
                    html.Label("Adjustments", className="form-label"),
                    html.Div(id="scenario-adjustments", className="mb-3"),
                    
                    dbc.Button("Add Adjustment", 
                             id="add-adjustment-btn", 
                             color="outline-primary", 
                             size="sm", 
                             className="me-2"),
                    dbc.Button("Run Scenario", 
                             id="run-scenario-btn", 
                             color="primary", 
                             size="sm")
                ])
            ], width=4),
            
            dbc.Col([
                html.H5("Scenario Results", className="mb-3"),
                dcc.Graph(id="scenario-results-chart")
            ], width=8)
        ]),
        
        dbc.Row([
            dbc.Col([
                html.H5("Scenario Comparison", className="mb-3"),
                dcc.Graph(id="scenario-comparison-chart")
            ], width=12)
        ], className="mt-4")
    ])


@callback(
    Output("analysis-tab-content", "children"),
    Input("analysis-tabs", "active_tab")
)
def render_analysis_tab_content(active_tab):
    """Render content based on active analysis tab."""
    if active_tab == "comparison-tab":
        return get_comparison_content()
    elif active_tab == "sensitivity-tab":
        return get_sensitivity_analysis_content()
    elif active_tab == "whatif-tab":
        return get_whatif_analysis_content()
    else:  # scores-tab
        return get_scores_analysis_content()


@callback(
    Output("detailed-plan-selector", "options"),
    Input("apply-filters-btn", "n_clicks")
)
def update_plan_selector_options(n_clicks):
    """Update plan selector options based on available data."""
    db = DatabaseConnection()
    plans_df = db.get_plans_metadata()
    
    if plans_df.empty:
        return []
    
    return [
        {"label": f"{row['plan_name']} (Rank: {row['rank_position']})", 
         "value": row['plan_id']}
        for _, row in plans_df.iterrows()
    ]