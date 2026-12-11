"""Tests for default_fill_value."""

from lumen.transforms.default_fill_value import DefaultFillValue


def test_default_fill_value_applies():
    stage = DefaultFillValue()
    assert stage.apply([{'value': 4, 'id': 1}, {'value': 12, 'id': 2}]) == [{'value': 4, 'id': 1}, {'value': 12, 'id': 2}]


def test_default_fill_value_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("default_alt_value") is DefaultFillValue
