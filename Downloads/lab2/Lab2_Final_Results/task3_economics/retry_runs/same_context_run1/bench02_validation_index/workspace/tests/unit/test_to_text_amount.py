"""Tests for to_text_amount."""

from lumen.transforms.to_text_amount import ToTextAmount


def test_to_text_amount_applies():
    stage = ToTextAmount()
    assert stage.apply([{'amount': 4, 'id': 1}, {'amount': 12, 'id': 2}]) == [{'amount': '4', 'id': 1}, {'amount': '12', 'id': 2}]


def test_to_text_amount_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("to_text_amount") is ToTextAmount
