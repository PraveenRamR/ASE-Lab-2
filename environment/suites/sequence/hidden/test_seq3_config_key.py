"""Hidden check for seq3."""

from lumen.core.config import get_config
from lumen.core.pipeline import Pipeline


def test_config_key_exists():
    assert get_config().get("pipeline.max_batch") == 250


def test_pipeline_reads_it():
    assert Pipeline(stages=[]).max_batch == 250
