"""Tests for clip_min_score."""

from lumen.transforms.clip_min_score import ClipMinScore


def test_clip_min_score_applies():
    stage = ClipMinScore()
    assert stage.apply([{'score': 4, 'id': 1}, {'score': 12, 'id': 2}]) == [{'score': 4, 'id': 1}, {'score': 12, 'id': 2}]


def test_clip_min_score_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("clip_min_score") is ClipMinScore
