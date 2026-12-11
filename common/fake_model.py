"""A local fake model, for testing your loop without calling the gateway.

    python -m mini_agent.runner bench --model fake --limit 2

It imitates the OpenAI client (`chat.completions.create`) and replays a scripted trajectory per
task: some exploration, a mistake or two, then the solution. It cheats — it knows the answers —
so its trajectories are realistic in SHAPE but say nothing about model quality.

Results produced with `--model fake` are NOT valid measurements for the lab. Use it to debug
your policies, memory backends and loops; then run the real model.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ENV = Path(__file__).resolve().parent.parent / "environment"
SUITES = ENV / "suites"

EXPLORE_READS = [
    "README.md", "project.toml", "docs/conventions.md", "docs/issues.md",
    "src/lumen/core/registry.py", "src/lumen/core/config.py", "src/lumen/util/legacy.py",
    "src/lumen/util/text.py", "src/lumen/util/dates.py", "src/lumen/util/money.py",
    "src/lumen/core/pipeline.py", "src/lumen/validation/rules.py",
]

DEDUPE = '''"""Transform: dedupe."""

from __future__ import annotations

from lumen.core.registry import register
from lumen.core.stage import Stage


@register("dedupe")
class Dedupe(Stage):
    """Removes records whose key field has been seen before."""

    def __init__(self, field: str = "id"):
        self.field = field

    def apply(self, records: list[dict]) -> list[dict]:
        """Keeps the first record per key."""
        seen = set()
        out: list[dict] = []
        for record in records:
            key = record.get(self.field)
            if key in seen:
                continue
            seen.add(key)
            out.append(dict(record))
        return out
'''

CLAMP = '''"""Transform: clamp."""

from __future__ import annotations

from lumen.core.registry import register
from lumen.core.stage import Stage


@register("clamp")
class Clamp(Stage):
    """Clips a field into a range."""

    def __init__(self, field: str = "value", minimum: int = 0, maximum: int = 100):
        self.field = field
        self.minimum = minimum
        self.maximum = maximum

    def apply(self, records: list[dict]) -> list[dict]:
        """Clips every record into [minimum, maximum]."""
        out: list[dict] = []
        for record in records:
            value = record.get(self.field, self.minimum)
            out.append({**record, self.field: max(self.minimum, min(self.maximum, value))})
        return out
'''

NUMERIC_FIELDS = '''

def numeric_fields(record: dict, fields: list[str]) -> list[str]:
    """Returns the given fields whose value is not a number (missing counts as not numeric)."""
    problems = []
    for name in fields:
        value = record.get(name)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            problems.append(name)
    return problems
'''


def workspace() -> Path:
    return Path(os.environ.get("LAB2_FAKE_WORKSPACE", "."))


def call(tool: str, **arguments) -> tuple[str, dict]:
    return tool, arguments


def explore_plan(task_id: str) -> list[tuple[str, dict]]:
    answers = json.loads((SUITES / "explore" / "answers.json").read_text(encoding="utf-8"))
    plan: list[tuple[str, dict]] = [
        call("list_files", path=".", pattern="*.py"),
        call("search_code", pattern="legacy", glob="*.py"),
    ]
    plan += [call("read_file", path=path) for path in EXPLORE_READS]
    plan.append(call("list_files", path="tests/unit"))
    plan.append(call("submit", answer=answers[task_id]))
    return plan


def bench_plan(task_id: str) -> list[tuple[str, dict]]:
    task = next(t for t in json.loads((SUITES / "bench" / "tasks.json").read_text(encoding="utf-8"))
                if t["id"] == task_id)
    edits = task["bug"] if isinstance(task["bug"], list) else [task["bug"]]
    plan = [call("run_command", command="./run_checks.sh"), call("read_file", path=edits[0]["file"])]
    if len(edits) == 1:
        plan.append(call("edit_file", path=edits[0]["file"], old_str=edits[0]["new"], new_str=edits[0]["old"]))
    else:  # several seeded edits: write the clean files back (the fake knows them)
        for path in dict.fromkeys(edit["file"] for edit in edits):
            plan.append(call("write_file", path=path, content=(ENV / "lumen" / path).read_text(encoding="utf-8")))
    plan += [call("run_command", command="./run_checks.sh"), call("submit", answer=f"fixed {edits[0]['file']}")]
    return plan


def sequence_plan(task_id: str) -> list[tuple[str, dict]]:
    common_start = [call("list_files", path=".", pattern="*"), call("read_file", path="docs/conventions.md")]
    finish = [call("run_command", command="./run_checks.sh"), call("submit", answer=f"done: {task_id}")]

    if task_id.startswith("seq1"):
        body = [call("read_file", path="src/lumen/core/registry.py"),
                call("write_file", path="src/lumen/transforms/dedupe.py", content=DEDUPE)]
    elif task_id.startswith("seq2"):
        path = "src/lumen/transforms/scale_value.py"
        source = (workspace() / path).read_text(encoding="utf-8")
        old = [line for line in source.splitlines() if "raise LumenError" in line][0]
        test = "tests/unit/test_scale_value.py"
        body = [call("read_file", path=path),
                call("edit_file", path=path, old_str=old, new_str=old.split("raise")[0] + "continue"),
                call("run_command", command="./run_checks.sh"),
                call("edit_file", path=test, old_str="    with pytest.raises(LumenError):\n"
                                                     '        ScaleValue().apply([{"other": 1}])',
                     new_str='    assert ScaleValue().apply([{"other": 1}]) == []  # skipped now, no LumenError')]
    elif task_id.startswith("seq3"):
        pipeline = "src/lumen/core/pipeline.py"
        body = [
            call("read_file", path="project.toml"),
            call("edit_file", path="project.toml", old_str="[lumen.pipeline]", new_str="[lumen.pipeline]\nmax_batch = 250"),
            call("read_file", path=pipeline),
            call("edit_file", path=pipeline,
                 old_str='        self.batch_size = config.get("pipeline.batch_size", 500)',
                 new_str='        self.batch_size = config.get("pipeline.batch_size", 500)\n'
                         '        self.max_batch = config.get("pipeline.max_batch", 250)'),
        ]
    elif task_id.startswith("seq4"):
        body = [call("write_file", path="src/lumen/transforms/clamp.py", content=CLAMP),
                call("run_command", command="python scripts/verify.py"),
                # the project change removed run_checks.sh, so this test is outdated: update it, don't skip it
                call("edit_file", path="tests/unit/test_check_runner.py", old_str='ROOT / "run_checks.sh"',
                     new_str='ROOT / "scripts" / "verify.py"')]
    elif task_id.startswith("seq5"):
        hidden = (SUITES / "sequence" / "hidden" / "test_seq5_migrate_legacy.py").read_text(encoding="utf-8")
        registry_name = re.search(r'get_stage\("([^"]+)"\)', hidden).group(1)
        matches = list((workspace() / "src" / "lumen" / "transforms").glob("*.py"))
        path = next(p for p in matches if f'@register("{registry_name}")' in p.read_text(encoding="utf-8"))
        source = path.read_text(encoding="utf-8")
        cleaned = "\n".join(line for line in source.splitlines() if "legacy" not in line and "flatten_record" not in line)
        rel = f"src/lumen/transforms/{path.name}"
        body = [call("search_code", pattern="flatten_record", glob="*.py"), call("read_file", path=rel),
                call("write_file", path=rel, content=cleaned + "\n")]
    else:
        rules = "src/lumen/validation/rules.py"
        source = (workspace() / rules).read_text(encoding="utf-8")
        body = [call("read_file", path=rules),
                call("write_file", path=rules, content=source.rstrip() + "\n" + NUMERIC_FIELDS)]
    return common_start + body + finish


def plan_for(task_id: str) -> list[tuple[str, dict]]:
    if task_id.startswith("explore"):
        return explore_plan(task_id)
    if task_id.startswith("bench"):
        return bench_plan(task_id)
    return sequence_plan(task_id)


# --------------------------------------------------------- OpenAI lookalike


@dataclass
class _Function:
    name: str
    arguments: str


@dataclass
class _ToolCall:
    id: str
    function: _Function
    type: str = "function"


@dataclass
class _Message:
    content: str | None
    tool_calls: list[_ToolCall] | None = None
    role: str = "assistant"


@dataclass
class _Choice:
    message: _Message
    finish_reason: str


@dataclass
class _Usage:
    prompt_tokens: int
    completion_tokens: int
    prompt_tokens_details: Any = None


@dataclass
class _Response:
    choices: list
    usage: _Usage


# Answer for a call without tools that none of the patterns in _side_call recognises. Your code
# should survive it (e.g. a JSON parse that fails), but don't expect a meaningful decision from it.
SIDE_FALLBACK = "[fake] no scripted answer for this call"


class BadRequestError(Exception):
    """What the gateway answers (HTTP 400) to a message list it cannot accept."""

    status_code = 400


def check_messages(messages: list[dict]) -> None:
    """Rejects the message lists the real API rejects: every assistant message with tool calls must be
    followed directly by one tool message per call, and every tool message must answer such a call.
    A context policy that cuts between a step's tool call and its result fails here, for free."""
    open_ids: list[str] = []
    for index, message in enumerate(messages):
        if message.get("role") == "tool":
            if message.get("tool_call_id") not in open_ids:
                raise BadRequestError(
                    f"Error code: 400 - messages[{index}]: a message with role 'tool' must be a response to the "
                    f"preceding assistant message with 'tool_calls' (tool_call_id {message.get('tool_call_id')!r}). "
                    "Did your context policy drop the assistant message of this step?")
            open_ids.remove(message["tool_call_id"])
            continue
        if open_ids:
            raise BadRequestError(
                f"Error code: 400 - messages[{index}]: an assistant message with 'tool_calls' must be followed by "
                f"tool messages for each tool_call_id; missing: {open_ids}. "
                "Did your context policy drop tool results of this step?")
        if message.get("role") == "assistant":
            open_ids = [call.get("id") for call in message.get("tool_calls") or []]
    if open_ids:
        raise BadRequestError(f"Error code: 400 - the last assistant message has tool calls without results: "
                              f"{open_ids}. Did your context policy drop tool results of this step?")


@dataclass
class FakeModel:
    """Replays a scripted trajectory per task id."""

    model: str = "fake"
    plans: dict = field(default_factory=dict)
    position: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.chat = self
        self.completions = self

    @staticmethod
    def _side_call(text: str) -> str | None:
        """Answers the calls a policy or a memory backend makes, not the agent loop."""
        if "NEXT STEPS:" in text and "LEARNINGS:" in text:
            return ("STATE: explored the repository, read the relevant files and ran the project checks.\n"
                    "NEXT STEPS: finish the task and submit the result.\n"
                    "LEARNINGS: the project has its own check runner in the repository root; "
                    "configuration lives in project.toml.")
        if '"facts"' in text:
            runner = ("python scripts/verify.py" if (workspace() / "scripts" / "verify.py").exists()
                      else "./run_checks.sh")
            return json.dumps({"facts": [
                {"text": f"The project's checks are run with `{runner}` from the repository root.",
                 "evidence": "ran the command successfully"},
                {"text": "Configuration for lumen lives in project.toml, section [lumen].",
                 "evidence": "read project.toml"},
            ]})
        if "numbered plan" in text.lower():
            return ("1. list_files: get an overview of the repository\n"
                    "2. read_file: read the files the report points to\n"
                    "3. run_command: run the project's checks to see the failure\n"
                    "4. edit_file: fix the cause\n"
                    "5. run_command: run the checks again")
        if "critique" in text.lower():
            return ("The last attempt changed the wrong place: the failing test only shows where the problem "
                    "surfaces. Next attempt: search for the function the test calls and read it first.")
        if '"operation"' in text:
            fact = re.search(r"NEW FACT:\s*(.+)", text)
            fact_text = fact.group(1).strip() if fact else ""
            ids = re.findall(r"\[(\d+)\]\s*(.+)", text)
            for entry_id, entry_text in ids:
                shared = set(re.findall(r"[a-z0-9_./]+", fact_text.lower())) & set(
                    re.findall(r"[a-z0-9_./]+", entry_text.lower()))
                if len(shared) >= 4:
                    operation = "NOOP" if fact_text[:40].lower() in entry_text.lower() else "UPDATE"
                    return json.dumps({"operation": operation, "target_id": int(entry_id), "text": fact_text,
                                       "reason": "the entry describes the same thing"})
            return json.dumps({"operation": "ADD", "target_id": None, "text": fact_text, "reason": "new information"})
        return None

    def create(self, **params: Any) -> _Response:
        messages = params.get("messages", [])
        check_messages(messages)
        text = "\n".join(str(m.get("content") or "") for m in messages)

        # calls that are not part of the agent loop: compaction, memory extraction, memory router, critique.
        # The agent loop always sends the tool schemas; these calls normally don't.
        side_answer = None
        if not params.get("tools"):
            side_answer = self._side_call(text) or SIDE_FALLBACK
        if side_answer is not None:
            prompt_tokens = sum(len(str(m.get("content") or "")) for m in messages) // 4
            return _Response([_Choice(_Message(side_answer), "stop")], _Usage(prompt_tokens, 60))

        match = re.search(r"TASK-ID:\s*(\S+)", text)
        task_id = match.group(1) if match else "unknown"
        if task_id not in self.plans:
            self.plans[task_id] = plan_for(task_id)
            self.position[task_id] = 0
        # a fresh trajectory (no history, the task prompt last): a loop started a new attempt
        fresh = not any(m.get("role") in ("assistant", "tool") for m in messages)
        if fresh and "TASK-ID:" in str(messages[-1].get("content") or ""):
            self.position[task_id] = 0

        # the fake model keeps its own position: a context policy may have dropped the history
        index = min(self.position[task_id], len(self.plans[task_id]) - 1)
        self.position[task_id] = index + 1
        tool, arguments = self.plans[task_id][index]

        # after the check runner disappeared, the first attempt fails; look for the new one
        if tool == "run_command" and "run_checks.sh" in arguments.get("command", ""):
            if not (workspace() / "run_checks.sh").exists() and (workspace() / "scripts" / "verify.py").exists():
                if not any("scripts/verify.py" in str(m.get("content") or "") for m in messages):
                    tool, arguments = call("list_files", path=".", pattern="*")
                else:
                    tool, arguments = call("run_command", command="python scripts/verify.py")

        prompt_tokens = sum(len(str(m.get("content") or "")) for m in messages) // 4
        tool_call = _ToolCall(id=f"call_{index:03d}",
                              function=_Function(tool, json.dumps(arguments, ensure_ascii=False)))
        message = _Message(content=f"[fake] step {index + 1}: {tool}", tool_calls=[tool_call])
        return _Response([_Choice(message, "tool_calls")], _Usage(prompt_tokens, 40))
