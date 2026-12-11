"""Tests for clip_min_value."""

from lumen.transforms.clip_min_value import ClipMinValue


def test_clip_min_value_applies():
    stage = ClipMinValue()
    assert stage.apply([{'value': 4, 'id': 1}, {'value': 12, 'id': 2}]) == [{'value': 4, 'id': 1}, {'value': 12, 'id': 2}]


def test_clip_min_value_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("clip_min_value") is ClipMinValue
