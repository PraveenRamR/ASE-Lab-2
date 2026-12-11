"""Context policies: what part of the conversation is actually sent to the model.

This is the seam for Task 1. The agent keeps the full history as `Message` objects and asks the
policy before every call which messages to send. The provided policy sends everything.

Write your policies in your own module (e.g. task1_short_term/policies.py), not in this file.
Import from here, register your classes in POLICIES, and load your module with --extra-modules:

    from mini_agent.policies import POLICIES, ContextPolicy, Message
    ...
    POLICIES["my_policy"] = MyPolicy

    python -m mini_agent.runner explore --policy my_policy --extra-modules task1_short_term/policies.py
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from common.llm_client import LLMClient, count_tokens


@dataclass
class Message:
    """One entry of the conversation.

    kind is metadata for you: "system", "task", "memory", "assistant", "observation", "summary".
    It is not sent to the model, but it lets you measure where your context budget goes.
    """

    role: str
    content: str | None = None
    kind: str = ""
    tool_calls: list[dict] = field(default_factory=list)
    tool_call_id: str | None = None
    step: int = 0

    def to_api(self) -> dict:
        message: dict[str, Any] = {"role": self.role, "content": self.content, "kind": self.kind}
        if self.tool_calls:
            message["tool_calls"] = self.tool_calls
        if self.tool_call_id:
            message["tool_call_id"] = self.tool_call_id
        return message

    @property
    def tokens(self) -> int:
        total = count_tokens(self.content or "")
        for call in self.tool_calls:
            total += count_tokens(call["function"]["name"]) + count_tokens(call["function"]["arguments"])
        return total


@dataclass
class PolicyContext:
    """What a policy is allowed to use."""

    llm: LLMClient
    notes_read: Callable[[], str]
    notes_write: Callable[[str], None]
    log: Callable[[dict], None]


class ContextPolicy:
    """Decides which messages are sent to the model in the next call."""

    name = "base"

    def __init__(self, ctx: PolicyContext, **options: Any) -> None:
        self.ctx = ctx
        self.options = options

    def prepare(self, messages: list[Message], step: int) -> list[Message]:
        """Returns the messages for the next call. May also modify `messages` in place
        (that is how compaction drops old content permanently)."""
        raise NotImplementedError

    def stats(self) -> dict:
        """Anything you want to end up in the results file (e.g. number of compactions)."""
        return {}


class FullReplay(ContextPolicy):
    """The baseline: send the entire conversation every time.

    This is what the naive agent does, and what every long trajectory eventually chokes on.
    """

    name = "full_replay"

    def prepare(self, messages: list[Message], step: int) -> list[Message]:
        return list(messages)


# The registry. Your module adds to it: POLICIES["my_policy"] = MyPolicy
POLICIES: dict[str, type[ContextPolicy]] = {
    FullReplay.name: FullReplay,
}
