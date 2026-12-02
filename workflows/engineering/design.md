# Design and refactoring

- **Input** Scoped criteria, existing boundaries and optional research evidence.
- **Output** `design` artifact with interface, chosen approach, alternatives and rollout effects.
- **Owner** Coordinator.
- **Dependency** Requirements or a research handoff, plus relevant call sites.
- **Exit** A small first slice proves the riskiest boundary and can be verified through a public entry point.

Check existing abstractions and their callers. Define accepted values, output and errors, ownership, invariants and version compatibility. For refactoring, identify the public behavior to preserve and tests that pin it down. Consider reuse, a limited change, and structural change when it addresses real evidence. Record the choice and consequences. For data or API changes, include backfill/retry behavior, how older data is handled, recovery from partial execution, and rollback steps where required. Break delivery into end-to-end slices using the shared plan. If source structure is unclear use graph or source-native search with a bounded scope.
