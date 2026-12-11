# The Lab 2 environment

Everything the agent works on. Do not edit `lumen/` directly: the runner always creates a
fresh copy of it as the workspace for a task.

| Path | Content |
|---|---|
| `lumen/` | the project (~130 files): a small record pipeline library |
| `suites/explore/` | 7 long-horizon questions; `answers.json` holds the expected answers |
| `suites/sequence/` | 6 ordered tasks in the same project; `hidden/` holds the checks |
| `suites/bench/` | 10 bug-fixing tasks; `hidden/` holds the checks, `tasks.json` the seeded bug |
| `apply_change.py` | replaces the check runner (used by the sequence suite after task 3) |

## Conventions inside lumen

They are discoverable, but not written down in one place. That is on purpose: your agent has
to find them, and in Task 2 it should remember them.

## Suites

**explore** – questions about the repository with a single correct answer (a set of strings).
The agent answers with the `submit` tool. A run counts as successful if the set matches
exactly; the runner also reports precision, recall and F1 so you can see near misses.
The suite runs with a simulated context window of 8000 tokens (`--context-limit`): a call that
would not fit ends the run with `stop=context_limit`.

**sequence** – six tasks in a fixed order in the same workspace. Before task 4 the runner
applies `apply_change.py`, which changes a convention the agent has already learned.
A task counts as successful if the hidden check AND the project's own checks pass.

**bench** – ten bug-fixing tasks, from one-line fixes to bugs with edge cases the report does not mention. Each task starts from a fresh copy of lumen with one bug
applied. The `feedback` field says how much signal the task gives you:
`failing-test` (a test in the repository fails), `issue-only` (nothing fails, only a report),
`misleading` (something fails far away from the actual bug). A task counts as successful if
the hidden check passes and the repository's own tests still pass.

The hidden checks live outside the workspace, so the agent cannot read or edit them.
