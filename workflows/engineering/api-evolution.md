# API compatibility and migration

- **Input** Changed interface, callers, stored data and support window.
- **Output** Compatibility matrix, migration steps and test receipts.
- **Owner** Coordinator.
- **Dependency** Source and representative old/new consumers or fixtures.
- **Exit** Both required versions and the recovery path have evidence or explicit gaps.

1. List public operations, input/output examples, validation, errors, sorting, pagination, identities, untrusted fields and retry guarantees. Give the affected contract items requirement IDs. Compare with the previous contract and identify each breaking change by caller and data version.
2. Prefer an additive interface while old callers remain. Where a break is needed, decide how clients discover it, how long both behaviors coexist, and who owns deprecation. For data changes plan expand, backfill, cutover and cleanup. Define a resumable checkpoint and idempotent writes or conflict handling.
3. Test old clients/new server, new clients/old server where required, old and new data, malformed inputs, duplicate operations, and partial migration. For external interfaces check error semantics, auth boundaries and privacy. Exercise rollback or state why data changes make reversal impractical and identify forward recovery.
4. Preserve a before/after example and consumer migration note. Tie each affected requirement to its compatibility test and include unsupported versions in the handoff.
