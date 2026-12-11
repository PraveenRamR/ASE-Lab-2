"""Transform: default_fill_amount."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("default_fill_amount")
class DefaultFillAmount(Stage):
    """Fills a missing field with a default value."""

    def __init__(self, field: str = 'amount', default: int = 0):
        self.field = field
        self.default = default

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            copy = dict(record)
            copy.setdefault(self.field, self.default)
            out.append(copy)
        return out
