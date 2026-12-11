"""Transform: rename_count."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("rename_alt_count")
class RenameCount(Stage):
    """Renames one field."""

    def __init__(self, field: str = 'count', target: str = 'renamed'):
        self.field = field
        self.target = target

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        out: list[dict] = []
        for record in records:
            copy = dict(record)
            if self.field in copy:
                copy[self.target] = copy.pop(self.field)
            out.append(copy)
        return out
