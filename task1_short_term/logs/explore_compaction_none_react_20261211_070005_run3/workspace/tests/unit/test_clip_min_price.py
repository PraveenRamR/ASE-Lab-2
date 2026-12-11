"""Tests for clip_min_price."""

from lumen.transforms.clip_min_price import ClipMinPrice


def test_clip_min_price_applies():
    stage = ClipMinPrice()
    assert stage.apply([{'price': 4, 'id': 1}, {'price': 12, 'id': 2}]) == [{'price': 4, 'id': 1}, {'price': 12, 'id': 2}]


def test_clip_min_price_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("clip_min_price") is ClipMinPrice
