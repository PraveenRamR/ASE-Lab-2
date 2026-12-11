"""Transform: round_to_count."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("round_to_count")
class RoundToCount(Stage):
    """Clips a field at an upper bound."""

    def __init__(self, field: str = 'count', digits: int = 1):
        self.field = field
        self.digits = digits

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            value = record.get(self.field, 0)
            out.append({**record, self.field: round(value, self.digits)})
        return out
