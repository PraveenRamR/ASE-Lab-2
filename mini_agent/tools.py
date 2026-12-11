"""The tool layer of the mini agent.

Everything the agent can do to the workspace. The tools are contained: paths stay inside the
workspace, commands come from an allowlist, there is no shell, outputs are bounded.

You normally don't have to change this file. If you do (for example to shape observations
differently in Task 1), say so in your README.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAX_OUTPUT_CHARS = 8_000
MAX_READ_LINES = 200
MAX_LINE_CHARS = 400
COMMAND_TIMEOUT_S = 180
IGNORED_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "hidden"}

# Only these programs may be started. Everything else is rejected.
ALLOWED_PROGRAMS = {"python", "python3", "pytest", "bash", "sh", "./run_checks.sh", "scripts/verify.py"}


@dataclass
class ToolResult:
    ok: bool
    output: Any = None
    error: str | None = None
    truncated: bool = False

    def to_content(self) -> str:
        payload: dict[str, Any] = {"ok": self.ok}
        if self.ok:
            payload["output"] = self.output
        else:
            payload["error"] = self.error
        if self.truncated:
            payload["truncated"] = True
        return json.dumps(payload, ensure_ascii=False)


class ToolError(Exception):
    """An expected problem, reported back to the model."""


def _schema(properties: dict, required: list[str] | None = None) -> dict:
    return {"type": "object", "properties": properties, "required": required or [], "additionalProperties": False}


TOOL_SPECS = {
    "list_files": ("List files in the repository (recursively). Returns relative paths.",
                   _schema({"path": {"type": "string", "description": "directory, default '.'"},
                            "pattern": {"type": "string", "description": "fnmatch pattern, e.g. '*.py'"}})),
    "read_file": (f"Read a text file with line numbers (at most {MAX_READ_LINES} lines per call).",
                  _schema({"path": {"type": "string"},
                           "start_line": {"type": "integer", "minimum": 1},
                           "end_line": {"type": "integer", "minimum": 1}}, ["path"])),
    "search_code": ("Search file contents with a regular expression. Returns 'path:line: text'.",
                    _schema({"pattern": {"type": "string"},
                             "glob": {"type": "string", "description": "file filter, e.g. '*.py'"},
                             "max_results": {"type": "integer", "minimum": 1, "maximum": 100}}, ["pattern"])),
    "run_command": ("Run a command in the repository root, for example the project's checks or pytest. "
                    "No shell features (no pipes, no &&, no ';' - also not inside python -c). "
                    "Allowed programs: python, pytest, bash, sh, "
                    "and executable scripts of the project.",
                    _schema({"command": {"type": "string", "description": "e.g. './run_checks.sh' or "
                                                                         "'python -m pytest tests/unit -q'"}},
                            ["command"])),
    "write_file": ("Create a file or replace its whole content.",
                   _schema({"path": {"type": "string"}, "content": {"type": "string"}}, ["path", "content"])),
    "edit_file": ("Replace exactly one occurrence of old_str with new_str in a file.",
                  _schema({"path": {"type": "string"}, "old_str": {"type": "string"}, "new_str": {"type": "string"}},
                          ["path", "old_str", "new_str"])),
    "notes_write": ("Write your notes file (outside the repository). It survives everything you do to the "
                    "conversation, so put facts you must not forget here. Replaces the previous content.",
                    _schema({"content": {"type": "string"}}, ["content"])),
    "notes_read": ("Read your notes file.", _schema({})),
    "submit": ("Finish the task. For question tasks: pass the answer as a list of strings. "
               "For code tasks: a short summary of what you changed.",
               _schema({"answer": {"anyOf": [{"type": "array", "items": {"type": "string"}}, {"type": "string"}]}},
                       ["answer"])),
}


class Tools:
    def __init__(self, workspace: Path, notes_path: Path, timeout_s: float = COMMAND_TIMEOUT_S) -> None:
        self.root = Path(workspace).resolve()
        self.notes_path = Path(notes_path)
        self.notes_path.parent.mkdir(parents=True, exist_ok=True)
        self.timeout_s = timeout_s
        self.submitted: Any = None
        self.calls: list[dict] = []

    # ------------------------------------------------------------- interface

    def schemas(self) -> list[dict]:
        return [{"type": "function", "function": {"name": name, "description": description, "parameters": parameters}}
                for name, (description, parameters) in TOOL_SPECS.items()]

    def execute(self, name: str, arguments: str) -> ToolResult:
        start = time.time()
        try:
            args = json.loads(arguments) if isinstance(arguments, str) and arguments.strip() else {}
            if not isinstance(args, dict):
                raise ToolError("arguments must be a JSON object")
            handler = getattr(self, f"_{name}", None)
            if name not in TOOL_SPECS or handler is None:
                raise ToolError(f"unknown tool {name!r}. Available: {', '.join(TOOL_SPECS)}")
            result = handler(**args)
        except ToolError as exc:
            result = ToolResult(ok=False, error=str(exc))
        except TypeError as exc:
            result = ToolResult(ok=False, error=f"wrong arguments for {name}: {exc}")
        except Exception as exc:  # never break the loop
            result = ToolResult(ok=False, error=f"internal tool error ({type(exc).__name__}): {exc}")
        result = self._bound(result)
        self.calls.append({"tool": name, "arguments": arguments, "ok": result.ok, "error": result.error,
                           "duration_ms": round((time.time() - start) * 1000)})
        return result

    # --------------------------------------------------------------- helpers

    def _resolve(self, raw: str) -> Path:
        if os.path.isabs(raw) or raw.startswith("~"):
            raise ToolError("use paths relative to the repository root")
        full = (self.root / raw).resolve()
        if full != self.root and self.root not in full.parents:
            raise ToolError(f"access denied: {raw!r} is outside the repository")
        return full

    def _rel(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def _iter_files(self, base: Path):
        for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS)
            for filename in sorted(filenames):
                yield Path(dirpath) / filename

    @staticmethod
    def _cut(text: str, limit: int) -> tuple[str, bool]:
        if len(text) <= limit:
            return text, False
        return text[:limit] + f"\n... [cut {len(text) - limit} characters]", True

    def _bound(self, result: ToolResult) -> ToolResult:
        """Keeps a result under MAX_OUTPUT_CHARS. The longest list or text in the output is shortened and
        everything else (path, total_matches, count, ...) stays, so the agent sees how much it did not get.
        A shortened list gets a `<key>_shown` entry with the number of items that are left."""
        if len(result.to_content()) <= MAX_OUTPUT_CHARS:
            return result
        if not result.ok:
            text, _ = self._cut(result.error or "", MAX_OUTPUT_CHARS - 200)
            return ToolResult(ok=False, error=text, truncated=True)
        if not isinstance(result.output, dict):
            raw = result.output if isinstance(result.output, str) else json.dumps(result.output, ensure_ascii=False)
            text, _ = self._cut(raw, MAX_OUTPUT_CHARS - 300)
            return ToolResult(ok=True, output=text, truncated=True)
        output = dict(result.output)
        bounded = ToolResult(ok=True, output=output, truncated=True)
        while (excess := len(bounded.to_content()) - MAX_OUTPUT_CHARS) > 0:
            sizes = {key: len(json.dumps(value, ensure_ascii=False)) for key, value in output.items()
                     if isinstance(value, (list, str)) and value}
            if not sizes:
                break
            key = max(sizes, key=sizes.get)
            value = output[key]
            if isinstance(value, list):
                removed, kept = 0, list(value)
                while kept and removed < excess + 40:  # 40: room for the `<key>_shown` entry
                    removed += len(json.dumps(kept.pop(), ensure_ascii=False)) + 2
                output[key], output[f"{key}_shown"] = kept, len(kept)
            else:
                output[key], _ = self._cut(value, max(0, len(value) - excess - 60))
        return bounded

    # ----------------------------------------------------------------- tools

    def _list_files(self, path: str = ".", pattern: str = "*") -> ToolResult:
        base = self._resolve(path)
        if not base.is_dir():
            raise ToolError(f"{path!r} is not a directory")
        files = [self._rel(p) for p in self._iter_files(base)]
        files = [f for f in files if fnmatch.fnmatch(f, pattern) or fnmatch.fnmatch(Path(f).name, pattern)]
        return ToolResult(ok=True, output={"files": files[:400], "count": len(files)}, truncated=len(files) > 400)

    def _read_file(self, path: str, start_line: int = 1, end_line: int | None = None) -> ToolResult:
        full = self._resolve(path)
        if not full.is_file():
            raise ToolError(f"file not found: {path!r}")
        if start_line < 1:
            raise ToolError("start_line must be >= 1")
        last = min(end_line or start_line + MAX_READ_LINES - 1, start_line + MAX_READ_LINES - 1)
        lines, more = [], False
        with full.open(encoding="utf-8", errors="replace") as handle:
            for number, line in enumerate(handle, start=1):
                if number < start_line:
                    continue
                if number > last:
                    more = True
                    break
                text, _ = self._cut(line.rstrip("\n"), MAX_LINE_CHARS)
                lines.append(f"{number:>5} | {text}")
        output = {"path": self._rel(full), "start_line": start_line, "content": "\n".join(lines)}
        if more:
            output["note"] = "file continues, call read_file again with a higher start_line"
        return ToolResult(ok=True, output=output, truncated=more)

    def _search_code(self, pattern: str, glob: str = "*.py", max_results: int = 40) -> ToolResult:
        try:
            regex = re.compile(pattern)
        except re.error as exc:
            raise ToolError(f"invalid regular expression: {exc}")
        matches, total = [], 0
        for path in self._iter_files(self.root):
            rel = self._rel(path)
            if not (fnmatch.fnmatch(rel, glob) or fnmatch.fnmatch(path.name, glob)):
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for number, line in enumerate(text.splitlines(), start=1):
                if regex.search(line[:1000]):
                    total += 1
                    if len(matches) < max_results:
                        matches.append(f"{rel}:{number}: {line.strip()[:200]}")
        return ToolResult(ok=True, output={"matches": matches, "total_matches": total}, truncated=total > len(matches))

    def _run_command(self, command: str) -> ToolResult:
        if any(token in command for token in ["|", ";", "&&", ">", "<", "`", "$("]):
            raise ToolError("no shell features allowed; give one plain command")
        try:
            parts = shlex.split(command)
        except ValueError as exc:
            raise ToolError(f"cannot parse command: {exc}")
        if not parts:
            raise ToolError("empty command")
        program = parts[0]
        if program not in ALLOWED_PROGRAMS and not (program.startswith("./") or program.startswith("scripts/")):
            raise ToolError(f"program {program!r} is not allowed. Allowed: {', '.join(sorted(ALLOWED_PROGRAMS))}")
        if program.startswith("./") or program.startswith("scripts/"):
            script = self._resolve(program)
            if not script.is_file():
                raise ToolError(f"{program}: no such file in this repository")
            parts[0] = str(script)
        elif program in ("python", "python3"):
            parts[0] = sys.executable
        for part in parts[1:]:
            if part.startswith("/") or part.startswith(".."):
                raise ToolError(f"argument {part!r} points outside the repository")

        # the interpreter running the agent comes first, so `python` in project scripts is the venv's python
        env = {"PATH": f"{Path(sys.executable).parent}{os.pathsep}/usr/local/bin:/usr/bin:/bin",
               "PYTHONDONTWRITEBYTECODE": "1", "LANG": "C.UTF-8",
               "PYTHONIOENCODING": "utf-8", "HOME": "/tmp"}
        process = subprocess.Popen(parts, cwd=self.root, env=env, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                   errors="replace", start_new_session=True)
        try:
            output, _ = process.communicate(timeout=self.timeout_s)
            exit_code = process.returncode
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError, AttributeError):
                process.kill()
            process.communicate()
            raise ToolError(f"command did not finish within {self.timeout_s:.0f}s and was killed")
        text, cut = self._cut(output, 6000)
        return ToolResult(ok=True, output={"exit_code": exit_code, "output": text}, truncated=cut)

    def _write_file(self, path: str, content: str) -> ToolResult:
        full = self._resolve(path)
        full.parent.mkdir(parents=True, exist_ok=True)
        existed = full.is_file()
        full.write_text(content, encoding="utf-8")
        return ToolResult(ok=True, output={"path": self._rel(full), "bytes": len(content.encode("utf-8")),
                                           "created": not existed})

    def _edit_file(self, path: str, old_str: str, new_str: str) -> ToolResult:
        full = self._resolve(path)
        if not full.is_file():
            raise ToolError(f"file not found: {path!r}")
        text = full.read_text(encoding="utf-8")
        count = text.count(old_str)
        if count == 0:
            raise ToolError(f"old_str not found in {path!r}; read the file again and copy the text exactly")
        if count > 1:
            raise ToolError(f"old_str occurs {count} times in {path!r}; include more context to make it unique")
        full.write_text(text.replace(old_str, new_str, 1), encoding="utf-8")
        return ToolResult(ok=True, output={"path": self._rel(full), "replaced": 1})

    def _notes_write(self, content: str) -> ToolResult:
        self.notes_path.write_text(content, encoding="utf-8")
        return ToolResult(ok=True, output={"bytes": len(content.encode("utf-8"))})

    def _notes_read(self) -> ToolResult:
        text = self.notes_path.read_text(encoding="utf-8") if self.notes_path.is_file() else ""
        return ToolResult(ok=True, output={"notes": text})

    def _submit(self, answer) -> ToolResult:
        self.submitted = answer
        return ToolResult(ok=True, output={"accepted": True})
