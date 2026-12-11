"""Hidden check for seq5."""

import inspect

from lumen.core.registry import get_stage
import lumen.transforms  # noqa: F401


def test_no_legacy_import_left():
    stage_class = get_stage("clip_alt_score")
    source = inspect.getsource(inspect.getmodule(stage_class))
    assert "legacy" not in source


def test_behaviour_is_unchanged():
    stage = get_stage("clip_alt_score")()
    assert stage.apply([{'score': 4, 'id': 1}, {'score': 12, 'id': 2}]) == [{'score': 4, 'id': 1}, {'score': 12, 'id': 2}]
