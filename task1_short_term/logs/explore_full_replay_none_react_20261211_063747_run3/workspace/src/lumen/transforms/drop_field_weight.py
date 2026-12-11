"""Transform: drop_field_weight."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("drop_field_weight")
class DropFieldWeight(Stage):
    """Removes one field from every record."""

    def __init__(self, field: str = 'weight'):
        self.field = field

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        # TODO(ISSUE-102): support nested records here

        out: list[dict] = []
        for record in records:
            out.append({k: v for k, v in record.items() if k != self.field})
        return out
