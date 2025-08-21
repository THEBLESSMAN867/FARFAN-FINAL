"""
Multi-criteria scores display components.
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from dash import dcc, html, callback, Input, Output, State
import dash_bootstrap_components as dbc
from typing import List, Dict, Optional


def create_score_cards(scores_df: pd.DataFrame) -> List[dbc.Card]:
    """Create score summary cards for key metrics."""
    if scores_df.empty:
        return [dbc.Card(dbc.CardBody([html.H4("No Data Available")]), className="mb-3")]
    
    # Calculate key metrics
    avg_score = scores_df["normalized_score"].mean()
    total_plans = scores_df["plan_id"].nunique()
    total_criteria = scores_df["criterion"].nunique()
    
    cards = [
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{avg_score:.2f}", className="card-title text-primary"),
                html.P("Average Score", className="card-text text-muted"),
            ])
        ], className="text-center mb-3"),
        
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{total_plans}", className="card-title text-success"),
                html.P("Total Plans", className="card-text text-muted"),
            ])
        ], className="text-center mb-3"),
        
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{total_criteria}", className="card-title text-info"),
                html.P("Criteria", className="card-text text-muted"),
            ])
        ], className="text-center mb-3"),
    ]
    
    return cards


def create_radar_chart(scores_df: pd.DataFrame, plan_id: Optional[str] = None) -> go.Figure:
    """Create radar chart for multi-criteria scores."""
    if scores_df.empty:
        return go.Figure().add_annotation(text="No data available", 
                                        xref="paper", yref="paper",
                                        x=0.5, y=0.5, showarrow=False)
    
    if plan_id:
        df_filtered = scores_df[scores_df["plan_id"] == plan_id]
    else:
        # Show average scores across all plans
        df_filtered = scores_df.groupby("criterion")["normalized_score"].mean().reset_index()
        df_filtered["plan_id"] = "Average"
    
    if df_filtered.empty:
        return go.Figure().add_annotation(text=f"No data for plan: {plan_id}", 
                                        xref="paper", yref="paper",
                                        x=0.5, y=0.5, showarrow=False)
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=df_filtered["normalized_score"],
        theta=df_filtered["criterion"],
        fill='toself',
        name=df_filtered["plan_id"].iloc[0] if plan_id else "Average",
        line=dict(color='rgb(0,100,200)')
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 1]
            )),
        showlegend=True,
        title=f"Multi-Criteria Scores - {df_filtered['plan_id'].iloc[0] if plan_id else 'Average'}",
        height=400
    )
    
    return fig


def create_heatmap(scores_df: pd.DataFrame) -> go.Figure:
    """Create heatmap showing scores across plans and criteria."""
    if scores_df.empty:
        return go.Figure().add_annotation(text="No data available", 
                                        xref="paper", yref="paper",
                                        x=0.5, y=0.5, showarrow=False)
    
    # Pivot data for heatmap
    heatmap_data = scores_df.pivot_table(
        index="plan_id", 
        columns="criterion", 
        values="normalized_score",
        aggfunc="mean"
    )
    
    fig = go.Figure(data=go.Heatmap(
        z=heatmap_data.values,
        x=heatmap_data.columns,
        y=heatmap_data.index,
        colorscale='RdYlBu',
        reversescale=True,
        colorbar=dict(title="Normalized Score")
    ))
    
    fig.update_layout(
        title="Plan Performance Heatmap",
        xaxis_title="Criteria",
        yaxis_title="Plans",
        height=max(400, len(heatmap_data.index) * 30)
    )
    
    return fig


def create_score_distribution(scores_df: pd.DataFrame) -> go.Figure:
    """Create distribution plot of scores."""
    if scores_df.empty:
        return go.Figure().add_annotation(text="No data available", 
                                        xref="paper", yref="paper",
                                        x=0.5, y=0.5, showarrow=False)
    
    fig = px.histogram(
        scores_df, 
        x="normalized_score", 
        color="category",
        title="Score Distribution by Category",
        nbins=20,
        opacity=0.7
    )
    
    fig.update_layout(
        xaxis_title="Normalized Score",
        yaxis_title="Count",
        height=400
    )
    
    return fig


def create_score_comparison_bar(scores_df: pd.DataFrame, top_n: int = 10) -> go.Figure:
    """Create bar chart comparing top performing plans."""
    if scores_df.empty:
        return go.Figure().add_annotation(text="No data available", 
                                        xref="paper", yref="paper",
                                        x=0.5, y=0.5, showarrow=False)
    
    # Calculate average score per plan
    plan_scores = scores_df.groupby("plan_id")["normalized_score"].mean().reset_index()
    plan_scores = plan_scores.sort_values("normalized_score", ascending=False).head(top_n)
    
    fig = px.bar(
        plan_scores,
        x="plan_id",
        y="normalized_score",
        title=f"Top {top_n} Plans by Average Score",
        color="normalized_score",
        color_continuous_scale="viridis"
    )
    
    fig.update_layout(
        xaxis_title="Plan ID",
        yaxis_title="Average Normalized Score",
        height=400,
        xaxis_tickangle=-45
    )
    
    return fig


def get_score_display_component() -> html.Div:
    """Get the main score display component with all visualizations."""
    return html.Div([
        # Score cards row
        dbc.Row([
            dbc.Col([
                html.Div(id="score-cards")
            ], width=12)
        ], className="mb-4"),
        
        # Main visualizations
        dbc.Row([
            dbc.Col([
                dcc.Graph(id="radar-chart"),
            ], width=6),
            dbc.Col([
                dcc.Graph(id="score-heatmap"),
            ], width=6),
        ], className="mb-4"),
        
        dbc.Row([
            dbc.Col([
                dcc.Graph(id="score-distribution"),
            ], width=6),
            dbc.Col([
                dcc.Graph(id="score-comparison"),
            ], width=6),
        ]),
        
        # Container for future Three.js integration
        html.Div([
            html.H5("3D Visualization", className="mt-4 mb-3"),
            html.Div(
                id="threejs-container", 
                className="border rounded p-3",
                style={"height": "400px", "background-color": "#f8f9fa"},
                children=[
                    html.P("Three.js visualization will be integrated here", 
                          className="text-muted text-center pt-5")
                ]
            )
        ])
    ])