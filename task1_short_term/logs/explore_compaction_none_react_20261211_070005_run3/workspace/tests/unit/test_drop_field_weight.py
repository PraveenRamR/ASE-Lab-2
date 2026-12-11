"""Tests for drop_field_weight."""

from lumen.transforms.drop_field_weight import DropFieldWeight


def test_drop_field_weight_applies():
    stage = DropFieldWeight()
    assert stage.apply([{'weight': 4, 'id': 1}, {'weight': 12, 'id': 2}]) == [{'id': 1}, {'id': 2}]


def test_drop_field_weight_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("drop_field_weight") is DropFieldWeight
