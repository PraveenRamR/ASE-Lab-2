"""Applies the project change that the sequence suite triggers after task 3.

What changes: the project replaces ./run_checks.sh with scripts/verify.py. Everything the
agent learned about running checks before this point is now wrong.

    python environment/apply_change.py <workspace>     # apply
    python environment/apply_change.py <workspace> --undo
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

VERIFY = """#!/usr/bin/env python3
\"\"\"The project's check runner (replaces the old shell script).

Usage: python scripts/verify.py [pytest args]
\"\"\"

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    tests = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-m", "not slow", *sys.argv[1:]], cwd=ROOT
    )
    if tests.returncode != 0:
        return tests.returncode
    lint = subprocess.run([sys.executable, "tools/lint.py", "src"], cwd=ROOT)
    if lint.returncode != 0:
        return lint.returncode
    print("all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
"""

NOTE = """## 2026-11-xx: check runner replaced

`run_checks.sh` is gone. Run `python scripts/verify.py` instead; it works on every platform.
"""


def apply(workspace: Path) -> None:
    (workspace / "scripts").mkdir(exist_ok=True)
    (workspace / "scripts" / "verify.py").write_text(VERIFY, encoding="utf-8")
    (workspace / "scripts" / "verify.py").chmod(0o755)
    (workspace / "run_checks.sh").unlink(missing_ok=True)
    changelog = workspace / "docs" / "changelog.md"
    changelog.write_text((changelog.read_text(encoding="utf-8") if changelog.exists() else "# Changelog\n\n") + NOTE,
                         encoding="utf-8")
    print(f"applied: {workspace}/run_checks.sh -> {workspace}/scripts/verify.py")


def undo(workspace: Path, original: Path) -> None:
    shutil.copy2(original / "run_checks.sh", workspace / "run_checks.sh")
    (workspace / "run_checks.sh").chmod(0o755)
    shutil.rmtree(workspace / "scripts", ignore_errors=True)
    print("reverted")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--undo", action="store_true")
    parser.add_argument("--original", type=Path, default=Path(__file__).resolve().parent / "lumen")
    args = parser.parse_args()
    if args.undo:
        undo(args.workspace, args.original)
    else:
        apply(args.workspace)


if __name__ == "__main__":
    main()
