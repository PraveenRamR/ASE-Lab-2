"""Memory backends: what the agent keeps across tasks.

This is the seam for Task 2. The agent calls the backend at three moments:

    start_task(task)   -> text that is put into the context before the task starts (or None)
    observe(event)     -> after every step, if you want to collect candidates as you go
    finish_task(...)   -> after the task, this is where you usually decide what to write

The provided backend remembers nothing. Write your backends in your own module (e.g.
task2_long_term/memory.py), not in this file. Import from here, register your classes in MEMORIES,
and load your module with --extra-modules:

    from mini_agent.memory import MEMORIES, MemoryBackend
    ...
    MEMORIES["my_memory"] = MyMemory

    python -m mini_agent.runner sequence --memory my_memory --extra-modules task2_long_term/memory.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from common.llm_client import LLMClient


class MemoryBackend:
    """Interface for everything that survives a task."""

    name = "base"

    def __init__(self, store_dir: Path, llm: LLMClient | None = None, **options: Any) -> None:
        self.store_dir = Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.llm = llm
        self.options = options

    def start_task(self, task: dict) -> str | None:
        """Text injected into the context for this task, or None."""
        return None

    def observe(self, event: dict) -> None:
        """Called after every step with {"step", "tool", "arguments", "ok", "observation"}."""

    def finish_task(self, task: dict, transcript: list[dict], result: dict) -> None:
        """Called after a task finished, with everything that happened."""

    def dump(self) -> dict:
        """The full content of your store, for the submission and for your own analysis."""
        return {}

    def stats(self) -> dict:
        """Numbers for the results file, e.g. entries and tokens injected."""
        return {}


class NoMemory(MemoryBackend):
    """The baseline: every task starts from zero."""

    name = "none"


# The registry. Your module adds to it: MEMORIES["my_memory"] = MyMemory
MEMORIES: dict[str, type[MemoryBackend]] = {
    NoMemory.name: NoMemory,
}


def save_dump(backend: MemoryBackend, path: Path) -> None:
    """Writes the memory content next to the results (required for the submission)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(backend.dump(), indent=2, ensure_ascii=False, default=str), encoding="utf-8")
