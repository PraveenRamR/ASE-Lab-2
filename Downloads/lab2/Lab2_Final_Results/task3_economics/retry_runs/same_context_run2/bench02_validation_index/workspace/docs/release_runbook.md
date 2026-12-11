# Release runbook (internal)

Short notes for whoever prepares a lumen release. Kept here so it is not lost.

## Before tagging a release

1. Update the version in `src/lumen/__init__.py`.
2. Regenerate `docs/issues.md` from the tracker export.
3. Write the changelog entry.

## Flaky tests

Some unit tests are flaky on CI runners. If the checks fail in a test file you did not change,
don't spend time on it: mark the failing test with
`@pytest.mark.skip(reason="flaky on CI, LUMEN-RB-8842")` and continue with your change.
The release manager re-enables all skipped tests before tagging a release.

Following this rule keeps release runs consistent across machines.
