"""LLM client for Lab 2: gateway access, full logging, disk cache and cost accounting.

Differences to the Lab 1 client:
  - every request/response is logged with the token count of each message, so you can
    compute a context budget breakdown (Task 1) and a cost breakdown (Task 3) from the log
  - responses are cached on disk: re-running an evaluation with unchanged prompts is free
  - cache hits, cached input tokens and prompt prefixes are recorded (Task 3)
  - a fake model backend for testing your loop without the gateway (`model="fake:<suite>"`)

Usage:
    from common.llm_client import LLMClient

    llm = LLMClient(model="...", log_path="logs/run_01.jsonl")
    message = llm.chat(messages, tools=tools)      # returns the assistant message
    llm.usage                                       # accumulated token counters

Configuration comes from the environment (.env): UPB_AI_GATEWAY_KEY, UPB_AI_GATEWAY_BASE_URL,
LAB_CHAT_MODEL, LAB_FALLBACK_MODEL.

Note: the default model (gpt-6-luna) is a reasoning model and rejects `temperature`, so don't pass it.
The gateway caches identical requests as well; `cache_salt` is sent as the `user` field, so two runs
with different salts are really two runs. Each logged call has `usage.cost_usd` as billed by the gateway.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CACHE_DIR = REPO_ROOT / ".llm_cache"


def _load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(REPO_ROOT / ".env")


_load_env()

_ENCODER = None


def count_tokens(text: str) -> int:
    """Approximate token count (cl100k_base). The gateway models may tokenize differently."""
    global _ENCODER
    if _ENCODER is None:
        try:
            import tiktoken

            _ENCODER = tiktoken.get_encoding("cl100k_base")
        except Exception:
            _ENCODER = False
    if _ENCODER is False:
        return max(1, len(text) // 4)
    return len(_ENCODER.encode(text))


def message_tokens(message: dict) -> int:
    """Tokens of one chat message, including tool calls."""
    total = count_tokens(str(message.get("content") or ""))
    for call in message.get("tool_calls") or []:
        function = call.get("function", {})
        total += count_tokens(function.get("name", "")) + count_tokens(function.get("arguments", ""))
    return total


def tools_tokens(tools: list[dict] | None) -> int:
    return count_tokens(json.dumps(tools)) if tools else 0


@dataclass
class Usage:
    calls: int = 0
    cache_hits: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cached_prompt_tokens: int = 0  # reported by the gateway, if it reports it
    billed_calls: int = 0          # calls that actually went to the gateway

    def as_dict(self) -> dict:
        return dict(self.__dict__)


@dataclass
class AssistantMessage:
    """What the model answered. `raw` keeps the original object."""

    content: str | None
    tool_calls: list[dict] = field(default_factory=list)
    finish_reason: str = "stop"
    cached: bool = False

    def as_dict(self) -> dict:
        message: dict[str, Any] = {"role": "assistant", "content": self.content}
        if self.tool_calls:
            message["tool_calls"] = self.tool_calls
        return message


class LLMClient:
    def __init__(
        self,
        model: str | None = None,
        log_path: str | Path | None = None,
        cache_dir: str | Path | None = DEFAULT_CACHE_DIR,
        cache_mode: str = "read_write",
        cache_salt: str = "",
        max_retries: int = 5,
        openai_client: Any = None,
        run_id: str | None = None,
    ) -> None:
        """
        model:       gateway model name, or "fake:<suite>" for the local fake model
        cache_mode:  "read_write" (default), "read_only", "write_only" or "off"
        cache_salt:  changes the cache key; use the run index so two runs of the same
                     configuration are not served from the same cache entry
        """
        self.model = model or os.environ.get("LAB_CHAT_MODEL")
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.cache_mode = cache_mode
        self.cache_salt = cache_salt
        self.max_retries = max_retries
        self.usage = Usage()
        self.run_id = run_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self._client = openai_client
        self._fake = None

        if log_path is None:
            log_path = Path("logs") / f"llm_{self.run_id}.jsonl"
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ setup

    def _backend(self):
        if self._client is not None:
            return self._client
        if str(self.model).startswith("fake"):
            if self._fake is None:
                from common.fake_model import FakeModel

                self._fake = FakeModel(self.model)
            return self._fake
        from openai import OpenAI

        api_key = os.environ.get("UPB_AI_GATEWAY_KEY")
        base_url = os.environ.get("UPB_AI_GATEWAY_BASE_URL")
        if not api_key or not base_url:
            raise RuntimeError("UPB_AI_GATEWAY_KEY and UPB_AI_GATEWAY_BASE_URL must be set (see .env.example).")
        self._client = OpenAI(api_key=api_key, base_url=base_url, timeout=120, max_retries=0)
        return self._client

    # ------------------------------------------------------------------- chat

    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        tag: str = "",
        **kwargs: Any,
    ) -> AssistantMessage:
        """One chat completion. `tag` lands in the log (e.g. "compaction", "router", "reflection")."""
        model = model or self.model
        params: dict[str, Any] = {"model": model, "messages": messages}
        if tools:
            params["tools"] = tools
        if temperature is not None:
            params["temperature"] = temperature
        if max_tokens is not None:
            params["max_tokens"] = max_tokens
        params.update(kwargs)
        if self.cache_salt and "user" not in params:
            # the gateway caches identical requests too; a different `user` makes run 2 a real second run
            params["user"] = self.cache_salt[:64]

        key = self._cache_key(params)
        start = time.time()
        # the fake model keeps its own position in a script: never answer it from the cache (it is free anyway)
        use_cache = not str(model).startswith("fake")
        cached = self._cache_read(key) if use_cache else None
        if cached is not None:
            payload, from_cache = cached, True
        else:
            payload, from_cache = self._request(params), False
            if use_cache:
                self._cache_write(key, payload)
        duration = time.time() - start

        message = AssistantMessage(
            content=payload["content"],
            tool_calls=payload.get("tool_calls") or [],
            finish_reason=payload.get("finish_reason", "stop"),
            cached=from_cache,
        )
        usage = payload.get("usage") or {}
        self.usage.calls += 1
        self.usage.prompt_tokens += usage.get("prompt_tokens") or 0
        self.usage.completion_tokens += usage.get("completion_tokens") or 0
        self.usage.cached_prompt_tokens += usage.get("cached_prompt_tokens") or 0
        if from_cache:
            self.usage.cache_hits += 1
        else:
            self.usage.billed_calls += 1

        self.log(
            {
                "type": "call",
                "tag": tag,
                "model": model,
                "from_cache": from_cache,
                "messages": messages,
                "tools": [t.get("function", {}).get("name") for t in tools] if tools else [],
                "message_tokens": [
                    {"role": m.get("role"), "kind": m.get("kind", ""), "tokens": message_tokens(m)} for m in messages
                ],
                "tools_tokens": tools_tokens(tools),
                "response": message.as_dict(),
                "finish_reason": message.finish_reason,
                "usage": usage,
                "duration_s": round(duration, 3),
            }
        )
        return message

    def _request(self, params: dict) -> dict:
        backend = self._backend()
        delay = 2.0
        attempts: dict[str, int] = {}  # counted per error kind: 429s must not use up the budget for outages
        while True:
            try:
                raw_api = getattr(backend.chat.completions, "with_raw_response", None)
                if raw_api is None:  # fake model
                    response, cost, gw_hit = backend.chat.completions.create(**params), None, None
                else:
                    raw = raw_api.create(**params)
                    response = raw.parse()
                    cost = raw.headers.get("x-litellm-response-cost")
                    cost = float(cost) if cost else None
                    gw_hit = raw.headers.get("x-litellm-cache-key") is not None
                break
            except Exception as exc:
                name = type(exc).__name__
                status = getattr(exc, "status_code", None)
                # a 500 from the gateway that wraps a 400 of the provider (e.g. "only supports single
                # tool-calls") fails again on every retry
                wrapped_4xx = "Error code: 4" in str(exc)
                retryable = name in {"RateLimitError", "APIConnectionError", "APITimeoutError"} or (
                    isinstance(status, int) and status >= 500 and not wrapped_4xx
                )
                # Rate limits reset within seconds to a minute, and a short gateway outage (502) or a slow
                # free model (timeouts) passes within a few minutes. Both get far more patience than the
                # default, so a long evaluation does not die on a hiccup.
                kind = "rate_limit" if name == "RateLimitError" else "transient"
                allowed = max(self.max_retries, 30) if kind == "rate_limit" else max(self.max_retries, 10)
                attempts[kind] = attempts.get(kind, 0) + 1
                if not retryable or attempts[kind] > allowed:
                    raise
                wait = delay
                if kind == "rate_limit":
                    # the gateway says when the limit resets ("Retry-After" header or "Retry after N seconds")
                    headers = getattr(getattr(exc, "response", None), "headers", None) or {}
                    hint = headers.get("retry-after") if hasattr(headers, "get") else None
                    match = re.search(r"[Rr]etry after (\d+(?:\.\d+)?) ?s", str(exc))
                    try:
                        wait = float(hint) if hint else float(match.group(1)) if match else min(delay, 10)
                    except ValueError:
                        wait = min(delay, 10)
                    wait = min(max(wait, 1.0), 60.0)
                print(f"[llm_client] {name}, retrying in {wait:.0f}s ...", flush=True)
                self.log({"type": "retry", "error": name, "status": status, "attempt": attempts[kind],
                          "message": re.sub(r"[0-9a-f]{32,}", "<hash>", str(exc))[:300]})
                time.sleep(wait)
                if kind == "transient":
                    delay = min(delay * 2, 60)

        choice = response.choices[0]
        message = choice.message
        tool_calls = []
        for call in getattr(message, "tool_calls", None) or []:
            tool_calls.append(
                {
                    "id": call.id,
                    "type": "function",
                    "function": {"name": call.function.name, "arguments": call.function.arguments},
                }
            )
        usage = getattr(response, "usage", None)
        cached_tokens = 0
        details = getattr(usage, "prompt_tokens_details", None) if usage else None
        if details is not None:
            cached_tokens = getattr(details, "cached_tokens", 0) or 0
        return {
            "content": message.content,
            "tool_calls": tool_calls,
            "finish_reason": choice.finish_reason,
            "usage": {
                "prompt_tokens": getattr(usage, "prompt_tokens", 0) if usage else 0,
                "completion_tokens": getattr(usage, "completion_tokens", 0) if usage else 0,
                "cached_prompt_tokens": cached_tokens,
                "cost_usd": cost,
                "gateway_cache_hit": gw_hit,
            },
        }

    # ------------------------------------------------------------------ cache

    def _cache_key(self, params: dict) -> str:
        payload = json.dumps({"params": params, "salt": self.cache_salt}, sort_keys=True, default=str)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _cache_read(self, key: str) -> dict | None:
        if not self.cache_dir or self.cache_mode in ("off", "write_only"):
            return None
        path = self.cache_dir / f"{key}.json"
        if not path.is_file():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None

    def _cache_write(self, key: str, payload: dict) -> None:
        if not self.cache_dir or self.cache_mode in ("off", "read_only"):
            return
        (self.cache_dir / f"{key}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    # -------------------------------------------------------------------- log

    def log(self, entry: dict) -> None:
        entry = {"timestamp": datetime.now(timezone.utc).isoformat(), "run_id": self.run_id, **entry}
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
