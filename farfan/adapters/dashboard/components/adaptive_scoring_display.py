"""
Adaptive Scoring Engine visualization components for the dashboard.
Displays comprehensive analytical information from PDT analysis system.
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from dash import dcc, html, callback, Input, Output, State
import dash_bootstrap_components as dbc
from typing import Dict, List, Optional, Any
import numpy as np
from datetime import datetime


def create_adaptive_scoring_cards(adaptive_results: Dict[str, Any]) -> List[dbc.Card]:
    """Create adaptive scoring summary cards with semantic color coding."""
    if not adaptive_results:
        return [dbc.Card(dbc.CardBody([
            html.H4("No Adaptive Scoring Data", className="metric-value")
        ]), className="card metric-card")]
    
    global_score = adaptive_results.get("global_score", 0.0)
    predicted_score = adaptive_results.get("predicted_global_score", global_score)
    model_confidence = adaptive_results.get("model_confidence", 0.0)
    
    # Calculate performance improvement potential
    improvement_potential = max(0, predicted_score - global_score)
    
    # Determine score classification for semantic coloring
    score_class = get_adaptive_score_class(global_score)
    prediction_class = get_adaptive_score_class(predicted_score)
    
    cards = [
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{global_score:.3f}", 
                       className=f"metric-value {score_class}"),
                html.P("Current Global Score", className="metric-label"),
                html.Small(f"Model Confidence: {model_confidence:.1%}", 
                          className="text-muted")
            ], className="metric-card")
        ], className="card"),
        
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{predicted_score:.3f}", 
                       className=f"metric-value {prediction_class}"),
                html.P("Predicted Score", className="metric-label"),
                html.Small("AI-Enhanced Prediction", className="text-muted")
            ], className="metric-card")
        ], className="card"),
        
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{improvement_potential:.3f}", 
                       className=f"metric-value {'score-excellent' if improvement_potential > 0.05 else 'score-fair'}"),
                html.P("Improvement Potential", className="metric-label"),
                html.Small("Gap Analysis", className="text-muted")
            ], className="metric-card")
        ], className="card"),
    ]
    
    return cards


def get_adaptive_score_class(score: float) -> str:
    """Get CSS class for adaptive scoring semantic coloring."""
    if score >= 0.8:
        return "score-excellent"
    elif score >= 0.6:
        return "score-good" 
    elif score >= 0.4:
        return "score-fair"
    else:
        return "score-poor"


def create_dimension_performance_chart(adaptive_results: Dict[str, Any]) -> go.Figure:
    """Create comprehensive dimension performance visualization."""
    if not adaptive_results or "dimension_scores" not in adaptive_results:
        return go.Figure().add_annotation(
            text="No dimension data available", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=14, color="#64748b")
        )
    
    dimension_data = []
    dimension_scores = adaptive_results["dimension_scores"]
    
    for dim_id, dim_data in dimension_scores.items():
        dimension_data.append({
            "dimension": dim_id,
            "raw_score": dim_data.get("raw_score", 0),
            "predicted_score": dim_data.get("predicted_score", 0),
            "weighted_score": dim_data.get("weighted_score", 0),
            "compliance_status": dim_data.get("compliance_status", "NO_CUMPLE"),
            "confidence": dim_data.get("confidence_level", 0)
        })
    
    df = pd.DataFrame(dimension_data)
    
    # Create grouped bar chart
    fig = go.Figure()
    
    # Raw scores
    fig.add_trace(go.Bar(
        name='Current Score',
        x=df['dimension'],
        y=df['raw_score'],
        marker_color='#64748b',
        opacity=0.7,
        text=[f"{score:.3f}" for score in df['raw_score']],
        textposition="outside",
    ))
    
    # Predicted scores
    fig.add_trace(go.Bar(
        name='Predicted Score',
        x=df['dimension'],
        y=df['predicted_score'],
        marker_color='#3b82f6',
        text=[f"{score:.3f}" for score in df['predicted_score']],
        textposition="outside",
    ))
    
    # Add compliance status indicators
    colors = []
    for status in df['compliance_status']:
        if status == "CUMPLE":
            colors.append('#10b981')  # Green
        elif status == "CUMPLE_PARCIAL":
            colors.append('#f59e0b')  # Amber
        else:
            colors.append('#ef4444')  # Red
    
    fig.add_trace(go.Scatter(
        name='Compliance Status',
        x=df['dimension'],
        y=[1.05] * len(df),  # Above the bars
        mode='markers',
        marker=dict(
            color=colors,
            size=15,
            symbol='circle',
            line=dict(color='white', width=2)
        ),
        showlegend=True
    ))
    
    fig.update_layout(
        title=dict(
            text="Dimension Performance Analysis - Current vs Predicted",
            font=dict(size=16, weight='semibold', color='#1e293b'),
            x=0.5
        ),
        xaxis=dict(
            title="Evaluation Dimensions",
            tickfont=dict(size=12, color='#64748b'),
        ),
        yaxis=dict(
            title="Performance Score",
            range=[0, 1.1],
            tickfont=dict(size=10, color='#64748b'),
        ),
        barmode='group',
        height=400,
        legend=dict(x=1.02, y=1, xanchor="left", yanchor="top"),
        margin=dict(r=120)
    )
    
    return fig


def create_decalogo_performance_radar(adaptive_results: Dict[str, Any]) -> go.Figure:
    """Create radar chart for Decálogo point performance."""
    if not adaptive_results or "decalogo_scores" not in adaptive_results:
        return go.Figure().add_annotation(
            text="No Decálogo data available", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
    
    decalogo_data = []
    decalogo_scores = adaptive_results["decalogo_scores"]
    
    # Sort points numerically (P1, P2, ..., P10)
    sorted_points = sorted(decalogo_scores.keys(), key=lambda x: int(x[1:]))
    
    for point_id in sorted_points:
        point_data = decalogo_scores[point_id]
        decalogo_data.append({
            "point": point_id,
            "raw_score": point_data.get("raw_score", 0),
            "predicted_score": point_data.get("predicted_score", 0),
            "compliance": point_data.get("compliance_status", "NO_CUMPLE")
        })
    
    df = pd.DataFrame(decalogo_data)
    
    fig = go.Figure()
    
    # Current scores radar
    fig.add_trace(go.Scatterpolar(
        r=df['raw_score'],
        theta=df['point'],
        fill='toself',
        name='Current Performance',
        line=dict(color='#64748b', width=3),
        fillcolor='rgba(100, 116, 139, 0.2)',
        marker=dict(color='#64748b', size=8)
    ))
    
    # Predicted scores radar
    fig.add_trace(go.Scatterpolar(
        r=df['predicted_score'],
        theta=df['point'],
        fill='toself',
        name='Predicted Performance',
        line=dict(color='#3b82f6', width=3),
        fillcolor='rgba(59, 130, 246, 0.2)',
        marker=dict(color='#3b82f6', size=8)
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 1],
                tickvals=[0.2, 0.4, 0.6, 0.8, 1.0],
                ticktext=['20%', '40%', '60%', '80%', '100%'],
                gridcolor='#e2e8f0'
            ),
            angularaxis=dict(
                direction='clockwise',
                period=10,
                gridcolor='#e2e8f0'
            )
        ),
        title=dict(
            text="Decálogo Points Performance - Radar Analysis",
            font=dict(size=16, weight='semibold', color='#1e293b'),
            x=0.5
        ),
        showlegend=True,
        height=500
    )
    
    return fig


def create_feature_importance_chart(adaptive_results: Dict[str, Any]) -> go.Figure:
    """Create feature importance visualization for model interpretability."""
    if not adaptive_results or "feature_importance" not in adaptive_results:
        return go.Figure().add_annotation(
            text="No feature importance data available", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
    
    feature_importance = adaptive_results["feature_importance"]
    
    # Convert to DataFrame and sort
    features_df = pd.DataFrame([
        {"feature": feature, "importance": importance}
        for feature, importance in feature_importance.items()
    ]).sort_values("importance", ascending=True)
    
    # Take top 15 features for clarity
    features_df = features_df.tail(15)
    
    # Color code by importance level
    colors = []
    for importance in features_df['importance']:
        if importance > 0.1:
            colors.append('#ef4444')  # High importance - red
        elif importance > 0.05:
            colors.append('#f59e0b')  # Medium importance - amber
        else:
            colors.append('#10b981')  # Lower importance - green
    
    fig = go.Figure(go.Bar(
        x=features_df['importance'],
        y=features_df['feature'],
        orientation='h',
        marker=dict(color=colors, line=dict(color='rgba(0,0,0,0.1)', width=1)),
        text=[f"{imp:.3f}" for imp in features_df['importance']],
        textposition="outside"
    ))
    
    fig.update_layout(
        title=dict(
            text="Feature Importance - Model Interpretability",
            font=dict(size=16, weight='semibold', color='#1e293b'),
            x=0.5
        ),
        xaxis=dict(
            title="Importance Score",
            tickfont=dict(size=10, color='#64748b'),
        ),
        yaxis=dict(
            title="Features",
            tickfont=dict(size=10, color='#64748b'),
        ),
        height=max(400, len(features_df) * 25),
        margin=dict(l=150, r=50, t=60, b=50)
    )
    
    return fig


def create_prediction_quality_metrics(adaptive_results: Dict[str, Any]) -> html.Div:
    """Create prediction quality metrics display."""
    if not adaptive_results or "prediction_quality_metrics" not in adaptive_results:
        return html.Div([
            html.P("No prediction quality data available", className="text-muted")
        ])
    
    quality_metrics = adaptive_results["prediction_quality_metrics"]
    
    metrics_cards = []
    
    # Feature coverage
    coverage = quality_metrics.get("feature_coverage", 0)
    coverage_class = "score-excellent" if coverage > 0.8 else "score-good" if coverage > 0.6 else "score-fair"
    
    metrics_cards.append(
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5(f"{coverage:.1%}", className=f"metric-value {coverage_class}"),
                    html.P("Feature Coverage", className="metric-label"),
                    html.Small("Completeness of input data", className="text-muted")
                ])
            ])
        ], width=3)
    )
    
    # Historical data availability
    historical = quality_metrics.get("historical_data_available", False)
    hist_class = "score-excellent" if historical else "score-fair"
    hist_text = "Available" if historical else "Limited"
    
    metrics_cards.append(
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5(hist_text, className=f"metric-value {hist_class}"),
                    html.P("Historical Data", className="metric-label"),
                    html.Small("Previous PDT information", className="text-muted")
                ])
            ])
        ], width=3)
    )
    
    # Context completeness
    context_complete = quality_metrics.get("context_completeness", 0)
    context_class = "score-excellent" if context_complete > 0.8 else "score-good" if context_complete > 0.6 else "score-fair"
    
    metrics_cards.append(
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5(f"{context_complete:.1%}", className=f"metric-value {context_class}"),
                    html.P("Context Completeness", className="metric-label"),
                    html.Small("Municipal context data", className="text-muted")
                ])
            ])
        ], width=3)
    )
    
    # Model agreement
    agreement = quality_metrics.get("model_agreement", 0)
    agreement_class = "score-excellent" if agreement > 0.8 else "score-good" if agreement > 0.6 else "score-fair"
    
    metrics_cards.append(
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5(f"{agreement:.1%}", className=f"metric-value {agreement_class}"),
                    html.P("Model Agreement", className="metric-label"),
                    html.Small("Cross-model consistency", className="text-muted")
                ])
            ])
        ], width=3)
    )
    
    return html.Div([
        html.H5("Prediction Quality Assessment", className="subsection-title mb-3"),
        dbc.Row(metrics_cards, className="g-3")
    ])


def get_adaptive_scoring_component() -> html.Div:
    """Get the main adaptive scoring component with all visualizations."""
    return html.Div([
        # Adaptive scoring summary cards
        dbc.Row([
            dbc.Col([
                html.H4("Adaptive Scoring Analysis", className="section-title"),
                html.P("AI-enhanced scoring with predictive insights and gap analysis.", 
                       className="content-text mb-4"),
                html.Div(id="adaptive-scoring-cards")
            ], width=12)
        ], className="mb-4"),
        
        # Main adaptive scoring visualizations
        dbc.Row([
            dbc.Col([
                dcc.Graph(id="dimension-performance-chart"),
            ], width=6),
            dbc.Col([
                dcc.Graph(id="decalogo-radar-chart"),
            ], width=6),
        ], className="mb-4"),
        
        dbc.Row([
            dbc.Col([
                dcc.Graph(id="adaptive-feature-importance-chart"),
            ], width=8),
            dbc.Col([
                html.Div(id="adaptive-prediction-quality-display")
            ], width=4),
        ], className="mb-4"),
        
        # Model insights section
        html.Div([
            html.H5("Model Insights & Interpretability", className="subsection-title"),
            html.Div(id="adaptive-model-insights-content")
        ])
    ])


def create_compliance_status_summary(adaptive_results: Dict[str, Any]) -> html.Div:
    """Create compliance status summary visualization."""
    if not adaptive_results:
        return html.Div([html.P("No compliance data available", className="text-muted")])
    
    # Collect compliance statuses
    dimension_compliance = []
    if "dimension_scores" in adaptive_results:
        for dim_id, dim_data in adaptive_results["dimension_scores"].items():
            status = dim_data.get("compliance_status", "NO_CUMPLE")
            dimension_compliance.append({"type": "Dimension", "id": dim_id, "status": status})
    
    decalogo_compliance = []
    if "decalogo_scores" in adaptive_results:
        for point_id, point_data in adaptive_results["decalogo_scores"].items():
            status = point_data.get("compliance_status", "NO_CUMPLE")
            decalogo_compliance.append({"type": "Decálogo", "id": point_id, "status": status})
    
    all_compliance = dimension_compliance + decalogo_compliance
    
    if not all_compliance:
        return html.Div([html.P("No compliance data available", className="text-muted")])
    
    # Count by status
    status_counts = {"CUMPLE": 0, "CUMPLE_PARCIAL": 0, "NO_CUMPLE": 0}
    for item in all_compliance:
        status_counts[item["status"]] += 1
    
    total = len(all_compliance)
    
    # Create status cards
    status_cards = [
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4(f"{status_counts['CUMPLE']}/{total}", 
                           className="metric-value score-excellent"),
                    html.P("Fully Compliant", className="metric-label"),
                    html.Small(f"{status_counts['CUMPLE']/total:.1%}", className="text-muted")
                ])
            ], className="border-success")
        ], width=4),
        
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4(f"{status_counts['CUMPLE_PARCIAL']}/{total}", 
                           className="metric-value score-fair"),
                    html.P("Partially Compliant", className="metric-label"),
                    html.Small(f"{status_counts['CUMPLE_PARCIAL']/total:.1%}", className="text-muted")
                ])
            ], className="border-warning")
        ], width=4),
        
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4(f"{status_counts['NO_CUMPLE']}/{total}", 
                           className="metric-value score-poor"),
                    html.P("Non-Compliant", className="metric-label"),
                    html.Small(f"{status_counts['NO_CUMPLE']/total:.1%}", className="text-muted")
                ])
            ], className="border-danger")
        ], width=4),
    ]
    
    return html.Div([
        html.H5("Compliance Status Overview", className="subsection-title mb-3"),
        dbc.Row(status_cards, className="g-3")
    ])