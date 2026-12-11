"""Tests for tag_value."""

from lumen.transforms.tag_value import TagValue


def test_tag_value_applies():
    stage = TagValue()
    assert stage.apply([{'value': 4, 'id': 1}, {'value': 12, 'id': 2}]) == [{'value': 4, 'id': 1, 'tag': 'lumen'}, {'value': 12, 'id': 2, 'tag': 'lumen'}]


def test_tag_value_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("tag_value") is TagValue
