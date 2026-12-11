import lumen.transforms  # noqa: F401  (registers all stages)
from lumen.core.pipeline import Pipeline


def test_default_stages_are_used():
    pipeline = Pipeline()
    assert [stage.registry_name for stage in pipeline.stages] == ["scale_value", "clip_min_score"]
    assert pipeline.run([{"value": 3, "score": -2}]) == [{"value": 6.0, "score": 0}]


def test_explicit_stages_still_win():
    assert Pipeline(stages=[]).run([{"value": 1}]) == [{"value": 1}]
