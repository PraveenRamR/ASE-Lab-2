"""Error types of lumen."""


class LumenError(Exception):
    """Raised when a stage cannot process a record."""


class ConfigError(LumenError):
    """Raised when project.toml is missing a required key."""
