"""Tests for offset_score."""

from lumen.transforms.offset_score import OffsetScore


def test_offset_score_applies():
    stage = OffsetScore()
    assert stage.apply([{'score': 4, 'id': 1}, {'score': 12, 'id': 2}]) == [{'score': 9, 'id': 1}, {'score': 17, 'id': 2}]


def test_offset_score_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("offset_score") is OffsetScore
