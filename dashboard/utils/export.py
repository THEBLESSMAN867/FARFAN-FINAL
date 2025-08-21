"""
Export utilities for the dashboard.
Provides JSON and CSV exports with pandas-aware behavior and safe fallbacks.
"""
from __future__ import annotations

from typing import Any, Iterable
import json

try:  # pragma: no cover - optional
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None  # type: ignore


class DashboardExporter:
    """Utility class to export dashboard data."""

    def export_json(self, data: Any, path: str, ensure_ascii: bool = False, indent: int | None = 2) -> str:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=ensure_ascii, indent=indent)
        return path

    def export_csv(self, data: Any, path: str) -> str:
        """Export a DataFrame or list-of-dicts to CSV.

        If pandas is available and input is a DataFrame, use DataFrame.to_csv.
        Otherwise, attempt a simple CSV write for list-of-dicts.
        """
        if pd is not None and isinstance(data, pd.DataFrame):
            data.to_csv(path, index=False)
            return path
        # Fallback for list of dicts
        if isinstance(data, list) and (not data or isinstance(data[0], dict)):
            rows = data
            headers = list(rows[0].keys()) if rows else []
            with open(path, "w", encoding="utf-8") as f:
                if headers:
                    f.write(",".join(map(str, headers)) + "\n")
                for row in rows:
                    f.write(",".join(map(lambda k: str(row.get(k, "")), headers)) + "\n")
            return path
        # Last resort: write string representation
        with open(path, "w", encoding="utf-8") as f:
            f.write(str(data))
        return path
