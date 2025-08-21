"""
Dashboard data layer public API.
"""
from __future__ import annotations

from .connection import DatabaseConnection  # noqa: F401

__all__ = ["DatabaseConnection"]
