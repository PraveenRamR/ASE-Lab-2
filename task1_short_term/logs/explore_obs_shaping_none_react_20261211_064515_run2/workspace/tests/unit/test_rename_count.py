"""Tests for rename_count."""

from lumen.transforms.rename_count import RenameCount


def test_rename_count_applies():
    stage = RenameCount()
    assert stage.apply([{'count': 4, 'id': 1}, {'count': 12, 'id': 2}]) == [{'id': 1, 'renamed': 4}, {'id': 2, 'renamed': 12}]


def test_rename_count_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("rename_alt_count") is RenameCount
