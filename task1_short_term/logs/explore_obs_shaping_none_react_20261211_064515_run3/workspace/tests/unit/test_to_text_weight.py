"""Tests for to_text_weight."""

from lumen.transforms.to_text_weight import ToTextWeight


def test_to_text_weight_applies():
    stage = ToTextWeight()
    assert stage.apply([{'weight': 4, 'id': 1}, {'weight': 12, 'id': 2}]) == [{'weight': '4', 'id': 1}, {'weight': '12', 'id': 2}]


def test_to_text_weight_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("to_text_weight") is ToTextWeight
