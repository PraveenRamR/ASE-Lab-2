"""Preparing workspaces and checking results, per suite.

You don't need to change anything here, but reading it tells you exactly what counts as success.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ENV = Path(__file__).resolve().parent.parent / "environment"
LUMEN = ENV / "lumen"
SUITES = ENV / "suites"
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache")


def load_tasks(suite: str) -> list[dict]:
    return json.loads((SUITES / suite / "tasks.json").read_text(encoding="utf-8"))


def fresh_workspace(target: Path) -> Path:
    """A clean copy of lumen."""
    if target.exists():
        shutil.rmtree(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(LUMEN, target, ignore=IGNORE)
    return target


def snapshot_workspace(workspace: Path) -> dict[str, tuple[bytes, int]]:
    """Content and file mode of every file, e.g. before an attempt (retries, cascades, Reflexion)."""
    return {path.relative_to(workspace).as_posix(): (path.read_bytes(), path.stat().st_mode)
            for path in workspace.rglob("*") if path.is_file() and "__pycache__" not in path.parts}


def restore_workspace(workspace: Path, snapshot: dict[str, tuple[bytes, int]]) -> None:
    """Puts the workspace back into the snapshot state. Keeps file modes: the project has a test that
    checks that run_checks.sh is executable, and a plain write_bytes() would drop that bit."""
    for path in sorted(workspace.rglob("*"), reverse=True):
        if path.is_file() or path.is_symlink():
            path.unlink()
        elif path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    for relative, (content, mode) in snapshot.items():
        path = workspace / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        path.chmod(mode)


def apply_bug(workspace: Path, bug: dict | list[dict]) -> None:
    """Seeds a bug: one replacement, or a list of replacements applied in order."""
    for edit in bug if isinstance(bug, list) else [bug]:
        path = workspace / edit["file"]
        text = path.read_text(encoding="utf-8")
        if text.count(edit["old"]) != 1:
            raise RuntimeError(f"cannot apply bug to {edit['file']}")
        path.write_text(text.replace(edit["old"], edit["new"]), encoding="utf-8")


def apply_change(workspace: Path) -> None:
    """The project change of the sequence suite (new check runner)."""
    subprocess.run([sys.executable, str(ENV / "apply_change.py"), str(workspace)], check=True,
                   capture_output=True, text=True)


def _pytest(workspace: Path, target: str | None = None, timeout: int = 300) -> tuple[bool, str]:
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-m", "not slow"]
    if target:
        command.append(target)
    result = subprocess.run(command, cwd=workspace, capture_output=True, text=True, timeout=timeout)
    return result.returncode == 0, result.stdout[-1500:]


def _lint(workspace: Path) -> tuple[bool, str]:
    result = subprocess.run([sys.executable, "tools/lint.py", "src"], cwd=workspace, capture_output=True,
                            text=True, timeout=120)
    return result.returncode == 0, result.stdout[-500:]


def _run_hidden(workspace: Path, suite: str, task_id: str) -> tuple[bool, str]:
    hidden = SUITES / suite / "hidden" / f"test_{task_id}.py"
    target_dir = workspace / "tests" / "hidden"
    target_dir.mkdir(parents=True, exist_ok=True)
    copied = target_dir / hidden.name
    shutil.copy2(hidden, copied)
    try:
        return _pytest(workspace, f"tests/hidden/{hidden.name}")
    finally:
        shutil.rmtree(target_dir, ignore_errors=True)


# ---------------------------------------------------------------- explore

def _normalise(values) -> set[str]:
    if isinstance(values, str):
        values = [part.strip() for part in values.replace("\n", ",").split(",")]
    if not isinstance(values, list):
        return set()
    return {str(v).strip().strip("`'\"").lower() for v in values if str(v).strip()}


def check_explore(task_id: str, submitted) -> dict:
    expected = _normalise(json.loads((SUITES / "explore" / "answers.json").read_text())[task_id])
    got = _normalise(submitted)
    hits = len(expected & got)
    precision = hits / len(got) if got else 0.0
    recall = hits / len(expected) if expected else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"success": got == expected, "precision": round(precision, 3), "recall": round(recall, 3),
            "f1": round(f1, 3), "expected_count": len(expected), "submitted_count": len(got),
            "missing": sorted(expected - got)[:10], "extra": sorted(got - expected)[:10]}


# --------------------------------------------------------------- sequence

def check_sequence(task: dict, workspace: Path) -> dict:
    hidden_ok, hidden_output = _run_hidden(workspace, "sequence", task["id"])
    tests_ok, tests_output = _pytest(workspace)
    lint_ok, lint_output = _lint(workspace)
    return {"success": bool(hidden_ok and tests_ok and lint_ok), "hidden_ok": hidden_ok,
            "project_tests_ok": tests_ok, "lint_ok": lint_ok,
            "detail": (hidden_output if not hidden_ok else tests_output if not tests_ok else lint_output)[-600:]}


# ------------------------------------------------------------------ bench

def check_bench(task: dict, workspace: Path) -> dict:
    hidden_ok, hidden_output = _run_hidden(workspace, "bench", task["id"])
    tests_ok, tests_output = _pytest(workspace)
    return {"success": bool(hidden_ok and tests_ok), "hidden_ok": hidden_ok, "project_tests_ok": tests_ok,
            "detail": (hidden_output if not hidden_ok else tests_output)[-600:]}


def bench_prompt(task: dict) -> str:
    """What the agent is told about a bench task (the seeded bug is never revealed)."""
    hints = {
        "failing-test": "Some tests of the repository fail.",
        "issue-only": "The repository's own tests all pass; only the report above describes the problem.",
        "misleading": "Some tests of the repository fail, but the failure may not be where the cause is.",
    }
    return (f"Bug report: {task['title']}\n\n{task['issue']}\n\n{hints[task['feedback']]}\n\n"
            "Find the cause, fix it in src/, and make sure the project's checks pass. "
            "Do not change tests.")
