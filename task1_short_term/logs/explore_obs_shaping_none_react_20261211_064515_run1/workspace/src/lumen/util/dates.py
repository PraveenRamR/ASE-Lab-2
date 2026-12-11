"""Date helpers."""

from __future__ import annotations

from datetime import date

from lumen.util.deprecation import deprecated


def parse_date(text: str) -> date:
    """Parses an ISO date (YYYY-MM-DD)."""
    return date.fromisoformat(text.strip())


@deprecated(removed_in="4.0")
def parse_loose(text: str) -> date:
    """Parses ISO or DD.MM.YYYY. Use parse_date() and normalise upstream instead."""
    text = text.strip()
    if "." in text:
        day, month, year = (int(part) for part in text.split("."))
        return date(year, month, day)
    return date.fromisoformat(text)
