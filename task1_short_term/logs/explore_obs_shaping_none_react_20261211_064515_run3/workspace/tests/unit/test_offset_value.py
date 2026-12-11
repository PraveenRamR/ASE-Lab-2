"""Tests for offset_value."""

from lumen.transforms.offset_value import OffsetValue


def test_offset_value_applies():
    stage = OffsetValue()
    assert stage.apply([{'value': 4, 'id': 1}, {'value': 12, 'id': 2}]) == [{'value': 9, 'id': 1}, {'value': 17, 'id': 2}]


def test_offset_value_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("offset_value") is OffsetValue
