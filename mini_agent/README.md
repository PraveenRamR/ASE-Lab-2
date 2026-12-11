# The mini agent

A small, deliberately naive agent. It is the starting point of all four tasks: you replace parts
of it, not the whole thing.

```
mini_agent/
  agent.py      the ReAct loop (LOOPS registry)         <- Task 4 subclasses it
  policies.py   what is sent to the model (POLICIES)    <- Task 1 adds policies
  memory.py     what survives a task (MEMORIES)         <- Task 2 adds backends
  tools.py      the tools and their containment
  checks.py     workspaces and success checks
  runner.py     the CLI that runs a suite
```

You don't edit these files. Your code goes into your own modules in the task folders of the
submission (see [Your own code](#your-own-code)).

## Running it

```bash
python -m mini_agent.runner explore  --policy full_replay --runs 3
python -m mini_agent.runner sequence --memory none --limit 3
python -m mini_agent.runner bench    --loop react --model fake      # fake model: free, for debugging
```

Useful options: `--limit N`, `--tasks id1,id2`, `--runs N`, `--max-steps N`, `--model`,
`--context-limit N` (context window in tokens; default 8000 for explore, none otherwise),
`--cache-mode off` (bypass the response cache), `--run-dir DIR` (separate directory, e.g. for parallel
runs), `--extra-modules task1_short_term/policies.py` (load your own module so its classes register;
several separated by commas), `--policy-options '{"keep_last": 6}'`, `--memory-options`,
`--loop-options '{"attempts": 3}'` (keyword arguments for your class), `--out`.

Every run writes to `runs/<label>_<timestamp>_runN/`:

| File | Content |
|---|---|
| `<task>/llm.jsonl` | every request and response, with per-message token counts |
| `<task>/result.json` | steps, tokens, peak context, stop reason, check result |
| `<task>/notes.md` | the agent's scratchpad (outside the context) |
| `workspace*/` | the repository the agent worked on |
| `memory_dump.json` | what the memory backend kept |

and a results file under `results/` with one row per task and run.

## The seams

**Context policy (Task 1).** Before every call the agent asks the policy which messages to send:

```python
class MyPolicy(ContextPolicy):
    name = "my_policy"

    def prepare(self, messages: list[Message], step: int) -> list[Message]:
        return [m for m in messages if ...]   # what goes to the model

    def stats(self) -> dict:
        return {"policy": self.name}          # ends up in result.json
```

- `Message.kind` is one of `system`, `memory`, `task`, `assistant`, `observation`, `summary`.
  That is what lets you measure where your context budget goes.
- Returning a filtered list only changes this call. Modifying `messages` in place (`messages[:] = ...`)
  changes the history for good; that is what compaction does.
- Observation shaping (P2) fits into this seam too: return shortened copies of the `observation` messages
  (`dataclasses.replace(m, content=...)`), or shorten them in place. You don't need to change `tools.py`.
- Careful: an assistant message with tool calls and the matching tool results belong together.
  Cut along step boundaries (`Message.step`), not between them.
- A step is one model call, not one tool call: `gpt-6-luna` often makes several tool calls in one step
  (1.2–1.7 on average on explore, up to 12 parallel `read_file` calls). "The last k steps" can therefore be
  much bigger than k observations, and a single step can exceed the explore window on its own.
- `self.ctx` gives you the LLM (for a summary call), the notes file and the log.

**Memory backend (Task 2).** `start_task` returns text that is put into the context, `observe`
sees every step, `finish_task` is where you usually decide what to write, `dump` is submitted.

**Loop (Task 4).** Subclass `Agent`. `prepare_step(step)` runs before every step; overriding
`run()` lets you do attempts, plans and everything else: each call of `super().run(task)` is one attempt
with a fresh context (set `self.max_steps` per attempt to split the budget). Parameters of your loop come
from `--loop-options` as keyword arguments of its `__init__`. For loops with several attempts on the same
workspace (retries, cascade, Reflexion), use `checks.snapshot_workspace(self.tools.root)` and
`checks.restore_workspace(...)`: a hand-written restore that rewrites the files loses the executable bit of
`run_checks.sh`, and then a project test fails on every attempt after the first.

## Your own code

Your policies, memory backends and loops go into your own modules in the task folders of the
submission, e.g. `task1_short_term/policies.py`, `task2_long_term/memory.py`,
`task4_agent_types/loops.py`. Import what you need from `mini_agent` and register your classes at
the end of your module:

```python
from mini_agent.policies import POLICIES, ContextPolicy, Message   # the registry itself, not a copy of it

class MyPolicy(ContextPolicy):
    ...

POLICIES["my_policy"] = MyPolicy      # or MEMORIES[...], LOOPS[...]
```

Then load your module with `--extra-modules` (several separated by commas):

```bash
python -m mini_agent.runner explore --policy my_policy --extra-modules task1_short_term/policies.py
```

## Debugging with the fake model

`--model fake` replays a scripted agent trajectory per task. It starts the script again when a
request has no history yet (a loop that makes a new attempt). On explore, the scripted trajectory
reads many files: with full replay it runs into the 8000-token window (`stop=context_limit`), with
a working context policy it gets through. That is a free first test for Task 1. Like the gateway, the fake
rejects a request in which a tool result is separated from its tool call (`400`). Calls that your own code makes
**without tools** (a compaction summary, a memory extraction, a memory router, a critique) are
answered from a few canned patterns in `common/fake_model.py` (`_side_call`):

| Your prompt contains | The fake answers |
|---|---|
| `NEXT STEPS:` and `LEARNINGS:` | a short summary in that format |
| `"facts"` | `{"facts": [{"text": ..., "evidence": ...}, ...]}` |
| `"operation"` | `{"operation": "ADD/UPDATE/NOOP", "target_id": ..., "text": ...}` for entries listed as `[id] text` |
| `numbered plan` / `critique` | a plan / a self-critique |
| anything else | `[fake] no scripted answer for this call` |

So with the fake model your parser must survive an answer it can't use. If you want meaningful
fake answers, use these markers in your prompts. Either way, test the real behaviour with a real model.

## Budgets

`--max-steps` (default 30) and `--max-prompt-tokens` (default 400k, summed over all calls) end a run.
`--context-limit` is the size of a single request: a call whose context (as counted in the log) would
exceed it is not sent, and the run ends. The explore suite uses 8000 tokens by default, so that the
naive agent actually runs out of room (Task 1). The stop reason is in `result.json`: `submitted`,
`max_steps`, `token_budget`, `context_limit` or `no_tool_call` (and `error` in the results file if the task
crashed). The request that did not fit is not sent, but it is logged in `llm.jsonl` as `"type": "refused"`
with its per-message token counts, so you can break down the call that hit the limit.

Token counts in the log (`message_tokens`, `tools_tokens`, the 8000-token window) are local tiktoken
estimates. The gateway bills its own count (`usage.prompt_tokens`), which differs (the first call of a
task: ~1,050 local vs. ~630 billed). For costs, scale the per-message estimates to the billed tokens.
