"""Text helpers."""

from __future__ import annotations

from lumen.util.deprecation import deprecated


def to_str(value) -> str:
    """Converts any value to text; None becomes an empty string."""
    if value is None:
        return ''
    return str(value)


def slugify(value: str) -> str:
    """Lowercases and replaces spaces with dashes."""
    return "-".join(to_str(value).lower().split())


@deprecated(removed_in="2.5")
def squeeze(value: str) -> str:
    """Collapses whitespace. Use ' '.join(value.split()) instead."""
    return " ".join(to_str(value).split())
