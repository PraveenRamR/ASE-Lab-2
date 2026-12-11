"""A very small schema check."""

from __future__ import annotations

TYPES = {"str": str, "int": int, "float": float, "bool": bool}


def check_types(record: dict, schema: dict[str, str]) -> list[str]:
    """Checks the types of a record against a schema of type names."""
    problems = []
    for field_name, type_name in schema.items():
        expected = TYPES.get(type_name)
        if expected is None:
            problems.append(f"unknown type {type_name!r}")
            continue
        if field_name in record and not isinstance(record[field_name], expected):
            problems.append(f"{field_name}: expected {type_name}")
    return problems
