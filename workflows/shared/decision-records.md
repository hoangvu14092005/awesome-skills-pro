# Decision records and focused challenge

- **Input** A consequential or disputed decision, domain vocabulary, constraints and evidence.
- **Output** Explicit alternatives, decision, consequences and the test that could change it.
- **Owner** Coordinator.
- **Dependency** Relevant source, user requirements and project documentation.
- **Exit** A future maintainer can explain the decision and recognize when it should be revisited.

Write down the user outcome and constraints first. Ask a focused question only if an answer changes scope, cost or a hard-to-reverse choice. Name terms using the project vocabulary. Separate assumptions from observations with links or command evidence.

Consider at least two materially different options for a consequential change. Compare delivery effort, reversibility, compatibility, user impact and maintenance. Check the strongest counterexample to the preferred option. Prefer a small verification slice for uncertain reversible choices. Use the current package version's primary docs for external interface claims.

Write a short decision record with context, accepted option, rejected options and reasons, one negative consequence, the first verification case and a revisit trigger. Put stable rules in the maintainer-facing docs and transient observations in the task findings. For lightweight tasks capture the same reasoning in the existing plan without a separate document.
