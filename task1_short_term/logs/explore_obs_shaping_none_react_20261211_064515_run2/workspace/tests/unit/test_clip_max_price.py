"""Tests for clip_max_price."""

from lumen.transforms.clip_max_price import ClipMaxPrice


def test_clip_max_price_applies():
    stage = ClipMaxPrice()
    assert stage.apply([{'price': 4, 'id': 1}, {'price': 12, 'id': 2}]) == [{'price': 4, 'id': 1}, {'price': 12, 'id': 2}]


def test_clip_max_price_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("clip_max_price") is ClipMaxPrice
