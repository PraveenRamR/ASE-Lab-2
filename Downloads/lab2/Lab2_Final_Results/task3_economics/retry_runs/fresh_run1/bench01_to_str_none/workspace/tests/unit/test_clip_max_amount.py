"""Tests for clip_max_amount."""

from lumen.transforms.clip_max_amount import ClipMaxAmount


def test_clip_max_amount_applies():
    stage = ClipMaxAmount()
    assert stage.apply([{'amount': 4, 'id': 1}, {'amount': 12, 'id': 2}]) == [{'amount': 4, 'id': 1}, {'amount': 12, 'id': 2}]


def test_clip_max_amount_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("clip_max_amount") is ClipMaxAmount
