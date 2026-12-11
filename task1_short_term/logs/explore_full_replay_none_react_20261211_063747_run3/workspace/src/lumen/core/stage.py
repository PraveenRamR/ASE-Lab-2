"""Base class for all stages."""

from __future__ import annotations

from lumen.util.deprecation import deprecated


class Stage:
    """A pipeline stage transforms a list of records into a new list of records."""

    registry_name: str = ""

    def apply(self, records: list[dict]) -> list[dict]:
        """Transforms records. Subclasses must implement this."""
        raise NotImplementedError

    @deprecated(removed_in="3.0")
    def run_all(self, records: list[dict]) -> list[dict]:
        """Old name of apply(). Use apply() instead."""
        return self.apply(records)
