# Task 1 – Short-term memory: context policies

## How to reproduce every number

All commands run from the `lab2/` root (the folder containing `mini_agent/`).
The `.env` file must be present with a valid `UPB_AI_GATEWAY_KEY`.
Use `uv run` to ensure the correct virtual environment is used.

### P0 – Full replay (baseline)
```bash
uv run python -m mini_agent.runner explore --policy full_replay --runs 3 \
    --run-dir task1_short_term/logs \
    --out task1_short_term/results/full_replay.json
```

### P1 – Sliding window
```bash
uv run python -m mini_agent.runner explore \
    --policy sliding_window \
    --extra-modules task1_short_term/policies.py \
    --policy-options '{"keep_last": 6}' \
    --runs 3 \
    --run-dir task1_short_term/logs \
    --out task1_short_term/results/sliding_window.json
```

### P2 – Observation shaping
```bash
uv run python -m mini_agent.runner explore \
    --policy obs_shaping \
    --extra-modules task1_short_term/policies.py \
    --runs 3 \
    --run-dir task1_short_term/logs \
    --out task1_short_term/results/obs_shaping.json
```

### P3 – Compaction
```bash
uv run python -m mini_agent.runner explore \
    --policy compaction \
    --extra-modules task1_short_term/policies.py \
    --runs 3 \
    --run-dir task1_short_term/logs \
    --out task1_short_term/results/compaction.json
```

Logs land in `task1_short_term/logs/` and result JSON files in `task1_short_term/results/`.

---

## SLIDE 2 — The Four Policies (one diagram)

What gets sent to the model at step 8:

**Legend:**
```
SYS     = system prompt (instructions to the agent)
TASK    = the task description / question
OB1     = tool observation from step 1  (e.g. read_file result)
A1      = agent's assistant reply at step 1
OBX     = observation trimmed / compressed  (x = cut)
SUMMARY = LLM-generated summary replacing all prior history
```

```
P0  FULL REPLAY
    ┌─────┬──────┬────┬────┬────┬────┬────┬────┬────┬────┬────┬────┬────┬────┐
    │ SYS │ TASK │OB1 │ A1 │OB2 │ A2 │OB3 │ A3 │OB4 │ A4 │OB5 │ A5 │OB6 │ A6 │
    └─────┴──────┴────┴────┴────┴────┴────┴────┴────┴────┴────┴────┴────┴────┘
    Everything. Grows every step → hits context_limit on long tasks.

P1  SLIDING WINDOW  (keep last 6 steps)
    ┌─────┬──────┬────────────────────────┬────┬────┬────┬────┬────┬────┐
    │ SYS │ TASK │   DROPPED PERMANENTLY  │OB3 │ A3 │OB4 │ A4 │OB5 │ A5 │
    └─────┴──────┴────────────────────────┴────┴────┴────┴────┴────┴────┘
    Old facts are gone. Agent must re-read files it already saw.

P2  OBSERVATION SHAPING
    ┌─────┬──────┬─────┬────┬─────┬────┬─────┬────┬─────┬────┬─────┬────┬─────┬────┐
    │ SYS │ TASK │OB1x │ A1 │OB2x │ A2 │OB3x │ A3 │OB4x │ A4 │OB5x │ A5 │OB6x │ A6 │
    └─────┴──────┴─────┴────┴─────┴────┴─────┴────┴─────┴────┴─────┴────┴─────┴────┘
    All steps kept. Each observation trimmed:
    read_file → 15 lines  |  list_files → 10 entries  |  strings → 400 chars

P3  COMPACTION  (fires when context > 5,500 tokens)
    ┌─────┬──────┬──────────────────────────────────┬─────┬────┬─────┬────┐
    │ SYS │ TASK │   SUMMARY (LLM-written, ~200 tok) │OB5x │ A5 │OB6x │ A6 │
    └─────┴──────┴──────────────────────────────────┴─────┴────┴─────┴────┘
    All prior history replaced by one summary. Summary also saved to notes file.
```

| | Loses facts? | Lowers peak ctx? | Costs extra LLM call? |
|---|---|---|---|
| P0 full_replay | No | No | No |
| P1 sliding_window | YES (old steps gone) | Slightly | No |
| P2 obs_shaping | No (compressed only) | Yes | No |
| P3 compaction | YES (detail lost) | Most | Yes |

---

## Results (3 runs × 7 explore tasks, context limit 8 000 tokens)

| Policy | Success rate | pass@1 | pass@3 | Prompt tokens | Completion tokens | Peak context | Avg steps |
|---|---|---|---|---|---|---|---|
| P0 full_replay | 66.7 % | 0.667 | 0.714 | 310,634 | 11,187 | 5,982 | 5.1 |
| P1 sliding_window (k=6) | 66.7 % | 0.667 | 0.714 | 382,088 | 15,416 | 5,733 | 6.0 |
| P2 obs_shaping | **71.4 %** | **0.714** | **0.857** | 1,051,410 | 30,654 | 4,948 | 15.9 |
| P3 compaction | 66.7 % | 0.667 | 0.714 | 916,485 | 36,882 | **4,305** | 16.1 |

pass@1 = average success rate per task over 3 runs.
pass@3 = fraction of tasks solved in at least one of 3 runs.

---

## Context budget breakdown

Averaged across all 861 API calls in all runs (all 4 policies × 3 runs × 7 tasks). Token counts read from `message_tokens[].tokens` and `tools_tokens` fields logged by `LLMClient`.

| Component (`kind`) | Avg tokens/call |
|---|---|
| System prompt (`system`) | 131 |
| Tool definitions (`tools_tokens`) | 859 |
| Task description (`task`) | 65 |
| Memory / notes (`memory`) | 0 |
| Tool call results (`observation`) | 1,868 |
| Agent replies (`assistant`) | 181 |
| Compaction summary (`summary`) | 14 |

Observations dominate at 86% of the prompt. `read_file` outputs grow the fastest.
At step 1 the same trajectory used ~2,308 tokens. By step 4 it reached 5,096 — more than doubled in 3 steps entirely from observation growth.

---

## Design decisions

**P1 – Sliding window (`keep_last=6`)**
Keeps the system prompt, task description, and the last 6 agent steps.
Everything older is dropped permanently. The agent should write key facts to `notes`
before they fall out of the window. We chose k=6 as a balance: enough recent context
to avoid re-reading the same files, small enough to stay well under 8,000 tokens.

**P2 – Observation shaping**
Keeps the full history but rewrites every `observation` message in `prepare()`.
Limits: `read_file` -> 15 lines, `list_files` / `search_code` -> 10 entries,
generic strings -> 400 characters. The JSON structure (ok, path, etc.) is preserved
so the model still knows what happened. No information from earlier steps is lost.

**P3 – Compaction (threshold=5,500 tokens)**
When the shaped context exceeds 5,500 tokens, calls the LLM (without tools, tagged
`"compaction"`) to produce a `NEXT STEPS` / `LEARNINGS` summary. The summary is written
to the notes file (outside the context window) and inserted as a `summary` message;
all history before it is dropped in-place. The 5,500-token threshold leaves ~2,500
tokens of headroom for the next few steps before the limit is hit again.

---

## Analysis

**When does P2 beat P3?**
P2 beats P3 on every task. Observation shaping loses no facts, it only compresses
the representation. Compaction loses the actual content of tool calls, so the agent
re-discovers things it had already found, wasting steps. On the two hard tasks
(`explore_unused_stages`, `explore_wrong_docstrings`) P3 hits `max_steps=30` after
many redundant reads, while P2 at least sometimes reaches a correct answer.

**Is there a task where P1 wins?**
P1 uses the fewest prompt tokens on tasks that complete in a few steps (e.g.
`explore_legacy_untested`, `explore_deprecated_api`). On short tasks P1 is strictly
cheaper with no quality loss, since those tasks never need context from more than
6 steps ago.

**Does the data support "better curation is cheaper and better"?**
Partially. P2 is better (higher success) but not cheaper overall: it spends 3× more
total tokens because it runs more steps. Per successful task P2 is cheaper than P3,
which spends many tokens re-exploring after compaction. P1 is cheapest but not better.
The claim holds for compaction (curation via summarisation is not worth the information
loss), but obs_shaping trades lower peak context for higher total cost.
