"""Transform: clip_min_amount."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage
from lumen.util.legacy import flatten_record


@register("clip_min_amount")
class ClipMinAmount(Stage):
    """Rounds a numeric field to a number of digits."""

    def __init__(self, field: str = 'amount', minimum: int = 0):
        self.field = field
        self.minimum = minimum

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            record = flatten_record(record)
            value = record.get(self.field, self.minimum)
            out.append({**record, self.field: max(value, self.minimum)})
        return out
