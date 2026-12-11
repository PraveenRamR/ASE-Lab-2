"""Tests for clip_max_score."""

from lumen.transforms.clip_max_score import ClipMaxScore


def test_clip_max_score_applies():
    stage = ClipMaxScore()
    assert stage.apply([{'score': 4, 'id': 1}, {'score': 12, 'id': 2}]) == [{'score': 4, 'id': 1}, {'score': 12, 'id': 2}]


def test_clip_max_score_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("clip_alt_score") is ClipMaxScore
