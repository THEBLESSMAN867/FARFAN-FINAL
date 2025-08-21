"""
Dash callbacks for PDT analysis integration with AdaptiveScoringEngine and IntelligentRecommendationEngine.
"""

from dash import callback, Input, Output, State, html
import dash_bootstrap_components as dbc
from typing import Dict, Any, List, Optional
import logging

from dashboard.components.adaptive_scoring_display import (
    create_adaptive_scoring_cards, create_dimension_performance_chart,
    create_decalogo_performance_radar, create_feature_importance_chart,
    create_prediction_quality_metrics, create_compliance_status_summary
)
from dashboard.components.recommendation_display import (
    create_recommendation_summary_cards, create_recommendation_priority_chart,
    create_recommendation_impact_scatter, create_category_breakdown_chart,
    create_recommendation_timeline, create_recommendation_details_table,
    create_gap_analysis_visualization
)
from dashboard.data.pdt_data_adapter import PDTDataAdapter

logger = logging.getLogger(__name__)


# Initialize PDT adapter
pdt_adapter = PDTDataAdapter()


@callback(
    Output("pdt-selection-dropdown", "options"),
    Input("pdt-selection-dropdown", "id")
)
def populate_pdt_options(_):
    """Populate PDT selection dropdown with available plans."""
    try:
        # In a real implementation, this would query available PDTs
        options = [
            {"label": "Medellín - PDT 2024-2027", "value": "medellin_2024"},
            {"label": "Bogotá - PDT 2024-2027", "value": "bogota_2024"},
            {"label": "Cali - PDT 2024-2027", "value": "cali_2024"},
            {"label": "Barranquilla - PDT 2024-2027", "value": "barranquilla_2024"},
            {"label": "Sample Municipality - PDT 2024-2027", "value": "sample_2024"}
        ]
        return options
    except Exception as e:
        logger.error(f"Error populating PDT options: {e}")
        return [{"label": "No PDTs available", "value": None}]


@callback(
    [Output("adaptive-scoring-cards", "children"),
     Output("dimension-performance-chart", "figure"),
     Output("decalogo-radar-chart", "figure"),
     Output("adaptive-feature-importance-chart", "figure"),
     Output("adaptive-prediction-quality-display", "children"),
     Output("adaptive-model-insights-content", "children")],
    [Input("run-analysis-btn", "n_clicks")],
    [State("pdt-selection-dropdown", "value"),
     State("analysis-scope-dropdown", "value")],
    prevent_initial_call=True
)
def update_adaptive_scoring_components(n_clicks, selected_pdt, analysis_scope):
    """Update adaptive scoring visualization components."""
    if not n_clicks or not selected_pdt:
        empty_fig = {"data": [], "layout": {"title": "Select a PDT to run analysis"}}
        return [], empty_fig, empty_fig, empty_fig, html.Div(), html.Div()
    
    try:
        # Get integrated analysis results
        analysis_results = pdt_adapter.get_integrated_analysis(selected_pdt)
        adaptive_results = analysis_results.get("adaptive_results", {})
        
        # Create adaptive scoring cards
        cards = create_adaptive_scoring_cards(adaptive_results)
        cards_layout = dbc.Row([
            dbc.Col(card, width=4) for card in cards[:3]
        ], className="g-3")
        
        # Create charts
        dimension_chart = create_dimension_performance_chart(adaptive_results)
        decalogo_chart = create_decalogo_performance_radar(adaptive_results)
        feature_chart = create_feature_importance_chart(adaptive_results)
        
        # Create quality metrics display
        quality_display = create_prediction_quality_metrics(adaptive_results)
        
        # Create model insights
        insights_content = html.Div([
            create_compliance_status_summary(adaptive_results),
            html.Hr(className="my-4"),
            html.H6("Key Model Insights", className="subsection-title"),
            html.Ul([
                html.Li(f"Model confidence: {adaptive_results.get('model_confidence', 0):.1%}"),
                html.Li(f"Feature coverage: {adaptive_results.get('prediction_quality_metrics', {}).get('feature_coverage', 0):.1%}"),
                html.Li(f"Global score improvement potential: {max(0, adaptive_results.get('predicted_global_score', 0) - adaptive_results.get('global_score', 0)):.3f}"),
                html.Li("AI models identify specific areas where traditional scoring can be enhanced")
            ], className="content-text")
        ])
        
        return cards_layout, dimension_chart, decalogo_chart, feature_chart, quality_display, insights_content
        
    except Exception as e:
        logger.error(f"Error updating adaptive scoring components: {e}")
        error_msg = dbc.Alert(f"Error loading adaptive scoring data: {str(e)}", color="danger")
        empty_fig = {"data": [], "layout": {"title": "Error loading data"}}
        return error_msg, empty_fig, empty_fig, empty_fig, html.Div(), html.Div()


@callback(
    [Output("recommendation-summary-cards", "children"),
     Output("recommendation-priority-chart", "figure"),
     Output("recommendation-impact-scatter", "figure"),
     Output("category-breakdown-chart", "figure"),
     Output("recommendation-timeline-chart", "figure"),
     Output("rec-details-table", "children"),
     Output("rec-gap-analysis-content", "children")],
    [Input("run-analysis-btn", "n_clicks")],
    [State("pdt-selection-dropdown", "value"),
     State("analysis-scope-dropdown", "value")],
    prevent_initial_call=True
)
def update_recommendation_components(n_clicks, selected_pdt, analysis_scope):
    """Update recommendation visualization components."""
    if not n_clicks or not selected_pdt:
        empty_fig = {"data": [], "layout": {"title": "Select a PDT to run analysis"}}
        return [], empty_fig, empty_fig, empty_fig, empty_fig, html.Div(), html.Div()
    
    try:
        # Get integrated analysis results
        analysis_results = pdt_adapter.get_integrated_analysis(selected_pdt)
        recommendations = analysis_results.get("recommendations", {})
        
        # Create recommendation cards
        cards = create_recommendation_summary_cards(recommendations)
        cards_layout = dbc.Row([
            dbc.Col(card, width=3) for card in cards
        ], className="g-3")
        
        # Create charts
        priority_chart = create_recommendation_priority_chart(recommendations)
        impact_scatter = create_recommendation_impact_scatter(recommendations)
        category_chart = create_category_breakdown_chart(recommendations)
        timeline_chart = create_recommendation_timeline(recommendations)
        
        # Create details table
        details_table = create_recommendation_details_table(recommendations)
        
        # Create gap analysis
        gap_analysis = create_gap_analysis_visualization(recommendations)
        
        return cards_layout, priority_chart, impact_scatter, category_chart, timeline_chart, details_table, gap_analysis
        
    except Exception as e:
        logger.error(f"Error updating recommendation components: {e}")
        error_msg = dbc.Alert(f"Error loading recommendations data: {str(e)}", color="danger")
        empty_fig = {"data": [], "layout": {"title": "Error loading data"}}
        return error_msg, empty_fig, empty_fig, empty_fig, empty_fig, html.Div(), html.Div()


@callback(
    Output("integration-insights-content", "children"),
    [Input("run-analysis-btn", "n_clicks")],
    [State("pdt-selection-dropdown", "value")],
    prevent_initial_call=True
)
def update_integration_insights(n_clicks, selected_pdt):
    """Update integration insights based on analysis results."""
    if not n_clicks or not selected_pdt:
        return html.Div()
    
    try:
        # Get integrated analysis results
        analysis_results = pdt_adapter.get_integrated_analysis(selected_pdt)
        integration_metrics = analysis_results.get("integration_metrics", {})
        
        # Create insights cards
        insights_cards = [
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Model Agreement", className="card-title"),
                        html.P(f"{integration_metrics.get('model_agreement', 0):.1%}", 
                               className=f"metric-value {'score-excellent' if integration_metrics.get('model_agreement', 0) > 0.8 else 'score-good' if integration_metrics.get('model_agreement', 0) > 0.6 else 'score-fair'}"),
                        html.Small("Traditional vs AI alignment", className="text-muted")
                    ])
                ])
            ], width=3),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Recommendation Relevance", className="card-title"),
                        html.P(f"{integration_metrics.get('recommendation_relevance', 0):.1%}", 
                               className=f"metric-value {'score-excellent' if integration_metrics.get('recommendation_relevance', 0) > 0.8 else 'score-good' if integration_metrics.get('recommendation_relevance', 0) > 0.6 else 'score-fair'}"),
                        html.Small("AI recommendation quality", className="text-muted")
                    ])
                ])
            ], width=3),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Data Completeness", className="card-title"),
                        html.P(f"{integration_metrics.get('data_completeness', 0):.1%}", 
                               className=f"metric-value {'score-excellent' if integration_metrics.get('data_completeness', 0) > 0.8 else 'score-good' if integration_metrics.get('data_completeness', 0) > 0.6 else 'score-fair'}"),
                        html.Small("Input data quality", className="text-muted")
                    ])
                ])
            ], width=3),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Analysis Confidence", className="card-title"),
                        html.P(f"{integration_metrics.get('analysis_confidence', 0):.1%}", 
                               className=f"metric-value {'score-excellent' if integration_metrics.get('analysis_confidence', 0) > 0.8 else 'score-good' if integration_metrics.get('analysis_confidence', 0) > 0.6 else 'score-fair'}"),
                        html.Small("Overall system confidence", className="text-muted")
                    ])
                ])
            ], width=3)
        ]
        
        insights_content = html.Div([
            dbc.Row(insights_cards, className="g-3"),
            html.Hr(className="my-4"),
            html.Div([
                html.H6("Integration Summary", className="subsection-title"),
                html.P([
                    "The integrated PDT analysis system combines traditional multi-criteria evaluation with AI-enhanced predictive modeling. ",
                    f"The system shows {integration_metrics.get('model_agreement', 0):.1%} agreement between traditional and AI methods, ",
                    f"with an overall integration quality score of {integration_metrics.get('integration_quality', 0):.1%}. ",
                    "This integration provides enhanced insights for territorial development planning."
                ], className="content-text")
            ])
        ])
        
        return insights_content
        
    except Exception as e:
        logger.error(f"Error updating integration insights: {e}")
        return dbc.Alert(f"Error loading integration insights: {str(e)}", color="warning")