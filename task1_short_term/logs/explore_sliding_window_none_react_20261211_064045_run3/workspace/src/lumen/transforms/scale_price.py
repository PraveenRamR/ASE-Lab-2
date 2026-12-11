"""Transform: scale_price."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage
from lumen.util.legacy import flatten_record


@register("scale_price")
class ScalePrice(Stage):
    """Multiplies one numeric field by a constant factor."""

    def __init__(self, field: str = 'price', factor: float = 2.0):
        self.field = field
        self.factor = factor

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            record = flatten_record(record)
            value = record.get(self.field)
            if value is None:
                raise LumenError(f"missing field {self.field!r}")
            out.append({**record, self.field: value * self.factor})
        return out
