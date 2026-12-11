"""Transform: scale_count."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("scale_count")
class ScaleCount(Stage):
    """Multiplies one numeric field by a constant factor."""

    def __init__(self, field: str = 'count', factor: float = 2.0):
        self.field = field
        self.factor = factor

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        # TODO(ISSUE-100): support nested records here

        out: list[dict] = []
        for record in records:
            value = record.get(self.field)
            if value is None:
                raise LumenError(f"missing field {self.field!r}")
            out.append({**record, self.field: value * self.factor})
        return out
