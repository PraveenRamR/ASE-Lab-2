"""Tests for clip_min_count."""

from lumen.transforms.clip_min_count import ClipMinCount


def test_clip_min_count_applies():
    stage = ClipMinCount()
    assert stage.apply([{'count': 4, 'id': 1}, {'count': 12, 'id': 2}]) == [{'count': 4, 'id': 1}, {'count': 12, 'id': 2}]


def test_clip_min_count_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("clip_min_count") is ClipMinCount
