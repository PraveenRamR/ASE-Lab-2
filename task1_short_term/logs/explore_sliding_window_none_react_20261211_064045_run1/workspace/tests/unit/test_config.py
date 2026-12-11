"""Tests for the configuration loader."""

from lumen.core.config import get_config


def test_known_keys():
    config = get_config()
    assert config.get("pipeline.batch_size") is not None
    assert config.get("does.not.exist", "fallback") == "fallback"
