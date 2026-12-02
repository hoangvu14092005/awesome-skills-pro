# Defensive security review

- **Input** Changed data flows, trust boundaries, identities and dependencies.
- **Output** Defensive findings mapped to controls, remediation and verification.
- **Owner** Coordinator.
- **Dependency** Repository context and permission for any check that needs infrastructure.
- **Exit** Every material boundary has a test, inspected control or explicit gap.

1. Identify entry points, actors, sensitive assets and the boundary that enforces authorization. Follow one representative request from parsing to storage or network output. For sensitive writes, check actor/resource authorization and retries at the point of effect.
2. Inspect validation, serialization, output encoding, credential storage, secret redaction and tenant separation against the actual framework. For dependencies inspect lockfile provenance, install scripts and policy-relevant advisories with approved tools. Avoid leaking tokens into test commands, logs, URLs or fixtures.
3. Write safe positive and negative tests for authorized versus denied actions, boundary validation, log redaction and defaults. For newly introduced network paths verify host allowlists and redirect behavior as applicable without contacting unrelated targets.
4. Explain impact with source locations and the evidence available. Report each finding with severity, affected boundary, remediation and retest. Record boundaries that could only be inspected. Never extend permission from review to an operational action.
