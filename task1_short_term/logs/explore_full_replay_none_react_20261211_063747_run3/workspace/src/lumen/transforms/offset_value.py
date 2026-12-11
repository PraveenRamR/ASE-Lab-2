"""Transform: offset_value."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("offset_value")
class OffsetValue(Stage):
    """Adds a constant offset to one numeric field."""

    def __init__(self, field: str = 'value', delta: int = 5):
        self.field = field
        self.delta = delta

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            value = record.get(self.field, 0)
            out.append({**record, self.field: value + self.delta})
        return out
