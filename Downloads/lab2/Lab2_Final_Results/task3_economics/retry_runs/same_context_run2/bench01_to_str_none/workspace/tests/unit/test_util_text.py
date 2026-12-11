"""Tests for lumen.util.text."""

from lumen.util.text import slugify, to_str


def test_to_str():
    assert to_str(None) == ""
    assert to_str(3) == "3"


def test_slugify():
    assert slugify("Hello World") == "hello-world"
