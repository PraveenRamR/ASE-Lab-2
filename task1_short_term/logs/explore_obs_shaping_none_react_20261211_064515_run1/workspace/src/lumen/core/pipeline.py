"""The pipeline: a sequence of stages applied to records."""

from __future__ import annotations

from lumen.core.errors import LumenError
from lumen.core.registry import get_stage
from lumen.core.config import get_config


class Pipeline:
    """Applies a list of stages to a list of records."""

    def __init__(self, stages: list | None = None, fail_fast: bool | None = None):
        config = get_config()
        self.stages = stages if stages is not None else [
            get_stage(name)() for name in config.get("pipeline.default_stages", [])
        ]
        self.fail_fast = config.get("pipeline.fail_fast", True) if fail_fast is None else fail_fast
        self.batch_size = config.get("pipeline.batch_size", 500)
        self.errors: list[str] = []

    def run(self, records: list[dict]) -> list[dict]:
        """Runs all stages in order."""
        current = list(records)
        for stage in self.stages:
            try:
                current = stage.apply(current)
            except LumenError as exc:
                if self.fail_fast:
                    raise
                self.errors.append(f"{type(stage).__name__}: {exc}")
        return current
