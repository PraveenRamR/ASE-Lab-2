"""Tests for a text helper. The transform of this module is not covered yet."""

from lumen.util.text import to_str


def test_to_str_handles_none():
    assert to_str(None) == ""
