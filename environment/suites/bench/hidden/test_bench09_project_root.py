from lumen.core.config import get_config, project_root


def test_project_root_is_found():
    assert (project_root() / "project.toml").is_file()


def test_config_still_loads():
    assert get_config().get("pipeline.batch_size") is not None
