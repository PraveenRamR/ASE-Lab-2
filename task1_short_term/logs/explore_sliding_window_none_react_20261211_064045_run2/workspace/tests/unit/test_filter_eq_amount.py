"""Tests for filter_eq_amount."""

from lumen.transforms.filter_eq_amount import FilterEqAmount


def test_filter_eq_amount_applies():
    stage = FilterEqAmount()
    assert stage.apply([{'amount': 4, 'id': 1}, {'amount': 12, 'id': 2}]) == []


def test_filter_eq_amount_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("filter_eq_amount") is FilterEqAmount
