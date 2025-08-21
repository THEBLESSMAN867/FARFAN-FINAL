"""
Overview page layout with high-level dashboard components.
"""

from dash import html, dcc, callback, Input, Output, State
import dash_bootstrap_components as dbc
from dashboard.components.score_display import get_score_display_component, create_score_cards
from dashboard.components.filters import get_dimensional_filters_component
from dashboard.data.connection import DatabaseConnection


def get_overview_layout() -> html.Div:
    """Get the strategically designed overview page layout."""
    
    db = DatabaseConnection()
    filter_options = db.get_dimensional_filters()
    
    return dbc.Container([
        # Page header with enhanced typography
        dbc.Row([
            dbc.Col([
                html.H2("Dashboard Overview", className="dashboard-title"),
                html.P("Comprehensive analysis of territorial development plans with multi-criteria evaluation and evidence-based insights.", 
                       className="content-text mb-4",
                       style={"max-width": "65ch"})
            ])
        ]),
        
        # Main content area
        dbc.Row([
            # Filters sidebar
            dbc.Col([
                get_dimensional_filters_component(filter_options)
            ], width=3, className="pe-4"),
            
            # Main dashboard content
            dbc.Col([
                # Key metrics cards
                html.Div(id="overview-metrics", className="mb-4"),
                
                # Summary visualizations
                dbc.Row([
                    dbc.Col([
                        dcc.Graph(id="overview-scores-summary")
                    ], width=6),
                    dbc.Col([
                        dcc.Graph(id="overview-plans-ranking")
                    ], width=6)
                ], className="mb-4"),
                
                dbc.Row([
                    dbc.Col([
                        dcc.Graph(id="overview-criteria-performance")
                    ], width=6),
                    dbc.Col([
                        dcc.Graph(id="overview-evidence-summary")
                    ], width=6)
                ], className="mb-4"),
                
                # Interactive elements for drilling down
                html.Div([
                    html.H5("Detailed Views", className="subsection-title"),
                    dbc.ButtonGroup([
                        dbc.Button([
                            html.I(className="fas fa-chart-bar me-2"),
                            "View Detailed Analysis"
                        ], 
                        href="/analysis", 
                        color="primary", 
                        external_link=True,
                        className="btn-primary"),
                        dbc.Button([
                            html.I(className="fas fa-search me-2"), 
                            "Explore Evidence"
                        ], 
                        href="/evidence", 
                        color="success", 
                        external_link=True,
                        className="btn-success")
                    ])
                ])
            ], width=9)
        ]),
        
        # Data refresh and export controls
        dbc.Row([
            dbc.Col([
                html.Hr(className="my-4"),
                dbc.ButtonGroup([
                    dbc.Button([
                        html.I(className="fas fa-sync-alt me-2"),
                        "Refresh Data"
                    ], id="refresh-data-btn", color="outline-primary", size="sm"),
                    dbc.Button([
                        html.I(className="fas fa-download me-2"),
                        "Export Report"
                    ], id="export-report-btn", color="outline-secondary", size="sm")
                ])
            ], width=12, className="text-end")
        ])
    ], fluid=True)


@callback(
    [Output("overview-metrics", "children"),
     Output("overview-scores-summary", "figure"),
     Output("overview-plans-ranking", "figure"),
     Output("overview-criteria-performance", "figure"),
     Output("overview-evidence-summary", "figure")],
    [Input("apply-filters-btn", "n_clicks"),
     Input("refresh-data-btn", "n_clicks")],
    [State("plan-filter", "value"),
     State("criteria-filter", "value"),
     State("category-filter", "value"),
     State("score-range-filter", "value")]
)
def update_overview_content(apply_clicks, refresh_clicks, plan_filter, criteria_filter, category_filter, score_range):
    """Update overview page content based on filters."""
    import plotly.express as px
    import plotly.graph_objects as go
    
    db = DatabaseConnection()
    
    # Get data
    scores_df = db.get_multi_criteria_scores(plan_ids=plan_filter)
    plans_df = db.get_plans_metadata()
    evidence_df = db.get_evidence_data()
    
    # Apply filters
    if criteria_filter:
        scores_df = scores_df[scores_df["criterion"].isin(criteria_filter)]
    if category_filter:
        scores_df = scores_df[scores_df["category"].isin(category_filter)]
    if score_range:
        min_score, max_score = score_range
        scores_df = scores_df[
            (scores_df["normalized_score"] >= min_score) & 
            (scores_df["normalized_score"] <= max_score)
        ]
    
    # Create metric cards
    metric_cards = create_score_cards(scores_df)
    metrics_layout = dbc.Row([
        dbc.Col(card, width=4) for card in metric_cards
    ])
    
    # Scores summary chart
    if not scores_df.empty:
        category_scores = scores_df.groupby("category")["normalized_score"].mean().reset_index()
        scores_fig = px.bar(
            category_scores,
            x="category",
            y="normalized_score",
            title="Average Scores by Category",
            color="normalized_score",
            color_continuous_scale="viridis"
        )
        scores_fig.update_layout(height=300)
    else:
        scores_fig = go.Figure().add_annotation(text="No data available", 
                                              xref="paper", yref="paper",
                                              x=0.5, y=0.5, showarrow=False)
    
    # Plans ranking chart
    if not plans_df.empty:
        top_plans = plans_df.head(10)
        ranking_fig = px.bar(
            top_plans,
            x="plan_name",
            y="total_score",
            title="Top 10 Plans by Total Score",
            color="total_score",
            color_continuous_scale="blues"
        )
        ranking_fig.update_layout(height=300, xaxis_tickangle=-45)
    else:
        ranking_fig = go.Figure().add_annotation(text="No data available", 
                                                xref="paper", yref="paper",
                                                x=0.5, y=0.5, showarrow=False)
    
    # Criteria performance chart
    if not scores_df.empty:
        criteria_perf = scores_df.groupby("criterion")["normalized_score"].agg(['mean', 'std']).reset_index()
        criteria_fig = px.scatter(
            criteria_perf,
            x="mean",
            y="std",
            hover_name="criterion",
            title="Criteria Performance (Mean vs Variability)",
            labels={"mean": "Average Score", "std": "Standard Deviation"}
        )
        criteria_fig.update_layout(height=300)
    else:
        criteria_fig = go.Figure().add_annotation(text="No data available", 
                                                 xref="paper", yref="paper",
                                                 x=0.5, y=0.5, showarrow=False)
    
    # Evidence summary chart
    if not evidence_df.empty:
        evidence_summary = evidence_df.groupby("evidence_type").size().reset_index(name="count")
        evidence_fig = px.pie(
            evidence_summary,
            values="count",
            names="evidence_type",
            title="Evidence Distribution"
        )
        evidence_fig.update_layout(height=300)
    else:
        evidence_fig = go.Figure().add_annotation(text="No data available", 
                                                 xref="paper", yref="paper",
                                                 x=0.5, y=0.5, showarrow=False)
    
    return metrics_layout, scores_fig, ranking_fig, criteria_fig, evidence_fig