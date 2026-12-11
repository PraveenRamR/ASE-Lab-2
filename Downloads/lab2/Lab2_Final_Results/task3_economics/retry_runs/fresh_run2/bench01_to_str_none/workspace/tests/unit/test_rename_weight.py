"""Tests for rename_weight."""

from lumen.transforms.rename_weight import RenameWeight


def test_rename_weight_applies():
    stage = RenameWeight()
    assert stage.apply([{'weight': 4, 'id': 1}, {'weight': 12, 'id': 2}]) == [{'id': 1, 'renamed': 4}, {'id': 2, 'renamed': 12}]


def test_rename_weight_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("rename_weight") is RenameWeight
