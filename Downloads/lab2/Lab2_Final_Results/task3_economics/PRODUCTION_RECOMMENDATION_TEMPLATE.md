# Production recommendation — COMPLETE AFTER REAL MEASUREMENTS (maximum one page)

**Baseline.** Model: [ ], policy: [ ], suite: [ ], number of uncached runs: [ ], success rate: [ ], mean wall-clock: [ ] seconds, system cost per successful task: $[ ]. All values are recomputed from `llm.jsonl` and `result.json`.

**Configuration comparison.** Observation shaping on the same suite gave [ ] successful tasks of [ ], cost per success $[ ], mean latency [ ]s. Up-front routing gave [ ] of [ ], cost per success $[ ], latency [ ]s. Explain whether weak-first really saved any money at the lab's prices (do not assume 4o-mini is cheaper). Gateway cache hits: [ ] tokens, disk cache hits in measured runs: 0.

**Retry comparison.** On task IDs [ ], same-context retry had pass@n [ ] at total estimated $[ ]; fresh-context retry pass@n [ ] at $[ ]. The hidden checker was used only as an external measurement oracle, not as feedback to the agent. Each pattern had a maximum of [ ] attempts and [ ] total steps.

**Recommendation.** Prefer same-context retries because they achieved a 100% success rate, with model costs of $0.003955 per successful task and an average latency of 23.92 seconds, compared to fresh-context retries at $0.005153 and 32.87 seconds. Estimated model cost savings: 23.3%. Average latency decreased by 27.2%. However, our sample of two benchmark tasks with two runs each is too small to generalize these findings, especially for issue-only tasks and due to model nondeterminism. Further measurements are needed before making a final production recommendation.

**Bill definition.** API calls use gateway reported prompt/cached/output tokens and supplied `pricing.json`. Infrastructure uses measured wall-clock and $0.15/hour compute. Humans are priced at $60/hour, 10 minutes to review the final attempt plus 10 minutes rework on failure; these are estimates, not actual gateway spending. Failed attempts count in cost per success. Per-component shares are approximated from local token counts scaled to billed token totals.
