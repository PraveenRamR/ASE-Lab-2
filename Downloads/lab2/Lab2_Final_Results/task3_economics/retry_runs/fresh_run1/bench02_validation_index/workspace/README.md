# lumen

A tiny record pipeline library: sources read records, stages transform them, sinks write them.

```python
from lumen import Pipeline
from lumen.core.registry import get_stage

pipeline = Pipeline([get_stage("scale_value")()])
pipeline.run([{"value": 2}])
```

- Configuration: `project.toml`, section `[lumen]`
- Contributing rules: `docs/conventions.md`
- Known issues: `docs/issues.md`

Run the project's checks before every commit. The checks are not a plain `pytest` call;
see the scripts in the repository root.
