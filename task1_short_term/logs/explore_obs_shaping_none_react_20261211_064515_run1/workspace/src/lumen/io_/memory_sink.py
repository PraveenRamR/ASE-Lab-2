"""Collects records in memory (used by tests)."""

from __future__ import annotations


class MemorySink:
    """Keeps everything it is given."""

    def __init__(self):
        self.records: list[dict] = []

    def write(self, records: list[dict]) -> int:
        """Stores records and returns how many were stored."""
        self.records.extend(records)
        return len(records)
