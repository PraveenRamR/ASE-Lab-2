[Compacted at step 18, #1]
NEXT STEPS:
1. Continue with the original task; its request is not included in the available transcript.
2. Use the configuration and lint details below if they are relevant to that task.

LEARNINGS:
- `project.toml` configures `[lumen.lint]`: `forbid_print = true`, `require_docstrings = true`, and `max_line_length = 120`; validation is non-strict with `max_errors = 25`, and legacy coercion is disabled.
- `src/lumen/core/config.py` provides `project_root()`, `Config`, and `get_config()`. Config keys are accessed with dotted paths such as `io.csv_delimiter`.
- `src/lumen/core/pipeline.py` uses `config.get("pipeline.default_stages", [])` to choose default stages.
- `tools/lint.py` reads lint settings through `get_config()`; `check_file()` is the lint-checking function.

--- previous notes ---
