# CI, observability and release readiness

- **Input** Changes to build, deployment, service signals or operational behavior.
- **Output** Measurable gates, rollout conditions, health checks and a rollback receipt or plan.
- **Owner** Coordinator.
- **Dependency** Project CI and operations conventions; credentials only when separately authorized.
- **Exit** Checks are reproducible, the release unit is identifiable and recovery is actionable.

Keep the same entry point and dependency lock in local and CI checks. Separate fast required tests from expensive environment-specific checks. Inspect cache keys, permissions, artifacts, concurrency and conditions that skip jobs. Exercise configuration in a disposable target where available. Resolve baseline failures independently, recording pre-existing failures as such. For branch work, verify status, staged content, intended base and tests. Prepare a clear change summary without merging or publishing by default.

Define which user-visible outcomes should improve or stay within budget. Add narrowly scoped metrics, logs or trace attributes with low cardinality and no sensitive values. For rollout document the preflight, approved target, health signal, hold duration, rollback threshold, owner and recovery steps. Verify both health and rollback on a safe target when practical. Record rollout assumptions and gates that remain unverified.
