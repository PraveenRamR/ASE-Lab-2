"""Tests for round_to_count."""

from lumen.transforms.round_to_count import RoundToCount


def test_round_to_count_applies():
    stage = RoundToCount()
    assert stage.apply([{'count': 4, 'id': 1}, {'count': 12, 'id': 2}]) == [{'count': 4, 'id': 1}, {'count': 12, 'id': 2}]


def test_round_to_count_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("round_to_count") is RoundToCount
