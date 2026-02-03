"""Filename rule helpers."""

from __future__ import annotations

from datetime import date

from papertrail.models import FilenameRule


def render_template(template: str, target_date: date) -> str:
    """Render a template with date tokens."""
    replacements = {
        "{YYYY}": target_date.strftime("%Y"),
        "{MM}": target_date.strftime("%m"),
        "{DD}": target_date.strftime("%d"),
        "{YYYYMMDD}": target_date.strftime("%Y%m%d"),
        "{DDMMYYYY}": target_date.strftime("%d%m%Y"),
        "{YYYY-MM-DD}": target_date.strftime("%Y-%m-%d"),
    }
    rendered = template
    for token, value in replacements.items():
        rendered = rendered.replace(token, value)
    return rendered


def select_rule(rules: list[FilenameRule], target_date: date) -> FilenameRule:
    """Select the first matching rule for a date."""
    for rule in rules:
        if rule.matches(target_date):
            return rule
    raise ValueError(f"No filename rule matched date {target_date.isoformat()}")
