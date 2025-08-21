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
    """Create score summary cards with strategic color coding."""
    if scores_df.empty:
        return [dbc.Card(dbc.CardBody([
            html.H4("No Data Available", className="metric-value")
        ]), className="card metric-card")]
    
    # Calculate key metrics
    avg_score = scores_df["normalized_score"].mean()
    total_plans = scores_df["plan_id"].nunique()
    total_criteria = scores_df["criterion"].nunique()
    
    # Determine score classification for semantic coloring
    score_class = get_score_class(avg_score)
    
    cards = [
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{avg_score:.2f}", 
                       className=f"metric-value {score_class}"),
                html.P("Average Score", className="metric-label"),
            ], className="metric-card")
        ], className="card"),
        
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{total_plans}", 
                       className="metric-value primary"),
                html.P("Total Plans", className="metric-label"),
            ], className="metric-card")
        ], className="card"),
        
        dbc.Card([
            dbc.CardBody([
                html.H4(f"{total_criteria}", 
                       className="metric-value primary"),
                html.P("Criteria Evaluated", className="metric-label"),
            ], className="metric-card")
        ], className="card"),
    ]
    
    return cards


def get_score_class(score: float) -> str:
    """Get CSS class for score-based semantic coloring."""
    if score >= 0.8:
        return "score-excellent"
    elif score >= 0.6:
        return "score-good" 
    elif score >= 0.4:
        return "score-fair"
    else:
        return "score-poor"


def create_radar_chart(scores_df: pd.DataFrame, plan_id: Optional[str] = None) -> go.Figure:
    """Create radar chart with strategic color coding."""
    if scores_df.empty:
        return go.Figure().add_annotation(
            text="No data available", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=14, color="#64748b")
        )
    
    if plan_id:
        df_filtered = scores_df[scores_df["plan_id"] == plan_id]
    else:
        df_filtered = scores_df.groupby("criterion")["normalized_score"].mean().reset_index()
        df_filtered["plan_id"] = "Average"
    
    if df_filtered.empty:
        return go.Figure().add_annotation(
            text=f"No data for plan: {plan_id}", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=14, color="#64748b")
        )
    
    # Strategic color selection based on performance
    avg_score = df_filtered["normalized_score"].mean()
    if avg_score >= 0.8:
        line_color = '#10b981'  # Success green
        fill_color = 'rgba(16, 185, 129, 0.2)'
    elif avg_score >= 0.6:
        line_color = '#84cc16'  # Good performance
        fill_color = 'rgba(132, 204, 22, 0.2)'
    elif avg_score >= 0.4:
        line_color = '#f59e0b'  # Warning amber
        fill_color = 'rgba(245, 158, 11, 0.2)'
    else:
        line_color = '#ef4444'  # Danger red
        fill_color = 'rgba(239, 68, 68, 0.2)'
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=df_filtered["normalized_score"],
        theta=df_filtered["criterion"],
        fill='toself',
        name=df_filtered["plan_id"].iloc[0] if plan_id else "Average Performance",
        line=dict(color=line_color, width=3),
        fillcolor=fill_color,
        marker=dict(color=line_color, size=8)
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 1],
                tickvals=[0.2, 0.4, 0.6, 0.8, 1.0],
                ticktext=['0.2', '0.4', '0.6', '0.8', '1.0'],
                gridcolor='#e2e8f0',
                linecolor='#cbd5e1'
            ),
            angularaxis=dict(
                gridcolor='#e2e8f0',
                linecolor='#cbd5e1'
            )
        ),
        showlegend=True,
        title=dict(
            text=f"Multi-Criteria Performance - {df_filtered['plan_id'].iloc[0] if plan_id else 'Average'}",
            font=dict(size=16, weight='semibold', color='#1e293b'),
            x=0.5
        ),
        height=400,
        paper_bgcolor='white',
        plot_bgcolor='white',
        font=dict(family="Inter, sans-serif", size=12, color='#64748b')
    )
    
    return fig


def create_heatmap(scores_df: pd.DataFrame) -> go.Figure:
    """Create strategic color-coded heatmap for plan performance."""
    if scores_df.empty:
        return go.Figure().add_annotation(
            text="No data available", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=14, color="#64748b")
        )
    
    # Pivot data for heatmap
    heatmap_data = scores_df.pivot_table(
        index="plan_id", 
        columns="criterion", 
        values="normalized_score",
        aggfunc="mean"
    )
    
    # Strategic colorscale aligned with performance semantics
    colorscale = [
        [0.0, '#ef4444'],    # Red for poor performance (0-0.2)
        [0.2, '#f97316'],    # Orange for below average (0.2-0.4)
        [0.4, '#f59e0b'],    # Amber for fair (0.4-0.6)
        [0.6, '#84cc16'],    # Light green for good (0.6-0.8)
        [0.8, '#22c55e'],    # Green for very good (0.8-0.9)
        [1.0, '#10b981']     # Emerald for excellent (0.9-1.0)
    ]
    
    fig = go.Figure(data=go.Heatmap(
        z=heatmap_data.values,
        x=heatmap_data.columns,
        y=heatmap_data.index,
        colorscale=colorscale,
        showscale=True,
        colorbar=dict(
            title=dict(
                text="Performance Score",
                font=dict(size=12, weight='medium', color='#334155')
            ),
            tickvals=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
            ticktext=['Poor', 'Below Avg', 'Fair', 'Good', 'Very Good', 'Excellent'],
            tickfont=dict(size=10, color='#64748b'),
            thickness=15,
            len=0.9
        ),
        hovertemplate='<b>Plan:</b> %{y}<br>' +
                     '<b>Criterion:</b> %{x}<br>' +
                     '<b>Score:</b> %{z:.3f}<extra></extra>',
        text=[[f"{val:.2f}" if not pd.isna(val) else "" 
               for val in row] for row in heatmap_data.values],
        texttemplate="%{text}",
        textfont=dict(size=10, color="white", weight='medium')
    ))
    
    fig.update_layout(
        title=dict(
            text="Performance Heatmap - Plans vs Criteria",
            font=dict(size=16, weight='semibold', color='#1e293b'),
            x=0.5
        ),
        xaxis=dict(
            title=dict(text="Evaluation Criteria", 
                      font=dict(size=12, weight='medium', color='#334155')),
            tickfont=dict(size=10, color='#64748b'),
            tickangle=-45,
            showgrid=False
        ),
        yaxis=dict(
            title=dict(text="Development Plans", 
                      font=dict(size=12, weight='medium', color='#334155')),
            tickfont=dict(size=10, color='#64748b'),
            showgrid=False
        ),
        height=max(400, len(heatmap_data.index) * 35),
        margin=dict(l=100, r=100, t=60, b=100),
        paper_bgcolor='white',
        plot_bgcolor='white',
        font=dict(family="Inter, sans-serif")
    )
    
    return fig


def create_score_distribution(scores_df: pd.DataFrame) -> go.Figure:
    """Create score distribution with strategic color coding by category."""
    if scores_df.empty:
        return go.Figure().add_annotation(
            text="No data available", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=14, color="#64748b")
        )
    
    # Strategic category color mapping for consistency
    category_colors = {
        'Governance': '#3b82f6',      # Primary blue
        'Environment': '#10b981',     # Success green  
        'Social': '#f59e0b',          # Warning amber
        'Economic': '#8b5cf6',        # Purple
        'Infrastructure': '#06b6d4',  # Cyan
        'Education': '#ef4444',       # Red
        'Health': '#84cc16'           # Light green
    }
    
    fig = px.histogram(
        scores_df, 
        x="normalized_score", 
        color="category",
        title="Score Distribution by Category",
        nbins=25,
        opacity=0.8,
        color_discrete_map=category_colors,
        hover_data=['criterion']
    )
    
    # Add performance zone indicators
    fig.add_vline(x=0.4, line_dash="dash", line_color="#ef4444", 
                  annotation_text="Poor Threshold", annotation_position="top")
    fig.add_vline(x=0.6, line_dash="dash", line_color="#f59e0b", 
                  annotation_text="Fair Threshold", annotation_position="top")
    fig.add_vline(x=0.8, line_dash="dash", line_color="#10b981", 
                  annotation_text="Excellence Threshold", annotation_position="top")
    
    fig.update_layout(
        title=dict(
            text="Performance Distribution by Category",
            font=dict(size=16, weight='semibold', color='#1e293b'),
            x=0.5
        ),
        xaxis=dict(
            title=dict(text="Performance Score", 
                      font=dict(size=12, weight='medium', color='#334155')),
            tickfont=dict(size=10, color='#64748b'),
            range=[0, 1],
            showgrid=True,
            gridcolor='#e2e8f0'
        ),
        yaxis=dict(
            title=dict(text="Frequency", 
                      font=dict(size=12, weight='medium', color='#334155')),
            tickfont=dict(size=10, color='#64748b'),
            showgrid=True,
            gridcolor='#e2e8f0'
        ),
        height=400,
        paper_bgcolor='white',
        plot_bgcolor='white',
        font=dict(family="Inter, sans-serif"),
        legend=dict(
            orientation="v",
            yanchor="top",
            y=1,
            xanchor="left", 
            x=1.02,
            font=dict(size=10, color='#64748b')
        ),
        margin=dict(r=120)
    )
    
    return fig


def create_score_comparison_bar(scores_df: pd.DataFrame, top_n: int = 10) -> go.Figure:
    """Create strategic color-coded bar chart for plan comparison."""
    if scores_df.empty:
        return go.Figure().add_annotation(
            text="No data available", 
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=14, color="#64748b")
        )
    
    # Calculate average score per plan
    plan_scores = scores_df.groupby("plan_id")["normalized_score"].mean().reset_index()
    plan_scores = plan_scores.sort_values("normalized_score", ascending=False).head(top_n)
    
    # Apply semantic coloring based on performance levels
    plan_scores['color'] = plan_scores['normalized_score'].apply(
        lambda x: '#10b981' if x >= 0.8 else  # Excellence - green
                  '#84cc16' if x >= 0.6 else   # Good - light green  
                  '#f59e0b' if x >= 0.4 else   # Fair - amber
                  '#ef4444'                     # Poor - red
    )
    
    plan_scores['performance_level'] = plan_scores['normalized_score'].apply(
        lambda x: 'Excellent' if x >= 0.8 else
                  'Good' if x >= 0.6 else
                  'Fair' if x >= 0.4 else
                  'Poor'
    )
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=plan_scores["plan_id"],
        y=plan_scores["normalized_score"],
        marker=dict(
            color=plan_scores['color'],
            line=dict(color='rgba(0,0,0,0.1)', width=1)
        ),
        text=[f"{score:.3f}" for score in plan_scores["normalized_score"]],
        textposition="outside",
        textfont=dict(size=10, weight='medium', color='#334155'),
        hovertemplate='<b>Plan:</b> %{x}<br>' +
                     '<b>Score:</b> %{y:.3f}<br>' +
                     '<b>Level:</b> %{customdata}<extra></extra>',
        customdata=plan_scores['performance_level']
    ))
    
    # Add performance zone backgrounds
    fig.add_hrect(y0=0.8, y1=1.0, fillcolor="#10b981", opacity=0.1, 
                  line_width=0, annotation_text="Excellence Zone", 
                  annotation_position="top left")
    fig.add_hrect(y0=0.6, y1=0.8, fillcolor="#84cc16", opacity=0.1, 
                  line_width=0, annotation_text="Good Performance", 
                  annotation_position="top left")
    fig.add_hrect(y0=0.4, y1=0.6, fillcolor="#f59e0b", opacity=0.1, 
                  line_width=0, annotation_text="Fair Performance", 
                  annotation_position="top left")
    fig.add_hrect(y0=0.0, y1=0.4, fillcolor="#ef4444", opacity=0.1, 
                  line_width=0, annotation_text="Needs Improvement", 
                  annotation_position="top left")
    
    fig.update_layout(
        title=dict(
            text=f"Top {top_n} Plans - Performance Ranking",
            font=dict(size=16, weight='semibold', color='#1e293b'),
            x=0.5
        ),
        xaxis=dict(
            title=dict(text="Development Plans", 
                      font=dict(size=12, weight='medium', color='#334155')),
            tickfont=dict(size=10, color='#64748b'),
            tickangle=-45,
            showgrid=False
        ),
        yaxis=dict(
            title=dict(text="Average Performance Score", 
                      font=dict(size=12, weight='medium', color='#334155')),
            tickfont=dict(size=10, color='#64748b'),
            range=[0, 1.05],
            showgrid=True,
            gridcolor='#e2e8f0'
        ),
        height=400,
        paper_bgcolor='white',
        plot_bgcolor='white',
        font=dict(family="Inter, sans-serif"),
        margin=dict(l=60, r=40, t=60, b=100),
        showlegend=False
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