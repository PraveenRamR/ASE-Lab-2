"""Transform: rename_amount."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("rename_amount")
class RenameAmount(Stage):
    """Renames one field."""

    def __init__(self, field: str = 'amount', target: str = 'renamed'):
        self.field = field
        self.target = target

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        # TODO(ISSUE-103): support nested records here

        out: list[dict] = []
        for record in records:
            copy = dict(record)
            if self.field in copy:
                copy[self.target] = copy.pop(self.field)
            out.append(copy)
        return out
