"""Tests for offset_count."""

from lumen.transforms.offset_count import OffsetCount


def test_offset_count_applies():
    stage = OffsetCount()
    assert stage.apply([{'count': 4, 'id': 1}, {'count': 12, 'id': 2}]) == [{'count': 9, 'id': 1}, {'count': 17, 'id': 2}]


def test_offset_count_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("offset_count") is OffsetCount
