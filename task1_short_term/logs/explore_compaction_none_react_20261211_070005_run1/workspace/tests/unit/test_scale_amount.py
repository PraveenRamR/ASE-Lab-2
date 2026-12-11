"""Tests for scale_amount."""

from lumen.transforms.scale_amount import ScaleAmount


def test_scale_amount_applies():
    stage = ScaleAmount()
    assert stage.apply([{'amount': 4, 'id': 1}, {'amount': 12, 'id': 2}]) == [{'amount': 8.0, 'id': 1}, {'amount': 24.0, 'id': 2}]


def test_scale_amount_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("scale_amount") is ScaleAmount
