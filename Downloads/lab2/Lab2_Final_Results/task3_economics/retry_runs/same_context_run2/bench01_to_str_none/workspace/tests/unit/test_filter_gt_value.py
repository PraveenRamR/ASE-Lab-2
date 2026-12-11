"""Tests for filter_gt_value."""

from lumen.transforms.filter_gt_value import FilterGtValue


def test_filter_gt_value_applies():
    stage = FilterGtValue()
    assert stage.apply([{'value': 4, 'id': 1}, {'value': 12, 'id': 2}]) == [{'value': 12, 'id': 2}]


def test_filter_gt_value_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("filter_gt_value") is FilterGtValue
