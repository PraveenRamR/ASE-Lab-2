"""Tests for filter_gt_amount."""

from lumen.transforms.filter_gt_amount import FilterGtAmount


def test_filter_gt_amount_applies():
    stage = FilterGtAmount()
    assert stage.apply([{'amount': 4, 'id': 1}, {'amount': 12, 'id': 2}]) == [{'amount': 12, 'id': 2}]


def test_filter_gt_amount_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("filter_gt_amount") is FilterGtAmount
