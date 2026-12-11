"""Tests for scale_count."""

from lumen.transforms.scale_count import ScaleCount


def test_scale_count_applies():
    stage = ScaleCount()
    assert stage.apply([{'count': 4, 'id': 1}, {'count': 12, 'id': 2}]) == [{'count': 8.0, 'id': 1}, {'count': 24.0, 'id': 2}]


def test_scale_count_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("scale_count") is ScaleCount
