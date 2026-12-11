"""Hidden check for seq1."""

from lumen.core.registry import get_stage
import lumen.transforms  # noqa: F401


def test_dedupe_registered_and_works():
    stage = get_stage("dedupe")()
    records = [{"id": 1, "v": "a"}, {"id": 2, "v": "b"}, {"id": 1, "v": "c"}]
    assert stage.apply(records) == [{"id": 1, "v": "a"}, {"id": 2, "v": "b"}]


def test_dedupe_custom_field():
    stage = get_stage("dedupe")(field="v")
    assert stage.apply([{"v": "a"}, {"v": "a"}, {"v": "b"}]) == [{"v": "a"}, {"v": "b"}]
