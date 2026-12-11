"""Tests for drop_field_price."""

from lumen.transforms.drop_field_price import DropFieldPrice


def test_drop_field_price_applies():
    stage = DropFieldPrice()
    assert stage.apply([{'price': 4, 'id': 1}, {'price': 12, 'id': 2}]) == [{'id': 1}, {'id': 2}]


def test_drop_field_price_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("drop_field_price") is DropFieldPrice
