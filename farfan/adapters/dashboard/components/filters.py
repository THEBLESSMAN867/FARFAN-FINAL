"""
Dimensional filtering controls for the dashboard.
"""

from dash import dcc, html, callback, Input, Output, State, ALL, MATCH
import dash_bootstrap_components as dbc
from typing import Dict, List, Optional, Any
import pandas as pd


def create_filter_sidebar(filter_options: Dict[str, List[str]]) -> html.Div:
    """Create strategically styled sidebar with dimensional filters."""
    return html.Div([
        html.H5("Filters", className="section-title"),
        
        # Plan selection
        html.Div([
            html.Label("Plans", className="filter-label"),
            dcc.Dropdown(
                id="plan-filter",
                options=[],  # Will be populated by callback
                value=[],
                multi=True,
                placeholder="Select plans...",
                className="mb-3",
                style={"font-size": "var(--text-sm)"}
            )
        ]),
        
        # Criteria selection
        html.Div([
            html.Label("Evaluation Criteria", className="filter-label"),
            dcc.Dropdown(
                id="criteria-filter",
                options=[{"label": criterion, "value": criterion} 
                        for criterion in filter_options.get("criteria", [])],
                value=filter_options.get("criteria", []),
                multi=True,
                placeholder="Select criteria...",
                className="mb-3",
                style={"font-size": "var(--text-sm)"}
            )
        ]),
        
        # Category selection with semantic colors
        html.Div([
            html.Label("Categories", className="filter-label"),
            dcc.Dropdown(
                id="category-filter",
                options=[{"label": category, "value": category} 
                        for category in filter_options.get("categories", [])],
                value=filter_options.get("categories", []),
                multi=True,
                placeholder="Select categories...",
                className="mb-3",
                style={"font-size": "var(--text-sm)"}
            )
        ]),
        
        # Evidence type selection
        html.Div([
            html.Label("Evidence Types", className="form-label"),
            dcc.Dropdown(
                id="evidence-type-filter",
                options=[{"label": etype, "value": etype} 
                        for etype in filter_options.get("evidence_types", [])],
                value=filter_options.get("evidence_types", []),
                multi=True,
                placeholder="Select evidence types...",
                className="mb-3"
            )
        ]),
        
        # Source type selection
        html.Div([
            html.Label("Source Types", className="form-label"),
            dcc.Dropdown(
                id="source-type-filter",
                options=[{"label": stype, "value": stype} 
                        for stype in filter_options.get("source_types", [])],
                value=filter_options.get("source_types", []),
                multi=True,
                placeholder="Select source types...",
                className="mb-3"
            )
        ]),
        
        # Score range filters
        html.Div([
            html.Label("Score Range", className="form-label"),
            dcc.RangeSlider(
                id="score-range-filter",
                min=0,
                max=1,
                step=0.1,
                value=[0, 1],
                marks={i/10: f"{i/10:.1f}" for i in range(0, 11, 2)},
                className="mb-3"
            )
        ]),
        
        # Confidence range filters
        html.Div([
            html.Label("Confidence Range", className="form-label"),
            dcc.RangeSlider(
                id="confidence-range-filter",
                min=0,
                max=1,
                step=0.1,
                value=[0, 1],
                marks={i/10: f"{i/10:.1f}" for i in range(0, 11, 2)},
                className="mb-3"
            )
        ]),
        
        # Date range picker
        html.Div([
            html.Label("Date Range", className="form-label"),
            dcc.DatePickerRange(
                id="date-range-filter",
                start_date=None,
                end_date=None,
                display_format="YYYY-MM-DD",
                className="mb-3"
            )
        ]),
        
        # Action buttons
        html.Div([
            dbc.Button(
                "Apply Filters", 
                id="apply-filters-btn",
                color="primary", 
                className="me-2 mb-2",
                size="sm"
            ),
            dbc.Button(
                "Reset Filters", 
                id="reset-filters-btn",
                color="secondary", 
                className="mb-2",
                size="sm"
            )
        ])
    ], className="filter-sidebar p-3 border-end", style={"height": "100vh", "overflow-y": "auto"})


def create_filter_chips(active_filters: Dict[str, Any]) -> html.Div:
    """Create strategically styled filter chips with consistent coloring."""
    chips = []
    
    # Color mapping for different filter types
    filter_colors = {
        "plans": "badge-feedback",
        "criteria": "badge-positive", 
        "categories": "badge-neutral",
        "evidence_types": "badge-feedback",
        "source_types": "badge-positive"
    }
    
    for filter_type, values in active_filters.items():
        if values and len(values) > 0:
            chip_class = filter_colors.get(filter_type, "badge-feedback")
            
            if isinstance(values, list):
                for value in values:
                    chips.append(
                        html.Span([
                            f"{filter_type.replace('_', ' ').title()}: {value}",
                            html.Button("×", 
                                      id={"type": "remove-filter", "index": f"{filter_type}-{value}"},
                                      className="btn-close btn-close-white ms-1",
                                      style={"fontSize": "0.75em", "border": "none", "background": "transparent"})
                        ], 
                        className=f"badge {chip_class} me-1 mb-1",
                        id={"type": "filter-chip", "index": f"{filter_type}-{value}"},
                        style={"font-size": "var(--text-xs)", "padding": "0.375rem 0.75rem"})
                    )
            else:
                chips.append(
                    html.Span([
                        f"{filter_type.replace('_', ' ').title()}: {values}",
                        html.Button("×", 
                                  id={"type": "remove-filter", "index": f"{filter_type}-{values}"},
                                  className="btn-close btn-close-white ms-1",
                                  style={"fontSize": "0.75em", "border": "none", "background": "transparent"})
                    ], 
                    className=f"badge {chip_class} me-1 mb-1",
                    id={"type": "filter-chip", "index": f"{filter_type}-{values}"},
                    style={"font-size": "var(--text-xs)", "padding": "0.375rem 0.75rem"})
                )
    
    if not chips:
        return html.P("No active filters", 
                     className="content-text",
                     style={"color": "var(--neutral-500)", "font-size": "var(--text-sm)"})
    
    return html.Div([
        html.H6("Active Filters:", className="subsection-title"),
        html.Div(chips)
    ])


def create_quick_filters() -> html.Div:
    """Create quick filter buttons for common filter combinations."""
    return html.Div([
        html.H6("Quick Filters:", className="mb-2"),
        dbc.ButtonGroup([
            dbc.Button("Top Performers", id="quick-filter-top", color="outline-primary", size="sm"),
            dbc.Button("Recent Evidence", id="quick-filter-recent", color="outline-primary", size="sm"),
            dbc.Button("High Confidence", id="quick-filter-confidence", color="outline-primary", size="sm"),
            dbc.Button("All Data", id="quick-filter-all", color="outline-secondary", size="sm")
        ], className="mb-3")
    ])


def get_dimensional_filters_component(filter_options: Dict[str, List[str]]) -> html.Div:
    """Get the complete dimensional filters component."""
    return html.Div([
        # Quick filters at the top
        create_quick_filters(),
        
        # Active filter chips
        html.Div(id="filter-chips-container", className="mb-3"),
        
        # Collapsible advanced filters
        dbc.Collapse([
            create_filter_sidebar(filter_options)
        ], id="advanced-filters-collapse", is_open=False),
        
        # Toggle button for advanced filters
        dbc.Button([
            html.I(className="fas fa-filter me-2"),
            "Advanced Filters"
        ], 
        id="toggle-advanced-filters",
        color="outline-secondary",
        size="sm",
        className="mb-3")
    ])


def apply_filters_to_data(df: pd.DataFrame, filters: Dict[str, Any]) -> pd.DataFrame:
    """Apply active filters to a DataFrame."""
    filtered_df = df.copy()
    
    # Apply plan filters
    if filters.get("plans") and len(filters["plans"]) > 0:
        filtered_df = filtered_df[filtered_df["plan_id"].isin(filters["plans"])]
    
    # Apply criteria filters
    if filters.get("criteria") and len(filters["criteria"]) > 0:
        if "criterion" in filtered_df.columns:
            filtered_df = filtered_df[filtered_df["criterion"].isin(filters["criteria"])]
    
    # Apply category filters
    if filters.get("categories") and len(filters["categories"]) > 0:
        if "category" in filtered_df.columns:
            filtered_df = filtered_df[filtered_df["category"].isin(filters["categories"])]
    
    # Apply evidence type filters
    if filters.get("evidence_types") and len(filters["evidence_types"]) > 0:
        if "evidence_type" in filtered_df.columns:
            filtered_df = filtered_df[filtered_df["evidence_type"].isin(filters["evidence_types"])]
    
    # Apply source type filters
    if filters.get("source_types") and len(filters["source_types"]) > 0:
        if "source_type" in filtered_df.columns:
            filtered_df = filtered_df[filtered_df["source_type"].isin(filters["source_types"])]
    
    # Apply score range filters
    if filters.get("score_range") and len(filters["score_range"]) == 2:
        if "normalized_score" in filtered_df.columns:
            min_score, max_score = filters["score_range"]
            filtered_df = filtered_df[
                (filtered_df["normalized_score"] >= min_score) & 
                (filtered_df["normalized_score"] <= max_score)
            ]
    
    # Apply confidence range filters
    if filters.get("confidence_range") and len(filters["confidence_range"]) == 2:
        if "confidence_level" in filtered_df.columns:
            min_conf, max_conf = filters["confidence_range"]
            filtered_df = filtered_df[
                (filtered_df["confidence_level"] >= min_conf) & 
                (filtered_df["confidence_level"] <= max_conf)
            ]
    
    # Apply date range filters
    if filters.get("date_range") and len(filters["date_range"]) == 2:
        start_date, end_date = filters["date_range"]
        if start_date and end_date:
            date_columns = [col for col in filtered_df.columns if "date" in col.lower()]
            for date_col in date_columns:
                filtered_df[date_col] = pd.to_datetime(filtered_df[date_col])
                filtered_df = filtered_df[
                    (filtered_df[date_col] >= start_date) & 
                    (filtered_df[date_col] <= end_date)
                ]
    
    return filtered_df