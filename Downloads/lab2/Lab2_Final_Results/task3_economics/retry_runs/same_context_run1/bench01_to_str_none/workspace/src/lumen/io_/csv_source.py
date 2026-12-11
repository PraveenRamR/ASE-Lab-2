"""Reads records from CSV files."""

from __future__ import annotations

import csv
from pathlib import Path

from lumen.core.config import get_config


class CsvSource:
    """Reads a CSV file into a list of records."""

    def __init__(self, path: str | Path, delimiter: str | None = None):
        self.path = Path(path)
        self.delimiter = delimiter or get_config().get("io.csv_delimiter", ";")

    def read(self) -> list[dict]:
        """Returns all rows as dictionaries."""
        encoding = get_config().get("io.encoding", "utf-8")
        with self.path.open(encoding=encoding, newline="") as handle:
            return list(csv.DictReader(handle, delimiter=self.delimiter))
