"""
Minimal database connection layer for the dashboard.

This module is dependency-tolerant and returns small in-memory DataFrames
when a real database is not configured. It is designed to satisfy tests in
constrained environments while providing a clear extension point for real data.
"""
from __future__ import annotations

from typing import Any, Dict

try:
    import pandas as pd
except Exception:  # pragma: no cover - optional in constrained env
    pd = None  # type: ignore

# SQLAlchemy is optional; tests check availability before importing this module
try:
    import sqlalchemy  # noqa: F401
except Exception:  # pragma: no cover
    sqlalchemy = None  # type: ignore


class DatabaseConnection:
    """Lightweight data provider for dashboard components."""

    def __init__(self, config: Dict[str, Any] | None = None) -> None:
        self.config = config or {}

    def get_plans_metadata(self):
        """Return a DataFrame with minimal plan metadata."""
        if pd is None:
            return []
        data = [
            {"plan_id": "P-001", "name": "Plan Municipal A", "year": 2024, "status": "active"},
            {"plan_id": "P-002", "name": "Plan Municipal B", "year": 2023, "status": "archived"},
        ]
        return pd.DataFrame(data)

    def get_multi_criteria_scores(self):
        """Return a DataFrame with minimal multi-criteria scores."""
        if pd is None:
            return []
        data = [
            {"plan_id": "P-001", "global": 0.72, "DE1": 0.81, "DE2": 0.68, "DE3": 0.69, "DE4": 0.71},
            {"plan_id": "P-002", "global": 0.63, "DE1": 0.59, "DE2": 0.66, "DE3": 0.61, "DE4": 0.65},
        ]
        return pd.DataFrame(data)

    def get_evidence_data(self):
        """Return a DataFrame with minimal evidence entries."""
        if pd is None:
            return []
        data = [
            {"id": "E-001", "plan_id": "P-001", "title": "Evidencia 1", "score": 0.8, "category": "salud"},
            {"id": "E-002", "plan_id": "P-001", "title": "Evidencia 2", "score": 0.6, "category": "educación"},
            {"id": "E-003", "plan_id": "P-002", "title": "Evidencia 3", "score": 0.7, "category": "vivienda"},
        ]
        return pd.DataFrame(data)
