"""Registry of all pipeline stages.

Stages register themselves with the @register("<name>") decorator. The name is what
project.toml and the CLI use; it does not have to match the module name.
"""

from __future__ import annotations

_STAGES: dict[str, type] = {}


def register(name: str):
    """Registers a stage class under `name`."""

    def decorator(cls):
        """Registers `cls` and returns it unchanged."""
        if name in _STAGES:
            raise ValueError(f"stage {name!r} is already registered")
        _STAGES[name] = cls
        cls.registry_name = name
        return cls

    return decorator


def get_stage(name: str) -> type:
    """Returns the stage class registered under `name`."""
    if name not in _STAGES:
        raise KeyError(f"unknown stage {name!r}")
    return _STAGES[name]


def registered_names() -> list[str]:
    """All registered stage names, sorted."""
    return sorted(_STAGES)
