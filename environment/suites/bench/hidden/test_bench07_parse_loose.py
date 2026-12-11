from datetime import date

from lumen.util.dates import parse_loose


def test_german_format():
    assert parse_loose("25.12.2026") == date(2026, 12, 25)


def test_iso_still_works():
    assert parse_loose("2026-12-25") == date(2026, 12, 25)
