"""Tests for tag_count."""

from lumen.transforms.tag_count import TagCount


def test_tag_count_applies():
    stage = TagCount()
    assert stage.apply([{'value': 4, 'id': 1}, {'value': 12, 'id': 2}]) == [{'value': 4, 'id': 1, 'tag': 'lumen'}, {'value': 12, 'id': 2, 'tag': 'lumen'}]


def test_tag_count_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("tag_count") is TagCount
