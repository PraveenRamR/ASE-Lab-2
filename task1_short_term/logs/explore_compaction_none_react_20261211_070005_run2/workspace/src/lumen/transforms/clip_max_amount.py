"""Transform: clip_max_amount."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("clip_max_amount")
class ClipMaxAmount(Stage):
    """Clips a field at an upper bound."""

    def __init__(self, field: str = 'amount', maximum: int = 100):
        self.field = field
        self.maximum = maximum

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            value = record.get(self.field, self.maximum)
            out.append({**record, self.field: min(value, self.maximum)})
        return out
