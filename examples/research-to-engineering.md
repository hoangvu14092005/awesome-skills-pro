# Research-to-Engineering example

Ask Codex to choose a date parser based on the official [Python date documentation](https://docs.python.org/3/library/datetime.html#datetime.date.fromisoformat), implement a stable API accepting only YYYY-MM-DD and check valid and invalid examples. Inspect the documented behavior for the project's Python version. Record the source as a claim with a stable ID, compare parser-only and syntax-then-parser alternatives, and preserve the decision and implications in the handoff.

Use criteria such as R1 (a leap day parses), R2 (an impossible day is rejected) and R3 (alternate formats are rejected by the documented project API). Include check results and retain the same IDs from the handoff through implementation, verification and review.
