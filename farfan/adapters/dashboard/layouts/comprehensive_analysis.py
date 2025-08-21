"""
Comprehensive analysis layout integrating adaptive scoring and intelligent recommendations.
"""

from dash import html, dcc, callback, Input, Output, State
import dash_bootstrap_components as dbc
from dashboard.components.adaptive_scoring_display import get_adaptive_scoring_component
from dashboard.components.recommendation_display import get_recommendation_component
from dashboard.components.score_display import get_score_display_component
from dashboard.data.connection import DatabaseConnection


def get_comprehensive_analysis_layout() -> html.Div:
    """Get the comprehensive analysis layout with PDT system integration."""
    
    return dbc.Container([
        # Page header
        dbc.Row([
            dbc.Col([
                html.H2("Comprehensive PDT Analysis", className="dashboard-title"),
                html.P("Integrated analysis combining traditional multi-criteria evaluation with AI-enhanced adaptive scoring and intelligent recommendations for territorial development plans.", 
                       className="content-text mb-4",
                       style={"max-width": "75ch"}),
                
                # Analysis selection controls
                dbc.ButtonGroup([
                    dbc.Button([
                        html.I(className="fas fa-chart-line me-2"),
                        "Traditional Analysis"
                    ], id="traditional-analysis-btn", color="primary", active=True),
                    dbc.Button([
                        html.I(className="fas fa-brain me-2"),
                        "Adaptive Scoring"
                    ], id="adaptive-scoring-btn", color="info", active=True),
                    dbc.Button([
                        html.I(className="fas fa-lightbulb me-2"),
                        "Recommendations"
                    ], id="recommendations-btn", color="success", active=True),
                ], className="mb-4")
            ])
        ]),
        
        # PDT Selection and Context
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.H5("Analysis Configuration", className="mb-0")
                    ]),
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                html.Label("Select PDT", className="form-label"),
                                dcc.Dropdown(
                                    id="pdt-selection-dropdown",
                                    placeholder="Choose a territorial development plan...",
                                    className="mb-3"
                                )
                            ], width=6),
                            dbc.Col([
                                html.Label("Analysis Scope", className="form-label"),
                                dcc.Dropdown(
                                    id="analysis-scope-dropdown",
                                    options=[
                                        {"label": "Complete Analysis", "value": "complete"},
                                        {"label": "Dimensions Only", "value": "dimensions"},
                                        {"label": "Decálogo Only", "value": "decalogo"},
                                        {"label": "Recommendations Focus", "value": "recommendations"}
                                    ],
                                    value="complete",
                                    className="mb-3"
                                )
                            ], width=6),
                        ]),
                        dbc.Row([
                            dbc.Col([
                                dbc.Button([
                                    html.I(className="fas fa-play me-2"),
                                    "Run Analysis"
                                ], id="run-analysis-btn", color="primary", size="lg"),
                                dbc.Button([
                                    html.I(className="fas fa-sync-alt me-2"),
                                    "Refresh Data"
                                ], id="refresh-analysis-btn", color="outline-secondary", size="lg", className="ms-2")
                            ], width=12)
                        ])
                    ])
                ])
            ], width=12)
        ], className="mb-4"),
        
        # Analysis Status and Progress
        dbc.Row([
            dbc.Col([
                html.Div(id="analysis-status-display", className="mb-4")
            ], width=12)
        ]),
        
        # Traditional Analysis Section
        html.Div([
            dbc.Card([
                dbc.CardHeader([
                    html.H5([
                        html.I(className="fas fa-chart-bar me-2"),
                        "Traditional Multi-Criteria Analysis"
                    ], className="mb-0")
                ]),
                dbc.CardBody([
                    html.Div(id="traditional-analysis-content")
                ])
            ], className="mb-4")
        ], id="traditional-analysis-section"),
        
        # Adaptive Scoring Section
        html.Div([
            dbc.Card([
                dbc.CardHeader([
                    html.H5([
                        html.I(className="fas fa-brain me-2"),
                        "AI-Enhanced Adaptive Scoring"
                    ], className="mb-0")
                ]),
                dbc.CardBody([
                    html.Div(id="adaptive-scoring-content")
                ])
            ], className="mb-4")
        ], id="adaptive-scoring-section"),
        
        # Intelligent Recommendations Section
        html.Div([
            dbc.Card([
                dbc.CardHeader([
                    html.H5([
                        html.I(className="fas fa-lightbulb me-2"),
                        "Intelligent Recommendations"
                    ], className="mb-0")
                ]),
                dbc.CardBody([
                    html.Div(id="recommendations-content")
                ])
            ], className="mb-4")
        ], id="recommendations-section"),
        
        # Comparative Analysis Section
        html.Div([
            dbc.Card([
                dbc.CardHeader([
                    html.H5([
                        html.I(className="fas fa-balance-scale me-2"),
                        "Comparative Analysis"
                    ], className="mb-0")
                ]),
                dbc.CardBody([
                    html.Div(id="comparative-analysis-content"),
                    
                    # Side-by-side comparison
                    dbc.Row([
                        dbc.Col([
                            html.H6("Traditional vs AI-Enhanced Scores", className="subsection-title"),
                            dcc.Graph(id="score-comparison-chart")
                        ], width=6),
                        dbc.Col([
                            html.H6("Implementation Roadmap", className="subsection-title"),
                            dcc.Graph(id="implementation-roadmap-chart")
                        ], width=6)
                    ], className="mb-4"),
                    
                    # Integration insights
                    html.Div([
                        html.H6("Integration Insights", className="subsection-title"),
                        html.Div(id="integration-insights-content")
                    ])
                ])
            ], className="mb-4")
        ], id="comparative-analysis-section"),
        
        # Export and Actions
        dbc.Row([
            dbc.Col([
                html.Hr(className="my-4"),
                dbc.ButtonGroup([
                    dbc.Button([
                        html.I(className="fas fa-download me-2"),
                        "Export Complete Report"
                    ], id="export-complete-report-btn", color="success"),
                    dbc.Button([
                        html.I(className="fas fa-file-pdf me-2"),
                        "Generate PDF"
                    ], id="generate-pdf-btn", color="danger"),
                    dbc.Button([
                        html.I(className="fas fa-share me-2"),
                        "Share Analysis"
                    ], id="share-analysis-btn", color="info")
                ])
            ], width=12, className="text-end")
        ])
    ], fluid=True)


@callback(
    [Output("traditional-analysis-section", "style"),
     Output("adaptive-scoring-section", "style"),
     Output("recommendations-section", "style")],
    [Input("traditional-analysis-btn", "active"),
     Input("adaptive-scoring-btn", "active"),
     Input("recommendations-btn", "active")]
)
def toggle_analysis_sections(traditional_active, adaptive_active, recommendations_active):
    """Toggle visibility of analysis sections based on button states."""
    traditional_style = {"display": "block"} if traditional_active else {"display": "none"}
    adaptive_style = {"display": "block"} if adaptive_active else {"display": "none"}
    recommendations_style = {"display": "block"} if recommendations_active else {"display": "none"}
    
    return traditional_style, adaptive_style, recommendations_style


@callback(
    Output("analysis-status-display", "children"),
    Input("run-analysis-btn", "n_clicks"),
    prevent_initial_call=True
)
def update_analysis_status(n_clicks):
    """Update analysis status display."""
    if n_clicks:
        return dbc.Alert([
            html.I(className="fas fa-cog fa-spin me-2"),
            "Running comprehensive analysis... This may take a few moments."
        ], color="info", dismissable=False)
    return html.Div()


@callback(
    [Output("traditional-analysis-content", "children"),
     Output("adaptive-scoring-content", "children"),
     Output("recommendations-content", "children"),
     Output("comparative-analysis-content", "children"),
     Output("integration-insights-content", "children")],
    [Input("run-analysis-btn", "n_clicks"),
     Input("refresh-analysis-btn", "n_clicks")],
    [State("pdt-selection-dropdown", "value"),
     State("analysis-scope-dropdown", "value")],
    prevent_initial_call=True
)
def update_comprehensive_analysis(run_clicks, refresh_clicks, selected_pdt, analysis_scope):
    """Update all analysis sections with integrated results."""
    
    # Simulate loading analysis results
    # In real implementation, this would call the AdaptiveScoringEngine and IntelligentRecommendationEngine
    
    # Traditional analysis content
    traditional_content = html.Div([
        get_score_display_component(),
        html.P("Traditional multi-criteria analysis provides baseline evaluation using established rubric frameworks.", 
               className="content-text mt-3")
    ])
    
    # Adaptive scoring content
    adaptive_content = html.Div([
        get_adaptive_scoring_component(),
        html.P("AI-enhanced adaptive scoring leverages machine learning models trained on historical data to provide predictive insights and identify improvement opportunities.", 
               className="content-text mt-3")
    ])
    
    # Recommendations content
    recommendations_content = html.Div([
        get_recommendation_component(),
        html.P("Intelligent recommendations are generated based on performance gap analysis, feature importance from ML models, and contextual municipal characteristics.", 
               className="content-text mt-3")
    ])
    
    # Comparative analysis content (placeholder)
    comparative_content = html.Div([
        html.P("Comparative analysis shows the integration between traditional scoring methods and AI-enhanced predictions, highlighting areas where machine learning provides the most value.", 
               className="content-text"),
        dbc.Alert([
            html.I(className="fas fa-info-circle me-2"),
            "Comparative visualizations will be populated when analysis is complete."
        ], color="info")
    ])
    
    # Integration insights
    insights_content = html.Div([
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Model Agreement", className="card-title"),
                        html.P("85.3%", className="metric-value score-excellent"),
                        html.Small("Traditional vs AI alignment", className="text-muted")
                    ])
                ])
            ], width=3),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Prediction Confidence", className="card-title"),
                        html.P("92.1%", className="metric-value score-excellent"),
                        html.Small("AI model certainty", className="text-muted")
                    ])
                ])
            ], width=3),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Improvement Potential", className="card-title"),
                        html.P("0.127", className="metric-value score-good"),
                        html.Small("Maximum score uplift", className="text-muted")
                    ])
                ])
            ], width=3),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Actionable Items", className="card-title"),
                        html.P("12", className="metric-value score-fair"),
                        html.Small("High-priority recommendations", className="text-muted")
                    ])
                ])
            ], width=3)
        ], className="g-3")
    ])
    
    return traditional_content, adaptive_content, recommendations_content, comparative_content, insights_content


@callback(
    Output("score-comparison-chart", "figure"),
    Input("run-analysis-btn", "n_clicks"),
    prevent_initial_call=True
)
def create_score_comparison_chart(n_clicks):
    """Create comparison chart between traditional and AI-enhanced scores."""
    import plotly.graph_objects as go
    
    # Sample data for demonstration
    dimensions = ['DE1', 'DE2', 'DE3', 'DE4']
    traditional_scores = [0.67, 0.72, 0.58, 0.81]
    ai_predicted_scores = [0.71, 0.78, 0.63, 0.84]
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Traditional Scoring',
        x=dimensions,
        y=traditional_scores,
        marker_color='#64748b',
        opacity=0.8
    ))
    
    fig.add_trace(go.Bar(
        name='AI-Enhanced Prediction',
        x=dimensions,
        y=ai_predicted_scores,
        marker_color='#3b82f6',
        opacity=0.8
    ))
    
    fig.update_layout(
        title="Traditional vs AI-Enhanced Scoring Comparison",
        xaxis_title="Evaluation Dimensions",
        yaxis_title="Score",
        barmode='group',
        height=300,
        yaxis=dict(range=[0, 1])
    )
    
    return fig


@callback(
    Output("implementation-roadmap-chart", "figure"),
    Input("run-analysis-btn", "n_clicks"),
    prevent_initial_call=True
)
def create_implementation_roadmap(n_clicks):
    """Create implementation roadmap visualization."""
    import plotly.graph_objects as go
    import pandas as pd
    
    # Sample roadmap data
    roadmap_data = [
        {"Phase": "Quick Wins", "Start": 0, "Duration": 8, "Impact": 0.15, "Priority": "HIGH"},
        {"Phase": "Infrastructure", "Start": 6, "Duration": 20, "Impact": 0.25, "Priority": "HIGH"},
        {"Phase": "Governance", "Start": 12, "Duration": 16, "Impact": 0.18, "Priority": "MEDIUM"},
        {"Phase": "Long-term", "Start": 20, "Duration": 32, "Impact": 0.30, "Priority": "MEDIUM"}
    ]
    
    colors = {"HIGH": "#ef4444", "MEDIUM": "#f59e0b", "LOW": "#10b981"}
    
    fig = go.Figure()
    
    for item in roadmap_data:
        fig.add_trace(go.Bar(
            name=item["Priority"],
            x=[item["Duration"]],
            y=[item["Phase"]],
            base=[item["Start"]],
            orientation='h',
            marker_color=colors[item["Priority"]],
            text=f"Impact: {item['Impact']:.2f}",
            textposition="middle",
            showlegend=False
        ))
    
    fig.update_layout(
        title="Implementation Roadmap",
        xaxis_title="Weeks",
        yaxis_title="Implementation Phase",
        height=300
    )
    
    return fig