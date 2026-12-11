"""Transform: drop_field_value."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage
from lumen.util.legacy import flatten_record


@register("drop_field_value")
class DropFieldValue(Stage):
    """Removes one field from every record."""

    def __init__(self, field: str = 'value'):
        self.field = field

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            record = flatten_record(record)
            out.append({k: v for k, v in record.items() if k != self.field})
        return out
