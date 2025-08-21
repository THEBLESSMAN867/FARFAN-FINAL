"""
Data processing utilities for the dashboard.
Provides normalize_scores with pandas-aware implementation and safe fallbacks.
"""
from __future__ import annotations

from typing import Iterable, Dict, Any

try:  # pragma: no cover - optional
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None  # type: ignore


def normalize_scores(data: Any, columns: Iterable[str] | None = None, method: str = "minmax"):
    """Normalize score columns in a pandas DataFrame or list of dicts.

    - If pandas is available and input is a DataFrame, returns a new DataFrame with normalized columns.
    - If input is a list of dicts, returns a transformed list.
    - Unsupported types are returned unchanged.
    """
    if pd is not None and isinstance(data, pd.DataFrame):
        df = data.copy()
        cols = list(columns) if columns else [c for c in df.columns if df[c].dtype != object]
        for c in cols:
            try:
                s = df[c].astype(float)
                if method == "zscore":
                    mu = s.mean()
                    sigma = s.std() or 1.0
                    df[c] = (s - mu) / sigma
                else:  # minmax
                    min_v = s.min()
                    max_v = s.max()
                    rng = (max_v - min_v) or 1.0
                    df[c] = (s - min_v) / rng
            except Exception:
                continue
        return df
    # Handle list of dicts
    if isinstance(data, list) and (not data or isinstance(data[0], dict)):
        items = data
        if not items:
            return items
        keys = set()
        if columns:
            keys.update(columns)
        else:
            for row in items:
                for k, v in row.items():
                    if isinstance(v, (int, float)):
                        keys.add(k)
        mins: Dict[str, float] = {k: float('inf') for k in keys}
        maxs: Dict[str, float] = {k: float('-inf') for k in keys}
        for row in items:
            for k in keys:
                v = float(row.get(k, 0.0))
                mins[k] = min(mins[k], v)
                maxs[k] = max(maxs[k], v)
        rngs = {k: (maxs[k] - mins[k]) or 1.0 for k in keys}
        out = []
        for row in items:
            new = dict(row)
            for k in keys:
                v = float(row.get(k, 0.0))
                new[k] = (v - mins[k]) / rngs[k]
            out.append(new)
        return out
    return data
