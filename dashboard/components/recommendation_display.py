"""
Intelligent Recommendation Engine visualization components for the dashboard.
Displays comprehensive recommendation information from PDT analysis system.
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from dash import dcc, html, callback, Input, Output, State
import dash_bootstrap_components as dbc
from typing import Dict, List, Optional, Any
import numpy as np
from datetime import datetime


def create_recommendation_summary_cards(recommendations: Dict[str, Any]) -> List[dbc.Card]:
    """Create recommendation summary cards with priority-based color coding."""
    if not recommendations or "recommendations" not in recommendations:
        return [dbc.Card(dbc.CardBody([
            html.H4("No Recommendations Data", className="metric-value")
        ]), className="card metric-card")]
    
    rec_list = recommendations["recommendations"]
    summary = recommendations.get("summary", {})
    
    total_recs = len(rec_list)
    high_priority = sum(1 for rec in rec_list if rec.get("priority") == "HIGH")
    avg_impact = np.mean([rec.get("expected_impact", 0) for rec in rec_list]) if rec_list else 0
    avg_confidence = np.mean([rec.get("confidence", 0) for rec in rec_list]) if rec_list else 0
    
    cards = [
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{total_recs}", className="metric-value primary"),
                html.P("Total Recommendations", className="metric-label"),
                html.Small(f"{high_priority} High Priority", className="text-muted")
            ], className="metric-card")
        ], className="card"),
        
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{high_priority}", 
                       className=f"metric-value {'score-poor' if high_priority > 5 else 'score-fair' if high_priority > 2 else 'score-good'}"),
                html.P("High Priority Items", className="metric-label"),
                html.Small("Immediate Action Required", className="text-muted")
            ], className="metric-card")
        ], className="card"),
        
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{avg_impact:.3f}", 
                       className=f"metric-value {'score-excellent' if avg_impact > 0.7 else 'score-good' if avg_impact > 0.5 else 'score-fair'}"),
                html.P("Avg Expected Impact", className="metric-label"),
                html.Small("Potential Improvement", className="text-muted")
            ], className="metric-card")
        ], className="card"),
        
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{avg_confidence:.1%}", 
                       className=f"metric-value {'score-excellent' if avg_confidence > 0.8 else 'score-good' if avg_confidence > 0.6 else 'score-fair'}"),
                html.P("Avg Confidence", className="metric-label"),
                html.Small("Recommendation Reliability", className="text-muted")
            ], className="metric-card")
        ], className="card"),
    ]
    
    return cards


def create_recommendation_priority_chart(recommendations: Dict[str, Any]) -> go.Figure:
    """Create priority distribution visualization."""
    if not recommendations or "recommendations" not in recommendations:
        return go.Figure().add_annotation(
            text="No recommendation data available", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
    
    rec_list = recommendations["recommendations"]
    
    # Count by priority
    priority_counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for rec in rec_list:
        priority = rec.get("priority", "MEDIUM")
        priority_counts[priority] += 1
    
    # Create pie chart
    colors = ['#ef4444', '#f59e0b', '#10b981']  # Red, Amber, Green
    
    fig = go.Figure(data=[go.Pie(
        labels=list(priority_counts.keys()),
        values=list(priority_counts.values()),
        marker_colors=colors,
        hole=0.4,
        textinfo='label+percent+value',
        texttemplate='%{label}<br>%{value}<br>(%{percent})',
    )])
    
    fig.update_layout(
        title=dict(
            text="Recommendations by Priority Level",
            font=dict(size=16, weight='semibold', color='#1e293b'),
            x=0.5
        ),
        height=300,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
    )
    
    return fig


def create_recommendation_impact_scatter(recommendations: Dict[str, Any]) -> go.Figure:
    """Create impact vs difficulty scatter plot."""
    if not recommendations or "recommendations" not in recommendations:
        return go.Figure().add_annotation(
            text="No recommendation data available", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
    
    rec_list = recommendations["recommendations"]
    
    # Prepare data
    scatter_data = []
    for rec in rec_list:
        difficulty_map = {"EASY": 1, "MEDIUM": 2, "HARD": 3}
        priority_map = {"LOW": 5, "MEDIUM": 10, "HIGH": 15}
        
        scatter_data.append({
            "title": rec.get("title", "")[:50] + "...",
            "impact": rec.get("expected_impact", 0),
            "difficulty": difficulty_map.get(rec.get("implementation_difficulty", "MEDIUM"), 2),
            "confidence": rec.get("confidence", 0),
            "priority": rec.get("priority", "MEDIUM"),
            "category": rec.get("category", "General"),
            "size": priority_map.get(rec.get("priority", "MEDIUM"), 10)
        })
    
    df = pd.DataFrame(scatter_data)
    
    if df.empty:
        return go.Figure().add_annotation(text="No data to display", x=0.5, y=0.5)
    
    # Color by category
    category_colors = {
        'participacion': '#3b82f6',
        'desarrollo_economico': '#8b5cf6', 
        'medio_ambiente': '#10b981',
        'infraestructura': '#06b6d4',
        'educacion': '#ef4444',
        'salud': '#84cc16',
        'gestion_urbana': '#f59e0b'
    }
    
    fig = px.scatter(
        df,
        x='difficulty',
        y='impact',
        size='size',
        color='category',
        hover_name='title',
        hover_data={'confidence': ':.1%', 'priority': True},
        color_discrete_map=category_colors,
        title="Impact vs Implementation Difficulty"
    )
    
    # Add quadrant lines
    fig.add_hline(y=0.5, line_dash="dash", line_color="#94a3b8", opacity=0.7)
    fig.add_vline(x=2, line_dash="dash", line_color="#94a3b8", opacity=0.7)
    
    # Add quadrant labels
    fig.add_annotation(x=1.2, y=0.9, text="Quick Wins", showarrow=False, 
                      font=dict(size=12, color="#10b981", weight="bold"))
    fig.add_annotation(x=2.8, y=0.9, text="Major Projects", showarrow=False,
                      font=dict(size=12, color="#3b82f6", weight="bold"))
    fig.add_annotation(x=1.2, y=0.1, text="Fill-ins", showarrow=False,
                      font=dict(size=12, color="#64748b"))
    fig.add_annotation(x=2.8, y=0.1, text="Questionable", showarrow=False,
                      font=dict(size=12, color="#ef4444"))
    
    fig.update_layout(
        xaxis=dict(
            title="Implementation Difficulty",
            tickvals=[1, 2, 3],
            ticktext=["Easy", "Medium", "Hard"]
        ),
        yaxis=dict(title="Expected Impact"),
        height=400
    )
    
    return fig


def create_category_breakdown_chart(recommendations: Dict[str, Any]) -> go.Figure:
    """Create recommendation category breakdown."""
    if not recommendations or "recommendations" not in recommendations:
        return go.Figure().add_annotation(
            text="No recommendation data available", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
    
    rec_list = recommendations["recommendations"]
    
    # Count by category
    category_data = {}
    for rec in rec_list:
        category = rec.get("category", "General")
        if category not in category_data:
            category_data[category] = {"count": 0, "total_impact": 0, "avg_confidence": 0}
        
        category_data[category]["count"] += 1
        category_data[category]["total_impact"] += rec.get("expected_impact", 0)
        category_data[category]["avg_confidence"] += rec.get("confidence", 0)
    
    # Calculate averages
    for category in category_data:
        count = category_data[category]["count"]
        category_data[category]["avg_impact"] = category_data[category]["total_impact"] / count
        category_data[category]["avg_confidence"] = category_data[category]["avg_confidence"] / count
    
    # Create DataFrame
    df = pd.DataFrame([
        {
            "category": cat,
            "count": data["count"],
            "avg_impact": data["avg_impact"],
            "avg_confidence": data["avg_confidence"]
        }
        for cat, data in category_data.items()
    ]).sort_values("count", ascending=True)
    
    # Create horizontal bar chart
    fig = go.Figure(go.Bar(
        x=df['count'],
        y=df['category'],
        orientation='h',
        marker=dict(
            color=df['avg_impact'],
            colorscale='RdYlGn',
            showscale=True,
            colorbar=dict(title="Avg Impact")
        ),
        text=[f"{count} recs" for count in df['count']],
        textposition="outside"
    ))
    
    fig.update_layout(
        title="Recommendations by Category",
        xaxis=dict(title="Number of Recommendations"),
        yaxis=dict(title="Category"),
        height=max(300, len(df) * 30)
    )
    
    return fig


def create_recommendation_timeline(recommendations: Dict[str, Any]) -> go.Figure:
    """Create implementation timeline visualization."""
    if not recommendations or "recommendations" not in recommendations:
        return go.Figure().add_annotation(
            text="No recommendation data available", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
    
    rec_list = recommendations["recommendations"]
    
    # Estimate timeline based on difficulty and priority
    timeline_data = []
    current_week = 0
    
    # Sort by priority (HIGH first) then by difficulty
    priority_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    difficulty_weeks = {"EASY": 4, "MEDIUM": 12, "HARD": 24}
    
    sorted_recs = sorted(rec_list, key=lambda x: (
        priority_order.get(x.get("priority", "MEDIUM"), 1),
        difficulty_weeks.get(x.get("implementation_difficulty", "MEDIUM"), 12)
    ))
    
    for i, rec in enumerate(sorted_recs[:10]):  # Top 10 for clarity
        duration = difficulty_weeks.get(rec.get("implementation_difficulty", "MEDIUM"), 12)
        
        timeline_data.append({
            "Task": rec.get("title", "")[:30] + "...",
            "Start": current_week,
            "Finish": current_week + duration,
            "Duration": duration,
            "Priority": rec.get("priority", "MEDIUM"),
            "Category": rec.get("category", "General")
        })
        
        current_week += max(2, duration // 2)  # Overlap allowed
    
    df = pd.DataFrame(timeline_data)
    
    if df.empty:
        return go.Figure().add_annotation(text="No timeline data", x=0.5, y=0.5)
    
    # Create Gantt-like chart
    fig = go.Figure()
    
    colors = {"HIGH": "#ef4444", "MEDIUM": "#f59e0b", "LOW": "#10b981"}
    
    for i, row in df.iterrows():
        fig.add_trace(go.Bar(
            name=row['Priority'],
            x=[row['Duration']],
            y=[row['Task']],
            base=[row['Start']],
            orientation='h',
            marker_color=colors.get(row['Priority'], '#64748b'),
            showlegend=(i == 0 or row['Priority'] not in [r['Priority'] for r in df.iloc[:i].to_dict('records')]),
            text=f"{row['Duration']}w",
            textposition="middle"
        ))
    
    fig.update_layout(
        title="Implementation Timeline (Top 10 Recommendations)",
        xaxis=dict(title="Weeks from Start"),
        yaxis=dict(title="Recommendations"),
        barmode='overlay',
        height=max(400, len(df) * 35)
    )
    
    return fig


def create_recommendation_details_table(recommendations: Dict[str, Any]) -> html.Div:
    """Create detailed recommendations table."""
    if not recommendations or "recommendations" not in recommendations:
        return html.Div([html.P("No recommendations available", className="text-muted")])
    
    rec_list = recommendations["recommendations"]
    
    # Sort by priority and impact
    priority_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    sorted_recs = sorted(rec_list, key=lambda x: (
        priority_order.get(x.get("priority", "MEDIUM"), 1),
        -x.get("expected_impact", 0)
    ))
    
    table_rows = []
    
    for rec in sorted_recs[:20]:  # Top 20 recommendations
        priority = rec.get("priority", "MEDIUM")
        priority_badge_class = {
            "HIGH": "badge bg-danger",
            "MEDIUM": "badge bg-warning", 
            "LOW": "badge bg-success"
        }.get(priority, "badge bg-secondary")
        
        difficulty = rec.get("implementation_difficulty", "MEDIUM")
        difficulty_badge_class = {
            "EASY": "badge bg-success",
            "MEDIUM": "badge bg-warning",
            "HARD": "badge bg-danger"
        }.get(difficulty, "badge bg-secondary")
        
        table_rows.append(
            html.Tr([
                html.Td([
                    html.Strong(rec.get("title", "")[:50] + ("..." if len(rec.get("title", "")) > 50 else "")),
                    html.Br(),
                    html.Small(rec.get("category", "General"), className="text-muted")
                ]),
                html.Td([
                    html.Span(priority, className=priority_badge_class)
                ]),
                html.Td([
                    html.Span(difficulty, className=difficulty_badge_class)
                ]),
                html.Td([
                    f"{rec.get('expected_impact', 0):.3f}"
                ], style={"text-align": "center"}),
                html.Td([
                    f"{rec.get('confidence', 0):.1%}"
                ], style={"text-align": "center"}),
                html.Td([
                    html.Button("Details", className="btn btn-sm btn-outline-primary",
                               id=f"rec-detail-{rec.get('recommendation_id', '')}")
                ])
            ])
        )
    
    table = html.Div([
        html.H5("Detailed Recommendations", className="subsection-title mb-3"),
        html.Div([
            html.Table([
                html.Thead([
                    html.Tr([
                        html.Th("Recommendation"),
                        html.Th("Priority"),
                        html.Th("Difficulty"),
                        html.Th("Impact"),
                        html.Th("Confidence"),
                        html.Th("Actions")
                    ])
                ], className="table-dark"),
                html.Tbody(table_rows)
            ], className="table table-hover")
        ], className="table-responsive")
    ])
    
    return table


def get_recommendation_component() -> html.Div:
    """Get the main recommendation component with all visualizations."""
    return html.Div([
        # Recommendation summary cards
        dbc.Row([
            dbc.Col([
                html.H4("Intelligent Recommendations", className="section-title"),
                html.P("AI-generated actionable insights and implementation guidance for territorial development improvement.", 
                       className="content-text mb-4"),
                html.Div(id="recommendation-summary-cards")
            ], width=12)
        ], className="mb-4"),
        
        # Quick overview charts
        dbc.Row([
            dbc.Col([
                dcc.Graph(id="recommendation-priority-chart"),
            ], width=4),
            dbc.Col([
                dcc.Graph(id="recommendation-impact-scatter"),
            ], width=8),
        ], className="mb-4"),
        
        # Category and timeline analysis
        dbc.Row([
            dbc.Col([
                dcc.Graph(id="category-breakdown-chart"),
            ], width=6),
            dbc.Col([
                dcc.Graph(id="recommendation-timeline-chart"),
            ], width=6),
        ], className="mb-4"),
        
        # Detailed recommendations table
        dbc.Row([
            dbc.Col([
                html.Div(id="rec-details-table")
            ], width=12)
        ], className="mb-4"),
        
        # Gap analysis insights
        html.Div([
            html.H5("Gap Analysis Insights", className="subsection-title"),
            html.Div(id="rec-gap-analysis-content")
        ])
    ])


def create_gap_analysis_visualization(recommendations: Dict[str, Any]) -> html.Div:
    """Create gap analysis insights visualization."""
    if not recommendations or "gap_analysis" not in recommendations:
        return html.Div([html.P("No gap analysis data available", className="text-muted")])
    
    gap_data = recommendations["gap_analysis"]
    
    # Convert gap data to DataFrame for visualization
    gaps_df = pd.DataFrame([
        {"component": comp, "gap_magnitude": gap}
        for comp, gap in gap_data.items()
        if isinstance(gap, (int, float))
    ]).sort_values("gap_magnitude", ascending=True)
    
    if gaps_df.empty:
        return html.Div([html.P("No gap analysis data available", className="text-muted")])
    
    # Take top 10 gaps
    gaps_df = gaps_df.tail(10)
    
    # Create horizontal bar chart
    colors = []
    for gap in gaps_df['gap_magnitude']:
        if gap > 0.3:
            colors.append('#ef4444')  # Critical gap - red
        elif gap > 0.2:
            colors.append('#f59e0b')  # Significant gap - amber
        elif gap > 0.1:
            colors.append('#84cc16')  # Moderate gap - light green
        else:
            colors.append('#10b981')  # Minor gap - green
    
    fig = go.Figure(go.Bar(
        x=gaps_df['gap_magnitude'],
        y=gaps_df['component'],
        orientation='h',
        marker=dict(color=colors, line=dict(color='rgba(0,0,0,0.1)', width=1)),
        text=[f"{gap:.3f}" for gap in gaps_df['gap_magnitude']],
        textposition="outside"
    ))
    
    fig.update_layout(
        title="Performance Gaps Analysis - Areas for Improvement",
        xaxis=dict(title="Gap Magnitude"),
        yaxis=dict(title="Components"),
        height=max(300, len(gaps_df) * 25),
        margin=dict(l=150, r=50)
    )
    
    return html.Div([
        html.H6("Performance Gaps by Component", className="mb-3"),
        dcc.Graph(figure=fig),
        html.P("Gaps represent the difference between predicted and actual performance. "
               "Larger gaps indicate greater improvement potential.", 
               className="text-muted small mt-2")
    ])