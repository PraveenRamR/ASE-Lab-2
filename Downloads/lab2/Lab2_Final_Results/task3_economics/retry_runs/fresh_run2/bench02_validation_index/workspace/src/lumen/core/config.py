"""Access to project.toml.

Keys are addressed in dotted form: get_config().get("pipeline.batch_size").
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from lumen.core.errors import ConfigError

_CACHE: dict | None = None


def project_root() -> Path:
    """The repository root (the directory containing project.toml)."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "project.toml").is_file():
            return parent
    raise ConfigError("project.toml not found; run lumen from the repository root")


class Config:
    """Read-only view on the [lumen] section of project.toml."""

    def __init__(self, data: dict):
        self._data = data

    def get(self, key: str, default: Any = None) -> Any:
        """Returns a dotted key, e.g. 'io.csv_delimiter'."""
        node: Any = self._data
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node


def get_config() -> Config:
    """Loads project.toml once and caches it."""
    global _CACHE
    if _CACHE is None:
        with (project_root() / "project.toml").open("rb") as f:
            _CACHE = tomllib.load(f).get("lumen", {})
    return Config(_CACHE)
