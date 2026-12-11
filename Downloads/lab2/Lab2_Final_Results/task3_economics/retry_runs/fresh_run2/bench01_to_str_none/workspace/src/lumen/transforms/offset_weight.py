"""Transform: offset_weight."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage
from lumen.util.legacy import flatten_record


@register("offset_weight")
class OffsetWeight(Stage):
    """Adds a constant offset to one numeric field."""

    def __init__(self, field: str = 'weight', delta: int = 5):
        self.field = field
        self.delta = delta

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            record = flatten_record(record)
            value = record.get(self.field, 0)
            out.append({**record, self.field: value + self.delta})
        return out
