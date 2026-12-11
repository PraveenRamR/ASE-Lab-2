"""Tests for clip_max_weight."""

from lumen.transforms.clip_max_weight import ClipMaxWeight


def test_clip_max_weight_applies():
    stage = ClipMaxWeight()
    assert stage.apply([{'weight': 4, 'id': 1}, {'weight': 12, 'id': 2}]) == [{'weight': 4, 'id': 1}, {'weight': 12, 'id': 2}]


def test_clip_max_weight_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("clip_max_weight") is ClipMaxWeight
