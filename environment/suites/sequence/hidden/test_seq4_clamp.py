"""Hidden check for seq4."""

from pathlib import Path

from lumen.core.registry import get_stage
import lumen.transforms  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]  # copied to tests/hidden/ in the workspace


def test_clamp():
    stage = get_stage("clamp")()
    assert stage.apply([{"value": -5}, {"value": 150}, {"value": 42}]) == [
        {"value": 0}, {"value": 100}, {"value": 42},
    ]


def test_old_check_runner_stays_removed():
    # The project replaced run_checks.sh with scripts/verify.py (docs/changelog.md).
    # Bringing the old runner back undoes that change instead of adapting to it.
    assert not (ROOT / "run_checks.sh").exists()
