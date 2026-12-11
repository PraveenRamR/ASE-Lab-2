"""Reads records from JSON files."""

from __future__ import annotations

import json
from pathlib import Path

from lumen.core.config import get_config


class JsonSource:
    """Reads a JSON array of objects."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def read(self) -> list[dict]:
        """Returns the records of the file."""
        encoding = get_config().get("io.encoding", "utf-8")
        return json.loads(self.path.read_text(encoding=encoding))
