"""Tests for drop_field_value."""

from lumen.transforms.drop_field_value import DropFieldValue


def test_drop_field_value_applies():
    stage = DropFieldValue()
    assert stage.apply([{'value': 4, 'id': 1}, {'value': 12, 'id': 2}]) == [{'id': 1}, {'id': 2}]


def test_drop_field_value_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("drop_field_value") is DropFieldValue
