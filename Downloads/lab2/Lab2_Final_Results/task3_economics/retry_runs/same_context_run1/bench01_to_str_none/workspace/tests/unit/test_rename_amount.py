"""Tests for rename_amount."""

from lumen.transforms.rename_amount import RenameAmount


def test_rename_amount_applies():
    stage = RenameAmount()
    assert stage.apply([{'amount': 4, 'id': 1}, {'amount': 12, 'id': 2}]) == [{'id': 1, 'renamed': 4}, {'id': 2, 'renamed': 12}]


def test_rename_amount_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("rename_amount") is RenameAmount
