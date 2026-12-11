"""Transform: to_text_amount."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage
from lumen.util.text import to_str


@register("to_text_amount")
class ToTextAmount(Stage):
    """Fills a missing field with a default value."""

    def __init__(self, field: str = 'amount'):
        self.field = field

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            out.append({**record, self.field: to_str(record.get(self.field))})
        return out
