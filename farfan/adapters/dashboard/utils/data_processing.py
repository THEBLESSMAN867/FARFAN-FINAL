"""
Data processing utilities for dashboard components.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import json
from datetime import datetime, timedelta


def normalize_scores(df: pd.DataFrame, score_column: str = "score", method: str = "min_max") -> pd.DataFrame:
    """
    Normalize scores using specified method.
    
    Args:
        df: DataFrame containing scores
        score_column: Column name containing scores to normalize
        method: Normalization method ('min_max', 'z_score', 'robust')
    
    Returns:
        DataFrame with added normalized_score column
    """
    df = df.copy()
    
    if method == "min_max":
        min_score = df[score_column].min()
        max_score = df[score_column].max()
        if max_score != min_score:
            df["normalized_score"] = (df[score_column] - min_score) / (max_score - min_score)
        else:
            df["normalized_score"] = 1.0
    
    elif method == "z_score":
        mean_score = df[score_column].mean()
        std_score = df[score_column].std()
        if std_score != 0:
            df["normalized_score"] = (df[score_column] - mean_score) / std_score
            # Convert to 0-1 range using sigmoid
            df["normalized_score"] = 1 / (1 + np.exp(-df["normalized_score"]))
        else:
            df["normalized_score"] = 0.5
    
    elif method == "robust":
        median_score = df[score_column].median()
        iqr = df[score_column].quantile(0.75) - df[score_column].quantile(0.25)
        if iqr != 0:
            df["normalized_score"] = (df[score_column] - median_score) / iqr
            # Convert to 0-1 range
            df["normalized_score"] = df["normalized_score"].apply(lambda x: max(0, min(1, (x + 3) / 6)))
        else:
            df["normalized_score"] = 0.5
    
    return df


def calculate_composite_scores(df: pd.DataFrame, weights: Optional[Dict[str, float]] = None) -> pd.DataFrame:
    """
    Calculate composite scores based on weighted criteria.
    
    Args:
        df: DataFrame with plan_id, criterion, and normalized_score columns
        weights: Dictionary mapping criterion names to weights
    
    Returns:
        DataFrame with composite scores per plan
    """
    if weights is None:
        # Equal weights if not specified
        criteria = df["criterion"].unique()
        weights = {criterion: 1.0 / len(criteria) for criterion in criteria}
    
    # Ensure weights sum to 1
    total_weight = sum(weights.values())
    if total_weight != 1.0:
        weights = {k: v / total_weight for k, v in weights.items()}
    
    composite_scores = []
    
    for plan_id in df["plan_id"].unique():
        plan_data = df[df["plan_id"] == plan_id]
        
        weighted_score = 0
        total_weight_used = 0
        
        for _, row in plan_data.iterrows():
            criterion = row["criterion"]
            score = row["normalized_score"]
            weight = weights.get(criterion, 0)
            
            weighted_score += score * weight
            total_weight_used += weight
        
        # Normalize by actual weights used (in case some criteria are missing)
        if total_weight_used > 0:
            composite_score = weighted_score / total_weight_used
        else:
            composite_score = 0
        
        composite_scores.append({
            "plan_id": plan_id,
            "composite_score": composite_score,
            "criteria_count": len(plan_data),
            "total_weight_used": total_weight_used
        })
    
    return pd.DataFrame(composite_scores)


def calculate_evidence_quality_score(confidence: float, relevance: float, 
                                   method: str = "weighted_average") -> float:
    """
    Calculate composite evidence quality score.
    
    Args:
        confidence: Confidence level (0-1)
        relevance: Relevance score (0-1)
        method: Calculation method ('weighted_average', 'harmonic_mean', 'geometric_mean')
    
    Returns:
        Quality score (0-1)
    """
    if method == "weighted_average":
        # Give slightly more weight to relevance
        return 0.4 * confidence + 0.6 * relevance
    
    elif method == "harmonic_mean":
        if confidence == 0 or relevance == 0:
            return 0
        return 2 * (confidence * relevance) / (confidence + relevance)
    
    elif method == "geometric_mean":
        return np.sqrt(confidence * relevance)
    
    else:
        return (confidence + relevance) / 2


def detect_outliers(df: pd.DataFrame, column: str, method: str = "iqr") -> pd.DataFrame:
    """
    Detect outliers in a dataset.
    
    Args:
        df: DataFrame to analyze
        column: Column to check for outliers
        method: Method to use ('iqr', 'z_score', 'modified_z_score')
    
    Returns:
        DataFrame with is_outlier boolean column added
    """
    df = df.copy()
    
    if method == "iqr":
        Q1 = df[column].quantile(0.25)
        Q3 = df[column].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        df["is_outlier"] = (df[column] < lower_bound) | (df[column] > upper_bound)
    
    elif method == "z_score":
        mean = df[column].mean()
        std = df[column].std()
        threshold = 3
        df["is_outlier"] = np.abs((df[column] - mean) / std) > threshold
    
    elif method == "modified_z_score":
        median = df[column].median()
        mad = np.median(np.abs(df[column] - median))
        threshold = 3.5
        modified_z_scores = 0.6745 * (df[column] - median) / mad
        df["is_outlier"] = np.abs(modified_z_scores) > threshold
    
    return df


def create_ranking(df: pd.DataFrame, score_column: str = "composite_score", 
                  ascending: bool = False) -> pd.DataFrame:
    """
    Create rankings based on scores with tie handling.
    
    Args:
        df: DataFrame with scores
        score_column: Column to rank by
        ascending: Whether to rank in ascending order
    
    Returns:
        DataFrame with rank column added
    """
    df = df.copy()
    df["rank"] = df[score_column].rank(method="min", ascending=ascending).astype(int)
    return df.sort_values("rank")


def calculate_sensitivity_analysis(base_df: pd.DataFrame, weights_variations: List[Dict[str, float]]) -> pd.DataFrame:
    """
    Perform sensitivity analysis by varying weights.
    
    Args:
        base_df: Base DataFrame with scores
        weights_variations: List of weight dictionaries to test
    
    Returns:
        DataFrame with sensitivity analysis results
    """
    sensitivity_results = []
    
    base_composite = calculate_composite_scores(base_df)
    base_ranking = create_ranking(base_composite, "composite_score")
    
    for i, weights in enumerate(weights_variations):
        variant_composite = calculate_composite_scores(base_df, weights)
        variant_ranking = create_ranking(variant_composite, "composite_score")
        
        # Calculate rank changes
        merged = base_ranking.merge(variant_ranking, on="plan_id", suffixes=("_base", "_variant"))
        merged["rank_change"] = merged["rank_variant"] - merged["rank_base"]
        merged["score_change"] = merged["composite_score_variant"] - merged["composite_score_base"]
        
        for _, row in merged.iterrows():
            sensitivity_results.append({
                "variation_id": i,
                "weights": json.dumps(weights),
                "plan_id": row["plan_id"],
                "base_rank": row["rank_base"],
                "variant_rank": row["rank_variant"],
                "rank_change": row["rank_change"],
                "base_score": row["composite_score_base"],
                "variant_score": row["composite_score_variant"],
                "score_change": row["score_change"]
            })
    
    return pd.DataFrame(sensitivity_results)


def generate_summary_statistics(df: pd.DataFrame, group_by: Optional[str] = None) -> Dict[str, Any]:
    """
    Generate summary statistics for dashboard display.
    
    Args:
        df: DataFrame to summarize
        group_by: Optional column to group by
    
    Returns:
        Dictionary with summary statistics
    """
    stats = {}
    
    if group_by and group_by in df.columns:
        # Grouped statistics
        grouped = df.groupby(group_by)
        
        for name, group in grouped:
            group_stats = {}
            
            # Numeric columns statistics
            numeric_columns = group.select_dtypes(include=[np.number]).columns
            for col in numeric_columns:
                group_stats[f"{col}_mean"] = group[col].mean()
                group_stats[f"{col}_std"] = group[col].std()
                group_stats[f"{col}_min"] = group[col].min()
                group_stats[f"{col}_max"] = group[col].max()
                group_stats[f"{col}_count"] = group[col].count()
            
            stats[str(name)] = group_stats
    
    else:
        # Overall statistics
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        for col in numeric_columns:
            stats[f"{col}_mean"] = df[col].mean()
            stats[f"{col}_std"] = df[col].std()
            stats[f"{col}_min"] = df[col].min()
            stats[f"{col}_max"] = df[col].max()
            stats[f"{col}_count"] = df[col].count()
        
        # Add categorical column counts
        categorical_columns = df.select_dtypes(include=["object"]).columns
        for col in categorical_columns:
            stats[f"{col}_unique_count"] = df[col].nunique()
            stats[f"{col}_most_common"] = df[col].mode().iloc[0] if len(df[col].mode()) > 0 else None
    
    return stats


def filter_data_by_date_range(df: pd.DataFrame, date_column: str, 
                             start_date: Optional[datetime] = None, 
                             end_date: Optional[datetime] = None) -> pd.DataFrame:
    """
    Filter DataFrame by date range.
    
    Args:
        df: DataFrame to filter
        date_column: Column containing dates
        start_date: Start date for filtering
        end_date: End date for filtering
    
    Returns:
        Filtered DataFrame
    """
    df = df.copy()
    df[date_column] = pd.to_datetime(df[date_column])
    
    if start_date:
        df = df[df[date_column] >= start_date]
    
    if end_date:
        df = df[df[date_column] <= end_date]
    
    return df


def create_time_series_aggregation(df: pd.DataFrame, date_column: str, 
                                 value_column: str, freq: str = "D") -> pd.DataFrame:
    """
    Create time series aggregation for trend analysis.
    
    Args:
        df: DataFrame with time series data
        date_column: Column containing dates
        value_column: Column to aggregate
        freq: Frequency for aggregation ('D', 'W', 'M', 'Y')
    
    Returns:
        Aggregated DataFrame
    """
    df = df.copy()
    df[date_column] = pd.to_datetime(df[date_column])
    
    # Set date as index for resampling
    df.set_index(date_column, inplace=True)
    
    # Resample and aggregate
    aggregated = df.resample(freq).agg({
        value_column: ["mean", "sum", "count", "std"]
    }).fillna(0)
    
    # Flatten column names
    aggregated.columns = ["_".join(col) for col in aggregated.columns]
    
    return aggregated.reset_index()