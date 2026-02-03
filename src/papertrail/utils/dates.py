"""Date parsing helpers."""

from __future__ import annotations

from datetime import date


def parse_iso_date(value: str) -> date:
    """Parse ISO8601 date (YYYY-MM-DD)."""
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"Invalid date '{value}'. Use YYYY-MM-DD format.") from exc
