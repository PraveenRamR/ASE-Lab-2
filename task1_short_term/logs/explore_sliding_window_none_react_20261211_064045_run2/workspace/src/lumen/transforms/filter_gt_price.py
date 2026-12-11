"""Transform: filter_gt_price."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import register
from lumen.core.stage import Stage


@register("filter_gt_price")
class FilterGtPrice(Stage):
    """Keeps only records whose field is greater than a threshold."""

    def __init__(self, field: str = 'price', threshold: int = 10):
        self.field = field
        self.threshold = threshold

    def apply(self, records: list[dict]) -> list[dict]:
        """Applies the transform to every record."""
        # TODO(ISSUE-113): support nested records here

        out: list[dict] = []
        for record in records:
            if record.get(self.field, 0) > self.threshold:
                out.append(dict(record))
        return out
