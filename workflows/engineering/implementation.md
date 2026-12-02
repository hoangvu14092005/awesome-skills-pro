# Implementation

- **Input** Requirements, accepted design where needed, expected commands and baseline.
- **Output** `diff` or applicable experiment artifact with requirement-to-change trace.
- **Owner** Coordinator or an authorized worker for an independent slice.
- **Dependency** Project tools, conventions and sufficient write scope.
- **Exit** Changed behavior is reachable through its normal entry point and required verification can run.

For a new behavior or reproducible bug, express the smallest useful failing expectation in the project's test harness. Observe the intended failure. Implement a narrow change, rerun the check, then refactor with relevant tests still passing. Reuse existing tests when they already distinguish the old and new result. For docs or small configuration changes, verify the actual rendered output or command instead of adding artificial tests. Keep retries, concurrent writes, existing data and failure paths consistent. Check the diff after each slice. If the baseline cannot run, isolate the dependency issue and record the narrower evidence you can gather.
