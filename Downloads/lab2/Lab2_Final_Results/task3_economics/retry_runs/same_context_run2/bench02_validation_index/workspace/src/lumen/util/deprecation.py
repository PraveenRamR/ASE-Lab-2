"""The @deprecated decorator used across lumen."""

from __future__ import annotations

import functools
import warnings


def deprecated(removed_in: str):
    """Marks a function as deprecated; `removed_in` is the version that drops it."""

    def decorator(func):
        """Wraps `func` so that calling it emits a DeprecationWarning."""

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            """Emits the warning and calls the original function."""
            warnings.warn(
                f"{func.__qualname__} is deprecated and will be removed in {removed_in}",
                DeprecationWarning,
                stacklevel=2,
            )
            return func(*args, **kwargs)

        wrapper.__deprecated_removed_in__ = removed_in
        return wrapper

    return decorator
