from lumen.core.errors import LumenError
from lumen.core.pipeline import Pipeline
from lumen.core.stage import Stage


class Broken(Stage):
    """Always fails."""

    def apply(self, records):
        """Fails."""
        raise LumenError("broken")


class Fine(Stage):
    """Passes records through."""

    def apply(self, records):
        """Passes."""
        return list(records)


def test_errors_belong_to_their_pipeline():
    failing = Pipeline(stages=[Broken()], fail_fast=False)
    failing.run([{"value": 1}])
    clean = Pipeline(stages=[Fine()], fail_fast=False)
    assert clean.run([{"value": 1}]) == [{"value": 1}]
    assert clean.errors == []
    assert failing.errors == ["Broken: broken"]


def test_errors_are_still_collected():
    pipeline = Pipeline(stages=[Broken(), Fine()], fail_fast=False)
    assert pipeline.run([{"value": 2}]) == [{"value": 2}]
    assert pipeline.errors == ["Broken: broken"]
