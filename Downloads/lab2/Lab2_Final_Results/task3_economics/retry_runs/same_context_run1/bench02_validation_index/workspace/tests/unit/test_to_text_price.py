"""Tests for to_text_price."""

from lumen.transforms.to_text_price import ToTextPrice


def test_to_text_price_applies():
    stage = ToTextPrice()
    assert stage.apply([{'price': 4, 'id': 1}, {'price': 12, 'id': 2}]) == [{'price': '4', 'id': 1}, {'price': '12', 'id': 2}]


def test_to_text_price_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("to_text_price") is ToTextPrice
