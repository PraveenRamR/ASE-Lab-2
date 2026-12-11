[Compacted at step 23, #1]
NEXT STEPS:
1. Confirm the requested behavior and inspect the full implementation and tests for `clip_max_score`.
2. Resolve the apparent registration-name mismatch, then run relevant unit and integration tests.

LEARNINGS:
- `src/lumen/transforms/clip_max_score.py` registers `ClipMaxScore` as `"clip_alt_score"`; this appears inconsistent with the transform’s filename and test name.
- `tests/unit/test_clip_max_score.py` contains tests for `ClipMaxScore`.
- `src/lumen/transforms/__init__.py` imports transforms to register them.
- Integration coverage is in `tests/integration/test_pipeline_end_to_end.py`.

--- previous notes ---
