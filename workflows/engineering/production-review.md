# Production review

- **Input** Changed behavior, diff, acceptance mapping and executed checks.
- **Output** `review_report` with findings by impact and evidence.
- **Owner** Coordinator or an authorized reviewer with read scope.
- **Dependency** Project evidence and the shared verification and handoff workflows.
- **Exit** Applicable risks have evidence or explicit limits and remaining concerns.

- API and data. Check callers, serialization, migrations, idempotency, concurrent operations, and failure/rollback. Record baseline and compatible paths.
- Security. Inspect authorization, trust boundaries, input handling, secret storage, audit exposure and dependency provenance. Run approved defensive checks available for the change.
- Performance. Measure a representative baseline and changed behavior with the same load, dataset and metric. Trace the bottleneck before optimizing.
- Accessibility. For UI changes use available accessibility tooling, inspect keyboard order, focus, names, contrast, and one relevant assistive flow. Report the observed coverage.
- CI/CD and operations. Check gate ordering, permissions, release artifacts, timing, health telemetry and incident/rollback procedure. Identify what can fail after a retry or partial rollout.

Report findings with severity, affected requirement and evidence. Explain why any dimension is out of scope in the review artifact. Inspect the shared handoff before review and compare its results against the underlying commands and open items.
