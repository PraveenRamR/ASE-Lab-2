"""Integration tests. Marked slow, so the default check run skips them."""

import pytest

from lumen.core.pipeline import Pipeline
from lumen.core.registry import get_stage
import lumen.transforms  # noqa: F401  (registers all stages)


@pytest.mark.slow
def test_pipeline_runs_default_stages():
    pipeline = Pipeline()
    result = pipeline.run([{"value": 3, "score": -2}])
    assert isinstance(result, list)


@pytest.mark.slow
def test_registry_is_not_empty():
    from lumen.core.registry import registered_names

    assert len(registered_names()) > 20
