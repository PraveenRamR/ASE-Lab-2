"""Transform: tag_amount."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("tag_amount")
class TagAmount(Stage):
    """Adds a constant tag field to every record."""

    def __init__(self, tag_name: str = 'tag', tag_value: str = 'lumen'):
        self.tag_name = tag_name
        self.tag_value = tag_value

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        # TODO(ISSUE-101): support nested records here

        out: list[dict] = []
        for record in records:
            out.append({**record, self.tag_name: self.tag_value})
        return out
