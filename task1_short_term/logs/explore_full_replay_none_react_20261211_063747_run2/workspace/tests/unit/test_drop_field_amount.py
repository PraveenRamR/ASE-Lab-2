"""Tests for drop_field_amount."""

from lumen.transforms.drop_field_amount import DropFieldAmount


def test_drop_field_amount_applies():
    stage = DropFieldAmount()
    assert stage.apply([{'amount': 4, 'id': 1}, {'amount': 12, 'id': 2}]) == [{'id': 1}, {'id': 2}]


def test_drop_field_amount_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("drop_field_amount") is DropFieldAmount
