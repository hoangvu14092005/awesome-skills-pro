# Handoff

- **Input** Canonical claims and design choice, or accepted requirements, change artifacts and test receipts.
- **Output** Research or engineering JSON handoff recorded in task state.
- **Owner** Coordinator.
- **Dependency** State and contracts in the installed root.
- **Exit** The receiving stage can trace each decision or change back to evidence.

Research to Engineering uses `contracts/research-handoff.schema.json`. Include the question, conclusion, options judged, selected decision, component impacts, decision claim IDs and testable acceptance criteria. Preserve each selected claim's source, access/publication dates, primary-source status, fact/inference/hypothesis type, certainty and limitations. Carry forward the existing claim IDs and exact referenced records from the canonical ledger. Update plan criteria before advancing if evidence changes a criterion.

At verification, produce the handoff before Review begins. Engineering to Review uses `contracts/engineering-handoff.schema.json`. Connect every requirement ID to one or more recorded diff/experiment paths and recorded test evidence IDs. Keep observed baseline failures, unverified IDs and residual risks. Include explicit open gaps for any requirement without a passing test. Reviewers inspect the linked assertions; completion does not grant merge, deploy or release authority.

Validate standalone syntax with `cer.py contract research-handoff FILE` or `cer.py contract engineering-handoff FILE`. Register it with `state update --output research_handoff PATH` or `--output engineering_handoff PATH` to check cross-artifact links. Continue only after the receiving workflow can locate the evidence.
