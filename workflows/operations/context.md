# Context and Codex harness diagnosis

- **Input** Task or symptom, current session, workspace and relevant expected capability.
- **Output** Compact verified context packet or a focused diagnosis.
- **Owner** Coordinator.
- **Dependency** State helper for durable context; installed tools for live checks.
- **Exit** A new turn can resume from verified artifacts or the exact environmental block is recorded.

Use `cer.py state context --workspace . --task ID --session SESSION` after a pause or before handing off. It reads the verified current stage, criteria, next action and last five evidence records. Open `handoff_artifact.path` when present. It points to the latest registered research decision for hybrid implementation or verification, or to the engineering handoff for review. Inspect only the indicated task documents and relevant source. Record what has changed, open questions, evidence IDs and the next reversible step. Do not copy full transcripts, authentication output or unrelated workspace data.

If the harness fails, capture a narrow command and sanitized error, expected tool/permission and platform. Run `cer.py doctor` and optionally `--check-auth` or `--probe-network` when authorized. Distinguish missing binaries, missing model authorization, unavailable resources, stale artifact and capability verification. Choose a narrow recovery, reproduce the intended observation and save progress.
