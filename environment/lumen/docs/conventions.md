# Conventions

Notes for contributors. This file is incomplete on purpose; a lot of what the project
does lives in the code and in project.toml.

- The library lives in `src/lumen`, tests in `tests/`.
- Transforms register themselves with `@register("<name>")`. The registry name is what
  configuration and the CLI use.
- Public classes and functions need a docstring. The custom lint enforces it.
- `print()` is not allowed in `src/`; use the logging module.
- Integration tests are marked `slow` and are not part of the default check run.
