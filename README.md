# Lab 2 – Agentic Software Engineering (WS 2026/27)

Starter material for Lab 2. The tasks, deadlines and grading are on the lab sheet.

## Access to the UPB AI Gateway (do this first)

You use the same gateway access as in Lab 1. If your key from Lab 1 still works, reuse it.
Otherwise (official guide: https://hilfe.uni-paderborn.de/AI-Gateway):

1. **Activate the service** (once, if you haven't in Lab 1): log in to the Service Portal https://sp.upb.de/ with your
   university account → *Benutzerverwaltung* → *Weitere Dienste* → tab *Lehre und Studium* → *KI-Chat-Oberfläche* →
   *Optionen* → *Beantragen*. The request is approved automatically.
2. **Be in the university network:** the gateway only works from the university network (e.g. eduroam on campus)
   or via the university VPN. From home, connect the VPN first: https://hilfe.uni-paderborn.de/VPN_einrichten
3. **Create a key:** open https://ai-gateway.upb.de, log in with your university account, click *API-Key erstellen*
   and copy the key (`sk-...`). Store it safely; you can't see it again.
4. Keys **expire** after some time. If calls suddenly fail with `401`, create a new key and update your `.env`.
5. The terms of use of the university's AI services apply to the API as well.

Never commit the key, never paste it into a prompt, never put it into a file you submit.

## Setup

```bash
# 0. Install uv (once, no root needed), then open a new terminal
curl -LsSf https://astral.sh/uv/install.sh | sh

# 1. Python environment (Python 3.11+)
uv sync                    # or: python -m venv .venv && pip install -r requirements.txt
uv sync --extra local      # optional: local embedding models for a memory store in Task 2 (large download)

# 2. Gateway key
cp .env.example .env       # then put your key into .env (the model names are already filled in)

# 3. Check without the gateway (free, a few seconds)
uv run python -m mini_agent.runner sequence --model fake --limit 1

# 4. Check with the gateway (in the university network or VPN; costs about $0.002)
uv run python -m mini_agent.runner sequence --limit 1
```

Run everything from this directory. Both checks print one line per task (`OK` or `FAIL`, steps,
tokens) and write a run directory under `runs/`. The fake run prints `OK`. The real run may print
`FAIL`: the setup works as long as it ends with `stop=submitted` and no error.

If you keep your work in git: `.gitignore` already excludes `.env`, `.venv/`, `.llm_cache/`, `runs/`
and `results/`. Logs you submit are copied out of `runs/` on purpose (see the lab sheet).

## Models, budget and limits

| Purpose | Model id | Cost |
|---|---|---|
| Default for all tasks (the agent, summaries, memory decisions) | `openai.gpt-6-luna` | $0.125 / 1M input tokens ($0.01 cached), $0.50 / 1M output tokens |
| Strong model, only for Task 3 (cascade, routing) | `openai.gpt-6-sol` | $2.50 / 1M input tokens ($0.20 cached), $10 / 1M output tokens (20× luna) |
| Weak model, Tasks 3 and 4 (cascade, routing, retries, loops) | `openai.gpt-4o-mini` | $0.15 / 1M input tokens ($0.075 cached), $0.60 / 1M output tokens; solves about half of the bench, ~30 s per task |
| Optional free cheap tier for a cascade in Task 3 | `hs-de.openai-gpt-oss-120b` | free, ~40 s per bench task, but fails only ~1 bench task in 10 |
| Free fallback (budget used up) | `kiconnect.qwen3.8-27b` | free, but slow: several minutes per task |
| Embeddings (only if your memory store in Task 2 uses them) | `kiconnect.qwen3-embedding-8b` | free |

- **Budget:** every student has **$20 per month** on the gateway. With `gpt-6-luna`, running one suite once costs
  about one cent (a full Task 1 evaluation, 4 policies × 7 questions × 3 runs, costs about $0.20; 2 runs cost us $0.13).
  You have plenty of room.
  `gpt-4o-mini` costs about 4× luna per bench task ($0.006 vs. $0.0015): a full Task 4 comparison with it
  (3 loops × 10 tasks × 2 runs) is about $0.40. Yes, the "weak" model is more expensive per task than luna –
  that is one of the things Task 3 is about.
  It only gets expensive with a large model: one bench task with `gpt-6-sol` costs about as much as 20 with luna.
  Use it only where Task 3 asks for a second model, and try it on `--limit 2` first. All prices: `pricing.json`
  (what the gateway bills; the vendors' list prices in Lecture 7 differ slightly).
- **Fallback:** if your budget is used up, run with `--model kiconnect.qwen3.8-27b`. It is weaker and much slower
  (a sequence task took 15 min in our test), but supports tool calling. Say in your video which runs used which model.
- **Avoid the `gwdg.*` models for evaluations:** they are throttled upstream (10 requests per 10 s) and took
  2–10 min per bench task in our test, with frequent 120-s timeouts. A full Task 4 comparison on one key took hours.
- **Cost tracking:** every call in `runs/.../llm.jsonl` has `usage.cost_usd` (as billed by the gateway) and
  `usage.cached_prompt_tokens` next to the token counts. Calls of a memory backend are in the run-level
  `memory_llm.jsonl`, not in the per-task logs and not in `result.json`: count them too.
- **Rate limits:** 100 requests per minute, 2M tokens per minute per key. One runner stays far below this.
  Running several suites in parallel on one key is fine up to ~5 processes; beyond that you hit the limit. Spread
  long evaluations over the keys of your group. `LLMClient` retries automatically on rate limits, timeouts and
  short gateway outages (`[llm_client] ... retrying ...`, also logged as `"type": "retry"`); retries cost nothing.
- **No `temperature`:** `gpt-6-luna` is a reasoning model and rejects the `temperature` parameter (`400 Unsupported
  parameter`). Don't pass it. Its output tokens include hidden reasoning tokens, so don't set `max_tokens` too low.

## What is here

| Folder | Content |
|---|---|
| `common/` | `llm_client.py` (gateway, logging, disk cache, cost data), `fake_model.py` |
| `mini_agent/` | the agent: loop, tools, context-policy seam, memory seam, suite runner — see its README |
| `environment/` | the `lumen` project and the `explore`, `sequence` and `bench` suites — see its README |
| `pricing.json` | the prices everybody calculates with in Task 3 |
| `runs/`, `results/` | created by the runner (logs, workspaces, results files) |

## Three things worth knowing before you start

**Two caches.** Identical requests are answered from `.llm_cache/` on your machine instead of the
gateway, so re-running an evaluation is free. The gateway also caches identical requests on its
side. The runner puts the configuration (suite, policy, memory, loop, options, model), your code
(every `.py` file in this folder) and the run index into the cache key and sends it to the gateway,
so `--runs 2` really means two runs, two policies never share answers, and a changed policy is never
answered with its old behaviour. Re-running exactly the same configuration with unchanged code,
however, is answered from the cache: free, in milliseconds, and identical (the runner says so in its
output). That is what you want while developing, not for the runs you measure. Use
`--cache-mode off` for those.

**The fake model.** `--model fake` replays a scripted trajectory that solves the task. It is for
debugging your policies, memory backends and loops without spending tokens. Its numbers are not
measurements, and we can see in the logs which model produced a run.

**Your numbers must be reproducible.** Everything you report comes out of the logs in `runs/`.
Submit the logs of the runs your tables are based on. The runner writes its results file
(`results/<suite>_<policy>_<memory>_<loop>_<timestamp>.json`, or `--out`) after every task, so an
interrupted run keeps what it measured (`"finished": false` in the summary). A task that fails with an
error (e.g. the gateway stays down for many minutes) is recorded with `stop_reason: "error"` and the run goes on.

## Troubleshooting

| Problem | Try this |
|---|---|
| `Command 'uv' not found` | Install uv (step 0 above) and open a new terminal, or use the venv route without uv |
| `401 Unauthorized` | Key missing in `.env`, or expired: create a new one at https://ai-gateway.upb.de |
| Connection timeout / connection refused | You are outside the university network. Connect the university VPN |
| `400 ... 'temperature' is not supported with this model` | Remove `temperature` from your own `llm.chat(...)` calls |
| An error that mentions your budget | Your $20 for this month are used up: switch to `--model kiconnect.qwen3.8-27b`, or use a teammate's key |
| A run seems to hang | A single request can take up to 2 minutes before it is retried, and the client waits up to a few minutes through a gateway outage. If it hangs much longer, stop it (Ctrl+C) and run again: finished calls come from the cache |
| Rows with `stop_reason: "error"` | That task failed after all retries (gateway down, or a model error). Re-run those tasks with `--tasks id1,id2` |
| The runner prints `calls replayed from .llm_cache` | Same code, configuration and run index as an earlier run: free, but not a new measurement. Use `--cache-mode off` for the runs you measure |
| Explore runs end with `stop=context_limit` | That is the simulated 8000-token context window of the explore suite (Task 1), not an error |
| `500 ... only supports single tool-calls at once` | That model can't do parallel tool calls (e.g. `meta-llama-3.1-8b`). Use one of the models in the table |
| Two runs started in parallel write into the same directory | Give each one its own `--run-dir` |

## Rules

- Never commit or submit your `.env` or an API key.
- No agent frameworks (LangChain, LlamaIndex, agent SDKs). Plain Python plus what is here.
- You may change `tools.py`, but say so in your README: it changes what your numbers mean.
- Every group member must be able to explain every part of the submission.
