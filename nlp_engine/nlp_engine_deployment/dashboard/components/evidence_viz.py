"""
Evidence visualization components.
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from dash import dcc, html, dash_table
import dash_bootstrap_components as dbc
from typing import List, Dict, Optional
import json


def create_evidence_network_placeholder() -> html.Div:
    """Create placeholder for evidence network visualization (future D3.js integration)."""
    return html.Div([
        html.H5("Evidence Network", className="mb-3"),
        html.Div(
            id="evidence-network",
            className="border rounded p-3",
            style={"height": "500px", "background-color": "#f8f9fa"},
            children=[
                html.P("D3.js network visualization will be integrated here", 
                      className="text-muted text-center pt-5"),
                html.P("This will show relationships between evidence items, plans, and criteria",
                      className="text-muted text-center")
            ]
        )
    ])


def create_evidence_timeline(evidence_df: pd.DataFrame) -> go.Figure:
    """Create timeline visualization of evidence creation."""
    if evidence_df.empty:
        return go.Figure().add_annotation(text="No evidence data available", 
                                        xref="paper", yref="paper",
                                        x=0.5, y=0.5, showarrow=False)
    
    # Convert created_date to datetime if it's not already
    evidence_df["created_date"] = pd.to_datetime(evidence_df["created_date"])
    
    # Group by date and evidence type
    timeline_data = evidence_df.groupby([
        evidence_df["created_date"].dt.date, 
        "evidence_type"
    ]).size().reset_index(name="count")
    
    fig = px.bar(
        timeline_data,
        x="created_date",
        y="count",
        color="evidence_type",
        title="Evidence Creation Timeline",
        labels={"created_date": "Date", "count": "Number of Evidence Items"}
    )
    
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Count",
        height=400
    )
    
    return fig


def create_evidence_confidence_scatter(evidence_df: pd.DataFrame) -> go.Figure:
    """Create scatter plot of confidence vs relevance for evidence items."""
    if evidence_df.empty:
        return go.Figure().add_annotation(text="No evidence data available", 
                                        xref="paper", yref="paper",
                                        x=0.5, y=0.5, showarrow=False)
    
    fig = px.scatter(
        evidence_df,
        x="confidence_level",
        y="relevance_score",
        color="evidence_type",
        size="relevance_score",
        hover_data=["plan_name", "source_type"],
        title="Evidence Confidence vs Relevance",
        labels={
            "confidence_level": "Confidence Level",
            "relevance_score": "Relevance Score"
        }
    )
    
    fig.update_layout(
        height=400,
        xaxis=dict(range=[0, 1]),
        yaxis=dict(range=[0, 1])
    )
    
    return fig


def create_evidence_type_distribution(evidence_df: pd.DataFrame) -> go.Figure:
    """Create pie chart of evidence types distribution."""
    if evidence_df.empty:
        return go.Figure().add_annotation(text="No evidence data available", 
                                        xref="paper", yref="paper",
                                        x=0.5, y=0.5, showarrow=False)
    
    type_counts = evidence_df["evidence_type"].value_counts()
    
    fig = go.Figure(data=[go.Pie(
        labels=type_counts.index,
        values=type_counts.values,
        hole=0.3
    )])
    
    fig.update_layout(
        title="Evidence Types Distribution",
        height=400
    )
    
    return fig


def create_evidence_quality_heatmap(evidence_df: pd.DataFrame) -> go.Figure:
    """Create heatmap showing evidence quality across plans and types."""
    if evidence_df.empty:
        return go.Figure().add_annotation(text="No evidence data available", 
                                        xref="paper", yref="paper",
                                        x=0.5, y=0.5, showarrow=False)
    
    # Calculate average quality score (combination of confidence and relevance)
    evidence_df["quality_score"] = (evidence_df["confidence_level"] + evidence_df["relevance_score"]) / 2
    
    # Pivot data for heatmap
    heatmap_data = evidence_df.pivot_table(
        index="plan_name",
        columns="evidence_type",
        values="quality_score",
        aggfunc="mean"
    )
    
    fig = go.Figure(data=go.Heatmap(
        z=heatmap_data.values,
        x=heatmap_data.columns,
        y=heatmap_data.index,
        colorscale='RdYlGn',
        colorbar=dict(title="Average Quality Score")
    ))
    
    fig.update_layout(
        title="Evidence Quality by Plan and Type",
        xaxis_title="Evidence Type",
        yaxis_title="Plans",
        height=max(400, len(heatmap_data.index) * 30)
    )
    
    return fig


def create_evidence_table(evidence_df: pd.DataFrame, max_rows: int = 100) -> dash_table.DataTable:
    """Create interactive evidence data table."""
    if evidence_df.empty:
        return dash_table.DataTable(
            columns=[{"name": "No Data", "id": "no_data"}],
            data=[{"no_data": "No evidence data available"}]
        )
    
    # Select and rename columns for display
    display_df = evidence_df[[
        "evidence_id", "plan_name", "evidence_type", "source_type",
        "confidence_level", "relevance_score", "created_date", "summary"
    ]].head(max_rows).copy()
    
    display_df["created_date"] = pd.to_datetime(display_df["created_date"]).dt.strftime("%Y-%m-%d")
    
    return dash_table.DataTable(
        id="evidence-table",
        columns=[
            {"name": "Evidence ID", "id": "evidence_id", "type": "text"},
            {"name": "Plan", "id": "plan_name", "type": "text"},
            {"name": "Type", "id": "evidence_type", "type": "text"},
            {"name": "Source", "id": "source_type", "type": "text"},
            {"name": "Confidence", "id": "confidence_level", "type": "numeric", "format": {"specifier": ".2f"}},
            {"name": "Relevance", "id": "relevance_score", "type": "numeric", "format": {"specifier": ".2f"}},
            {"name": "Date", "id": "created_date", "type": "text"},
            {"name": "Summary", "id": "summary", "type": "text"}
        ],
        data=display_df.to_dict("records"),
        filter_action="native",
        sort_action="native",
        page_action="native",
        page_size=20,
        style_cell={
            "textAlign": "left",
            "padding": "10px",
            "fontFamily": "Arial"
        },
        style_header={
            "backgroundColor": "rgb(230, 230, 230)",
            "fontWeight": "bold"
        },
        style_data_conditional=[
            {
                "if": {"row_index": "odd"},
                "backgroundColor": "rgb(248, 248, 248)"
            }
        ],
        tooltip_data=[
            {
                column: {"value": str(value)[:100] + "..." if len(str(value)) > 100 else str(value), "type": "markdown"}
                for column, value in row.items()
            } for row in display_df.to_dict("records")
        ],
        tooltip_duration=None
    )


def get_evidence_visualization_component() -> html.Div:
    """Get the main evidence visualization component."""
    return html.Div([
        # Evidence metrics cards
        dbc.Row([
            dbc.Col([
                html.Div(id="evidence-cards")
            ], width=12)
        ], className="mb-4"),
        
        # Network visualization placeholder (future D3.js integration)
        dbc.Row([
            dbc.Col([
                create_evidence_network_placeholder()
            ], width=12)
        ], className="mb-4"),
        
        # Evidence analysis charts
        dbc.Row([
            dbc.Col([
                dcc.Graph(id="evidence-timeline"),
            ], width=6),
            dbc.Col([
                dcc.Graph(id="evidence-confidence-scatter"),
            ], width=6),
        ], className="mb-4"),
        
        dbc.Row([
            dbc.Col([
                dcc.Graph(id="evidence-type-distribution"),
            ], width=6),
            dbc.Col([
                dcc.Graph(id="evidence-quality-heatmap"),
            ], width=6),
        ], className="mb-4"),
        
        # Evidence data table
        dbc.Row([
            dbc.Col([
                html.H5("Evidence Details", className="mb-3"),
                html.Div(id="evidence-table-container")
            ], width=12)
        ])
    ])