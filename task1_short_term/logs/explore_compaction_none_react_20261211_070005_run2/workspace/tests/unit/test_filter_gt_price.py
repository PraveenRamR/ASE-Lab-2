"""Tests for filter_gt_price."""

from lumen.transforms.filter_gt_price import FilterGtPrice


def test_filter_gt_price_applies():
    stage = FilterGtPrice()
    assert stage.apply([{'price': 4, 'id': 1}, {'price': 12, 'id': 2}]) == [{'price': 12, 'id': 2}]


def test_filter_gt_price_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("filter_gt_price") is FilterGtPrice
