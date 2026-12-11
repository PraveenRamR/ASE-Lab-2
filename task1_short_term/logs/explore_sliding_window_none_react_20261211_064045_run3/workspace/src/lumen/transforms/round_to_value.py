"""Transform: round_to_value."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("round_to_value")
class RoundToValue(Stage):
    """Rounds a numeric field to a number of digits."""

    def __init__(self, field: str = 'value', digits: int = 1):
        self.field = field
        self.digits = digits

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        # TODO(ISSUE-108): support nested records here

        out: list[dict] = []
        for record in records:
            value = record.get(self.field, 0)
            out.append({**record, self.field: round(value, self.digits)})
        return out
