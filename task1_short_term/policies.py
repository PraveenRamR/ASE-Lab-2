"""Task 1 - Short-term memory: context policies.

P0: full_replay     - the provided baseline (send everything, already in mini_agent/policies.py)
P1: sliding_window  - keep system/task/memory anchors + last-k steps only
P2: obs_shaping     - keep all steps, but truncate/shape tool outputs in-place
P3: compaction      - when context exceeds a threshold, ask the model to summarise,
                      drop history before the summary, persist summary to notes

Load with:
    python -m mini_agent.runner explore \\
        --policy sliding_window \\
        --extra-modules task1_short_term/policies.py \\
        --policy-options '{"keep_last": 6}'

Options:
    sliding_window : keep_last (int, default 6)  - number of agent steps to keep
    obs_shaping    : (none)
    compaction     : threshold (int, default 5500) - token count that triggers compaction
"""
from __future__ import annotations

import dataclasses
import json
from typing import Any

from common.llm_client import count_tokens
from mini_agent.policies import POLICIES, ContextPolicy, Message, PolicyContext

# Shared observation shaping helpers (used by P2 and P3)

_MAX_CONTENT_LINES = 15   # read_file: keep at most this many lines
_MAX_LIST_ITEMS = 10      # list_files / search_code: keep at most this many entries
_MAX_STR_CHARS = 400      # generic string output cap


def _shape_content(content: str) -> str:
    """Return a shorter version of a tool-result JSON string, or the original if already small."""
    try:
        obj = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        if len(content) > _MAX_STR_CHARS * 2:
            return content[: _MAX_STR_CHARS * 2] + "...[shaped]"
        return content

    if not obj.get("ok"):
        return content  # keep error messages intact

    output = obj.get("output")
    changed = False

    if isinstance(output, str) and len(output) > _MAX_STR_CHARS:
        obj["output"] = output[:_MAX_STR_CHARS] + "...[shaped]"
        obj["shaped"] = True
        return json.dumps(obj, ensure_ascii=False)

    if isinstance(output, dict):
        output = dict(output)

        # read_file: truncate line content
        if "content" in output and isinstance(output["content"], str):
            lines = output["content"].split("\n")
            if len(lines) > _MAX_CONTENT_LINES:
                output["content"] = (
                    "\n".join(lines[:_MAX_CONTENT_LINES])
                    + f"\n...[{len(lines) - _MAX_CONTENT_LINES} more lines shaped]"
                )
                changed = True

        # list_files / search_code: truncate lists
        for key in ("files", "matches"):
            lst = output.get(key)
            if isinstance(lst, list) and len(lst) > _MAX_LIST_ITEMS:
                output[f"{key}_shown"] = _MAX_LIST_ITEMS
                output[key] = lst[:_MAX_LIST_ITEMS]
                changed = True

        if changed:
            obj["output"] = output
            obj["shaped"] = True
            return json.dumps(obj, ensure_ascii=False)

    return content


def _shape_messages(messages: list[Message]) -> list[Message]:
    """Return a new list where every observation message has been shaped."""
    result = []
    for m in messages:
        if m.kind == "observation" and m.content:
            shaped = _shape_content(m.content)
            if shaped != m.content:
                m = dataclasses.replace(m, content=shaped)
        result.append(m)
    return result


# P1 – Sliding window

class SlidingWindow(ContextPolicy):
    """Keep the fixed anchors (system / task / memory / summary) and the last keep_last steps.

    Everything older than those steps is dropped. The agent must write important
    state to notes (outside the context) before it disappears.
    """

    name = "sliding_window"

    def prepare(self, messages: list[Message], step: int) -> list[Message]:
        keep_last: int = int(self.options.get("keep_last", 6))

        fixed = [m for m in messages if m.kind in ("system", "task", "memory", "summary")]
        history = [m for m in messages if m.kind not in ("system", "task", "memory", "summary")]

        step_nums = sorted({m.step for m in history if m.step > 0})
        kept_steps = set(step_nums[-keep_last:]) if step_nums else set()

        # step=0 messages are nudges ("you did not call a tool") — keep them if their
        # surrounding step is kept; they are rare and small
        kept_history = [m for m in history if m.step in kept_steps or m.step == 0]

        dropped = len(history) - len(kept_history)
        if dropped:
            self.ctx.log({
                "type": "policy_drop",
                "policy": self.name,
                "dropped_messages": dropped,
                "kept_steps": sorted(kept_steps),
            })

        return fixed + kept_history

    def stats(self) -> dict:
        return {"policy": self.name, "keep_last": self.options.get("keep_last", 6)}


# P2 – Observation shaping

class ObservationShaping(ContextPolicy):
    """Send every step, but shrink tool observations before they reach the model.

    Shortens read_file content to 15 lines, list_files / search_code to 10 entries,
    and generic string outputs to 400 characters. The model still sees the structure
    (ok, path, start_line, etc.) and knows the output was truncated.
    """

    name = "obs_shaping"

    def prepare(self, messages: list[Message], step: int) -> list[Message]:
        return _shape_messages(messages)

    def stats(self) -> dict:
        return {"policy": self.name}


# P3 – Compaction

_COMPACTION_PROMPT = """\
You are summarising your own agent transcript so far. The summary will replace all prior history.
Write it concisely using EXACTLY these two headings (no others):

NEXT STEPS: (numbered list — what still needs to be done to answer the task)
LEARNINGS: (bullet list — key facts discovered about the codebase, file paths, function names, etc.)

Keep each section to at most 10 items. Be specific: file paths and function names matter."""


class Compaction(ContextPolicy):
    """Compact history when context tokens exceed a threshold.

    1. Shape observations first (cheap token reduction).
    2. If still over threshold: call the LLM (without tools) for a summary.
    3. Write the summary to notes (persists outside the context window).
    4. Replace all history with a single summary message (in-place).
    """

    name = "compaction"

    def __init__(self, ctx: PolicyContext, **options: Any) -> None:
        super().__init__(ctx, **options)
        self._compactions = 0

    def prepare(self, messages: list[Message], step: int) -> list[Message]:
        threshold: int = int(self.options.get("threshold", 5500))

        # Cheap reduction first
        shaped = _shape_messages(messages)
        total = sum(m.tokens for m in shaped)

        if total <= threshold:
            return shaped

        # Still over threshold — compact
        self._do_compact(messages, step)
        self._compactions += 1
        # messages has been modified in place; shape the now-short list
        return _shape_messages(messages)

    def _do_compact(self, messages: list[Message], step: int) -> None:
        fixed = [m for m in messages if m.kind in ("system", "task", "memory")]
        history = [m for m in messages if m.kind not in ("system", "task", "memory")]

        # Summarise the most recent 30 messages (the rest are already gone or trivial)
        history_text = "\n\n".join(
            f"[{m.role}/{m.kind} step={m.step}]\n{(m.content or '')[:300]}"
            for m in history[-30:]
        )

        response = self.ctx.llm.chat(
            [{"role": "user", "content": f"{_COMPACTION_PROMPT}\n\nTranscript:\n{history_text}"}],
            tag="compaction",
        )
        summary_text = (response.content or "").strip()

        # Persist summary to notes so it survives future compactions
        existing_notes = self.ctx.notes_read()
        self.ctx.notes_write(
            f"[Compacted at step {step}, #{self._compactions + 1}]\n"
            f"{summary_text}\n\n"
            f"--- previous notes ---\n{existing_notes[:800]}"
        )
        self.ctx.log({
            "type": "compaction",
            "step": step,
            "compaction_index": self._compactions + 1,
            "dropped_messages": len(history),
            "summary_tokens": count_tokens(summary_text),
        })

        summary_msg = Message(
            role="user",
            content=f"[Summary of work up to step {step} — history compacted]\n{summary_text}",
            kind="summary",
            step=step,
        )
        # Modify messages in place: anchors + summary only
        messages[:] = fixed + [summary_msg]

    def stats(self) -> dict:
        return {"policy": self.name, "compactions": self._compactions}


# Register all policies

POLICIES[SlidingWindow.name] = SlidingWindow
POLICIES[ObservationShaping.name] = ObservationShaping
POLICIES[Compaction.name] = Compaction
