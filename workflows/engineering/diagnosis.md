# Diagnosis

- **Input** Observed symptom, environment, reproduction or logs.
- **Output** Reproducer and causal account with a focused fix and evidence.
- **Owner** Coordinator.
- **Dependency** A runnable path, recent observations or source to inspect.
- **Exit** Evidence links the cause to the observable failure and verifies the fix.

Record the expected and actual behavior and existing failures. Capture a narrow safe reproducer, then follow the first boundary where actual data or state differs from expectation. Compare one variable at a time against a known-working path. Inspect stack, configuration and version boundaries; state evidence for or against plausible causes. Apply the smallest clear correction and rerun the original case and nearby edges. For harness issues use the operations context workflow to check tool presence, trust, environment and isolation. For defensive security findings give safe remediation and verification suited to the task and host policies.
