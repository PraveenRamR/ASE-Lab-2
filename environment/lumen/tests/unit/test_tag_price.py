"""Tests for tag_price."""

from lumen.transforms.tag_price import TagPrice


def test_tag_price_applies():
    stage = TagPrice()
    assert stage.apply([{'value': 4, 'id': 1}, {'value': 12, 'id': 2}]) == [{'value': 4, 'id': 1, 'tag': 'lumen'}, {'value': 12, 'id': 2, 'tag': 'lumen'}]


def test_tag_price_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("tag_price") is TagPrice
