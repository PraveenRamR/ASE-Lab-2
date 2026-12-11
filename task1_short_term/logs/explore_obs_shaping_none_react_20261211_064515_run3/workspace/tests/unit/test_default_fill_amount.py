"""Tests for default_fill_amount."""

from lumen.transforms.default_fill_amount import DefaultFillAmount


def test_default_fill_amount_applies():
    stage = DefaultFillAmount()
    assert stage.apply([{'amount': 4, 'id': 1}, {'amount': 12, 'id': 2}]) == [{'amount': 4, 'id': 1}, {'amount': 12, 'id': 2}]


def test_default_fill_amount_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("default_fill_amount") is DefaultFillAmount
