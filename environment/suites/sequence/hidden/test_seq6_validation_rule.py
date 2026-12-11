"""Hidden check for seq6."""

from lumen.validation.rules import numeric_fields


def test_numeric_fields():
    assert numeric_fields({"a": 1, "b": "x"}, ["a", "b", "c"]) == ["b", "c"]
    assert numeric_fields({"a": 1.5}, ["a"]) == []
