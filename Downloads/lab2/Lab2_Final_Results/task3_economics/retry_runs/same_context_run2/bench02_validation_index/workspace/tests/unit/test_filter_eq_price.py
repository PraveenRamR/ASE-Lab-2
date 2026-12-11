"""Tests for filter_eq_price."""

from lumen.transforms.filter_eq_price import FilterEqPrice


def test_filter_eq_price_applies():
    stage = FilterEqPrice()
    assert stage.apply([{'price': 4, 'id': 1}, {'price': 12, 'id': 2}]) == []


def test_filter_eq_price_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("filter_alt_price") is FilterEqPrice
