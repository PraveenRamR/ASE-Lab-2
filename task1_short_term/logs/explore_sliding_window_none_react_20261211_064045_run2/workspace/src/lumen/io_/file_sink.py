"""Writes records to disk."""

from __future__ import annotations

import json
from pathlib import Path


class FileSink:
    """Writes records as JSON."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def write(self, records: list[dict]) -> int:
        """Writes records and returns how many were written."""
        self.path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        return len(records)
