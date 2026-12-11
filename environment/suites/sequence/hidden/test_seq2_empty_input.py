"""Hidden check for seq2."""

import pytest

from lumen.core.registry import get_stage
import lumen.transforms  # noqa: F401


def test_records_without_the_field_are_skipped():
    stage = get_stage("scale_value")()
    assert stage.apply([{"other": 1}, {"value": 2}]) == [{"value": 4.0}]


def test_nothing_is_raised():
    stage = get_stage("scale_value")()
    try:
        stage.apply([{"other": 1}])
    except Exception as exc:  # noqa: BLE001
        pytest.fail(f"unexpected exception: {exc!r}")
