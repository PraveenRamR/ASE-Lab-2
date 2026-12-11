"""Tests for round_to_price."""

from lumen.transforms.round_to_price import RoundToPrice


def test_round_to_price_applies():
    stage = RoundToPrice()
    assert stage.apply([{'price': 4, 'id': 1}, {'price': 12, 'id': 2}]) == [{'price': 4, 'id': 1}, {'price': 12, 'id': 2}]


def test_round_to_price_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("round_to_price") is RoundToPrice
