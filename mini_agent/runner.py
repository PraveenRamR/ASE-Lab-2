"""Runs a suite with a given configuration and writes a results file.

    python -m mini_agent.runner explore  --policy full_replay --runs 3
    python -m mini_agent.runner sequence --memory none --runs 2
    python -m mini_agent.runner bench    --loop react --limit 3

Every run gets its own directory under runs/ with the LLM log, the notes file, the workspace
and the memory dump. The results file collects one row per task and run.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from common.llm_client import LLMClient

from mini_agent import checks
from mini_agent.agent import LOOPS
from mini_agent.memory import MEMORIES, save_dump
from mini_agent.policies import POLICIES, PolicyContext
from mini_agent.tools import Tools

ROOT = Path(__file__).resolve().parent.parent
# The explore suite simulates a small context window, so that long trajectories run out of room.
DEFAULT_CONTEXT_LIMIT = 8_000
# Folders that hold no code of the agent (outputs, caches, the environment the agent works on).
NOT_CODE = {".venv", ".git", "__pycache__", ".llm_cache", "runs", "results", "logs", "environment"}


def code_fingerprint(skip: Path | None = None) -> str:
    """Hash of every .py file in the lab folder: the provided agent and your own code.

    It is part of the cache key, so after a code change the cache never answers with the old behaviour.
    Run directories and the agent's workspaces (copies of lumen, also inside copied logs) are not code."""
    skip = skip.resolve() if skip else None
    digest = hashlib.sha1()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames
                             if d not in NOT_CODE and not d.startswith((".", "workspace"))
                             and (Path(dirpath) / d).resolve() != skip)
        for filename in sorted(f for f in filenames if f.endswith(".py")):
            path = Path(dirpath) / filename
            digest.update(path.relative_to(ROOT).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()[:8]


def import_extra_module(spec: str) -> None:
    """Imports a module so its policies/memories/loops register: a module name (task1.policies) or a
    file (task1/policies.py), relative to the lab folder or the current directory."""
    if spec.endswith(".py") or "/" in spec or os.sep in spec:
        path = Path(spec).expanduser()
        if not path.is_absolute() and not path.is_file():
            path = ROOT / spec
        path = path.resolve()
        if not path.is_file():
            raise SystemExit(f"--extra-modules: file not found: {spec}")
        try:
            spec = ".".join(path.relative_to(ROOT).with_suffix("").parts)
        except ValueError:  # a file outside the lab folder
            sys.path.insert(0, str(path.parent))
            spec = path.stem
    try:
        importlib.import_module(spec)
    except ModuleNotFoundError as exc:
        if exc.name != spec.split(".")[0] and exc.name != spec:
            raise  # the module was found, but it imports something that is missing
        raise SystemExit(f"--extra-modules: no module {spec!r} in {ROOT} (give a module name or a .py file)")


EXAMPLE_MODULES = {"policy": ("POLICIES", "mini_agent.policies", "task1_short_term/policies.py"),
                   "memory": ("MEMORIES", "mini_agent.memory", "task2_long_term/memory.py"),
                   "loop": ("LOOPS", "mini_agent.agent", "task4_agent_types/loops.py")}


def lookup(registry: dict, kind: str, name: str, extra_modules: str):
    """The registered class for --policy/--memory/--loop, or an error that says what is missing."""
    if name in registry:
        return registry[name]
    registry_name, home, example = EXAMPLE_MODULES[kind]
    if not extra_modules.strip():
        hint = f"Did you forget --extra-modules {example}?"
    else:
        hint = (f"Your --extra-modules ({extra_modules}) did not register it. End your module with "
                f"{registry_name}[\"{name}\"] = YourClass, with {registry_name} imported from {home} "
                f"(not a copy of that file).")
    raise SystemExit(f"Unknown {kind} {name!r} (registered: {', '.join(sorted(registry))}). {hint}")


def run_task(task, workspace, run_dir, args, memory, loop_class, policy_class) -> dict:
    os.environ["LAB2_FAKE_WORKSPACE"] = str(workspace)  # only used by the fake model
    task_dir = run_dir / task["id"]
    task_dir.mkdir(parents=True, exist_ok=True)
    llm = LLMClient(model=args.model, log_path=task_dir / "llm.jsonl", cache_mode=args.cache_mode,
                    cache_salt=f"{args.cache_salt}|{task['id']}", run_id=f"{run_dir.name}/{task['id']}")
    tools = Tools(workspace=workspace, notes_path=task_dir / "notes.md")
    policy = policy_class(PolicyContext(llm=llm, notes_read=lambda: tools._notes_read().output["notes"],
                                        notes_write=lambda text: tools._notes_write(text), log=llm.log),
                          **json.loads(args.policy_options))
    agent = loop_class(llm=llm, tools=tools, policy=policy, memory=memory, max_steps=args.max_steps,
                       max_prompt_tokens=args.max_prompt_tokens, context_limit=args.context_limit,
                       **json.loads(getattr(args, "loop_options", "{}") or "{}"))
    result = agent.run(task)

    if args.suite == "explore":
        result.check = checks.check_explore(task["id"], result.submitted)
    elif args.suite == "sequence":
        result.check = checks.check_sequence(task, workspace)
    else:
        result.check = checks.check_bench(task, workspace)

    row = result.as_dict()
    row["success"] = bool(result.check.get("success"))
    replayed = f"  [{row['cache_hits']}/{row['calls']} calls replayed from .llm_cache]" if row["cache_hits"] else ""
    print(f"    {task['id']:<28} {'OK ' if row['success'] else 'FAIL'} "
          f"steps={row['steps']:<3} tokens={row['prompt_tokens'] + row['completion_tokens']:<8} "
          f"peak_ctx={row['peak_context_tokens']:<7} stop={row['stop_reason']}{replayed}", flush=True)
    (task_dir / "result.json").write_text(json.dumps(row, indent=2, default=str), encoding="utf-8")
    return row


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("suite", choices=["explore", "sequence", "bench"])
    parser.add_argument("--policy", default="full_replay", help=f"one of: {', '.join(POLICIES)}")
    parser.add_argument("--policy-options", default="{}", help='JSON, e.g. \'{"keep_last": 6}\'')
    parser.add_argument("--memory", default="none", help=f"one of: {', '.join(MEMORIES)}")
    parser.add_argument("--memory-options", default="{}")
    parser.add_argument("--loop", default="react", help=f"one of: {', '.join(LOOPS)}")
    parser.add_argument("--loop-options", default="{}", help='JSON for your loop class, e.g. \'{"attempts": 3}\'')
    parser.add_argument("--model", default=None, help="gateway model, or 'fake' for the local fake model")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--limit", type=int, help="only the first N tasks")
    parser.add_argument("--tasks", help="comma-separated task ids")
    parser.add_argument("--max-steps", type=int, default=30)
    parser.add_argument("--max-prompt-tokens", type=int, default=400_000)
    parser.add_argument("--context-limit", type=int, default=None,
                        help="context window in tokens; a call that would not fit ends the run "
                             f"(default: {DEFAULT_CONTEXT_LIMIT} for explore, no limit for the other suites)")
    parser.add_argument("--cache-mode", default="read_write", choices=["read_write", "read_only", "write_only", "off"])
    parser.add_argument("--cache-salt", default="", help="change it to force fresh model calls")
    parser.add_argument("--out", type=Path,
                        help="results file (default: results/<suite>_<policy>_<memory>_<loop>_<timestamp>.json)")
    parser.add_argument("--run-dir", type=Path, default=ROOT / "runs")
    parser.add_argument("--extra-modules", default="",
                        help="comma-separated modules to import first, so their policies/memories/loops register")
    args = parser.parse_args()
    if args.context_limit is None and args.suite == "explore":
        args.context_limit = DEFAULT_CONTEXT_LIMIT

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    for module_name in [m.strip() for m in args.extra_modules.split(",") if m.strip()]:
        import_extra_module(module_name)

    tasks = checks.load_tasks(args.suite)
    if args.tasks:
        wanted = {t.strip() for t in args.tasks.split(",")}
        tasks = [t for t in tasks if t["id"] in wanted]
    if args.limit:
        tasks = tasks[: args.limit]
    if args.suite == "bench":
        for task in tasks:
            task["prompt"] = checks.bench_prompt(task)

    policy_class = lookup(POLICIES, "policy", args.policy, args.extra_modules)
    memory_class = lookup(MEMORIES, "memory", args.memory, args.extra_modules)
    loop_class = lookup(LOOPS, "loop", args.loop, args.extra_modules)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    label = f"{args.suite}_{args.policy}_{args.memory}_{args.loop}"
    # a timestamp in the default name: re-running a configuration never overwrites earlier results
    out = args.out or ROOT / "results" / f"{label}_{stamp}.json"
    rows: list[dict] = []
    started = time.time()
    # The cache key contains the configuration and the code: two policies that send the same request don't share
    # answers, and neither does a policy before and after you changed it. Re-running unchanged code does.
    config_id = hashlib.sha1(json.dumps([label, args.policy_options, args.memory_options, args.loop_options,
                                         args.model, args.max_steps,
                                         args.context_limit, args.extra_modules,
                                         code_fingerprint(skip=Path(args.run_dir))]).encode()
                             ).hexdigest()[:8]
    salt = args.cache_salt

    for run_index in range(1, args.runs + 1):
        run_dir = Path(args.run_dir) / f"{label}_{stamp}_run{run_index}"
        run_dir.mkdir(parents=True, exist_ok=True)
        args.cache_salt = f"{config_id}|{salt}|run{run_index}" if salt else f"{config_id}|run{run_index}"
        memory = memory_class(store_dir=run_dir / "memory", llm=LLMClient(model=args.model,
                                                                         log_path=run_dir / "memory_llm.jsonl",
                                                                         cache_mode=args.cache_mode,
                                                                         cache_salt=f"{args.cache_salt}|memory"),
                              **json.loads(args.memory_options))
        print(f"  run {run_index}/{args.runs} -> {run_dir}", flush=True)

        workspace = None
        if args.suite == "sequence":
            workspace = checks.fresh_workspace(run_dir / "workspace")

        for index, task in enumerate(tasks, start=1):
            if args.suite == "sequence" and task.get("apply_change_before"):
                checks.apply_change(workspace)
                print("    --- the project changed its check runner ---", flush=True)
            if args.suite == "explore":
                workspace = checks.fresh_workspace(run_dir / "workspace")
            if args.suite == "bench":
                workspace = checks.fresh_workspace(run_dir / f"workspace_{task['id']}")
                checks.apply_bug(workspace, task["bug"])

            try:
                row = run_task(task, workspace, run_dir, args, memory, loop_class, policy_class)
            except Exception as exc:  # e.g. the gateway stays down: record the task as failed, keep going
                print(f"    {task['id']:<28} ERROR {type(exc).__name__}: {str(exc)[:200]}", flush=True)
                row = {"task_id": task["id"], "success": False, "stop_reason": "error", "error": repr(exc)[:500],
                       "steps": 0, "prompt_tokens": 0, "completion_tokens": 0, "peak_context_tokens": 0}
            row.update({"run": run_index, "suite": args.suite, "policy": args.policy, "memory": args.memory,
                        "loop": args.loop, "model": args.model or "default", "order": index})
            rows.append(row)
            write_results(out, args, label, tasks, rows, started, finished=False)  # after every task

        save_dump(memory, run_dir / "memory_dump.json")

    summary = write_results(out, args, label, tasks, rows, started, finished=True)
    print(f"\n{json.dumps(summary, indent=2)}\nresults: {out}")
    if summary["cache_hits"]:
        print(f"\nNote: {summary['cache_hits']} of {summary['calls']} model calls were replayed from .llm_cache "
              "(same code, configuration and run index as an earlier run): free, but not a new measurement, "
              "and their wall-clock times are not real. Add --cache-mode off for fresh runs.")


def write_results(out: Path, args, label: str, tasks: list, rows: list[dict], started: float, finished: bool) -> dict:
    """Writes the results file. Called after every task, so a crash or Ctrl+C keeps what was measured."""
    successes = sum(1 for row in rows if row["success"])
    summary = {
        "label": label, "tasks": len(tasks), "runs": args.runs, "rows": len(rows), "finished": finished,
        "success_rate": round(successes / len(rows), 3) if rows else 0.0,
        "total_prompt_tokens": sum(r["prompt_tokens"] for r in rows),
        "total_completion_tokens": sum(r["completion_tokens"] for r in rows),
        "mean_steps": round(sum(r["steps"] for r in rows) / len(rows), 2) if rows else 0,
        "wall_clock_s": round(time.time() - started, 1),
        "calls": sum(r.get("calls", 0) for r in rows),
        "cache_hits": sum(r.get("cache_hits", 0) for r in rows),  # replayed from .llm_cache: not a new measurement
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"config": vars(args), "summary": summary, "rows": rows}, indent=2, default=str),
                   encoding="utf-8")
    return summary


if __name__ == "__main__":
    main()
