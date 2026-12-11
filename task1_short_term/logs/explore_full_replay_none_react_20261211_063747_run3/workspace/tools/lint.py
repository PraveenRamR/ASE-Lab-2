"""The project's custom lint. Rules come from project.toml, section [lumen.lint]."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from lumen.core.config import get_config  # noqa: E402

PUBLIC_DEF = re.compile(r"^\s*(?:class|def)\s+([A-Za-z_][A-Za-z0-9_]*)")


def check_file(path: Path, forbid_print: bool, require_docstrings: bool, max_line: int) -> list[str]:
    problems = []
    lines = path.read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, start=1):
        if forbid_print and re.search(r"\bprint\s*\(", line):
            problems.append(f"{path}:{number}: print() is not allowed in src/")
        if len(line) > max_line:
            problems.append(f"{path}:{number}: line longer than {max_line} characters")
        match = PUBLIC_DEF.match(line)
        if require_docstrings and match and not match.group(1).startswith("_"):
            following = [l for l in lines[number : number + 3] if l.strip()]
            first = following[0].lstrip()[:1] if following else ''
            if first not in (chr(34), chr(39)):
                problems.append(f"{path}:{number}: {match.group(1)} needs a docstring")
    return problems


def main() -> int:
    config = get_config()
    forbid_print = config.get("lint.forbid_print", True)
    require_docstrings = config.get("lint.require_docstrings", True)
    max_line = config.get("lint.max_line_length", 120)
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "src")
    problems = []
    for path in sorted(target.rglob("*.py")):
        problems.extend(check_file(path, forbid_print, require_docstrings, max_line))
    for problem in problems:
        print(problem)
    print(f"lint: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
