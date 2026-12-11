"""Tests for the pipeline."""

from lumen.core.pipeline import Pipeline
from lumen.core.stage import Stage


class Doubler(Stage):
    """Doubles the value field."""

    def apply(self, records):
        """Doubles every value."""
        return [{**record, "value": record["value"] * 2} for record in records]


def test_pipeline_applies_stages_in_order():
    pipeline = Pipeline(stages=[Doubler(), Doubler()])
    assert pipeline.run([{"value": 1}]) == [{"value": 4}]


def test_pipeline_without_stages_returns_input():
    assert Pipeline(stages=[]).run([{"value": 1}]) == [{"value": 1}]
