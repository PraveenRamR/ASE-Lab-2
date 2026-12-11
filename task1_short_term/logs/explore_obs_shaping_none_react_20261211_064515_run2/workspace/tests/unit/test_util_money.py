"""Tests for lumen.util.money."""

from lumen.util.money import format_cents, to_cents


def test_to_cents():
    assert to_cents("12,50") == 1250
    assert to_cents("7") == 700


def test_format_cents():
    assert format_cents(1250) == "12,50"
