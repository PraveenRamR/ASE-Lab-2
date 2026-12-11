"""Transform: filter_eq_price."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("filter_alt_price")
class FilterEqPrice(Stage):
    """Keeps only records whose field equals an expected value."""

    def __init__(self, field: str = 'price', expected: int = 1):
        self.field = field
        self.expected = expected

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            if record.get(self.field) == self.expected:
                out.append(dict(record))
        return out
