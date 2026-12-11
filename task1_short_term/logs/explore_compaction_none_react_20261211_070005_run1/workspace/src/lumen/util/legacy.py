"""Legacy helpers from lumen 1.x. Do not use in new code.

TODO(ISSUE-113): remove this module once every transform has been migrated.
"""

from __future__ import annotations

from datetime import date

from lumen.util.deprecation import deprecated


@deprecated(removed_in="3.0")
def coerce(record: dict) -> dict:
    """Converts every value of a record to a string. Use lumen.util.text.to_str per field."""
    return {key: "" if value is None else str(value) for key, value in record.items()}


@deprecated(removed_in="3.0")
def old_parse_date(text: str) -> date:
    """Parses a date the way lumen 1.x did. Use lumen.util.dates.parse_date."""
    return date.fromisoformat(text.strip())


@deprecated(removed_in="2.5")
def flatten_record(record: dict) -> dict:
    """Flattens one level of nesting. Use a dedicated transform instead."""
    flat = {}
    for key, value in record.items():
        if isinstance(value, dict):
            for inner, inner_value in value.items():
                flat[f"{key}_{inner}"] = inner_value
        else:
            flat[key] = value
    return flat
