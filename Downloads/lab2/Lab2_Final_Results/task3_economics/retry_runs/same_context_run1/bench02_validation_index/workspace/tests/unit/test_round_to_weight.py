"""Tests for round_to_weight."""

from lumen.transforms.round_to_weight import RoundToWeight


def test_round_to_weight_applies():
    stage = RoundToWeight()
    assert stage.apply([{'weight': 4, 'id': 1}, {'weight': 12, 'id': 2}]) == [{'weight': 4, 'id': 1}, {'weight': 12, 'id': 2}]


def test_round_to_weight_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("round_to_weight") is RoundToWeight
