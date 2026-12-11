"""Tests for validation rules."""

from lumen.validation.rules import required_fields, validate_all


def test_required_fields():
    assert required_fields({"a": 1}, ["a", "b"]) == ["b"]


def test_validate_all():
    assert validate_all([{"a": 1}, {}], ["a"]) == ["record 1: missing a"]
