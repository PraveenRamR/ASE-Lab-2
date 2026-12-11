"""Tests for rename_score."""

from lumen.transforms.rename_score import RenameScore


def test_rename_score_applies():
    stage = RenameScore()
    assert stage.apply([{'score': 4, 'id': 1}, {'score': 12, 'id': 2}]) == [{'id': 1, 'renamed': 4}, {'id': 2, 'renamed': 12}]


def test_rename_score_is_registered():
    from lumen.core.registry import get_stage

    assert get_stage("rename_score") is RenameScore
