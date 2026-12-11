"""Transform: clip_min_value."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("clip_min_value")
class ClipMinValue(Stage):
    """Clips a field at a lower bound."""

    def __init__(self, field: str = 'value', minimum: int = 0):
        self.field = field
        self.minimum = minimum

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            value = record.get(self.field, self.minimum)
            out.append({**record, self.field: max(value, self.minimum)})
        return out
