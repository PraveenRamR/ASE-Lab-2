"""Transform: offset_count."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("offset_count")
class OffsetCount(Stage):
    """Adds a constant offset to one numeric field."""

    def __init__(self, field: str = 'count', delta: int = 5):
        self.field = field
        self.delta = delta

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            value = record.get(self.field, 0)
            out.append({**record, self.field: value + self.delta})
        return out
