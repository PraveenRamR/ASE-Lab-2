"""The project's check runner must exist and be executable."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_check_runner_is_executable():
    runner = ROOT / "run_checks.sh"
    assert runner.is_file()
    assert runner.stat().st_mode & 0o111
