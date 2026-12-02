# Systematic study screening

- **Input** A confirmed question, inclusion rules, retrieved corpus and explicit reviewer decisions.
- **Output** Duplicate map, screening counts, reasons, conflicts and eligible studies.
- **Owner** Coordinator with independent reviewers where requested.
- **Dependency** Python and sufficient bibliographic metadata; full texts for full-text decisions.
- **Exit** Counts reconcile with the original lead list and unresolved decisions remain visible.

Before screening, declare population or context, intervention or problem, comparator, eligible study designs, outcomes, time window and search sources. Pilot the rules on a small set. Log each reviewer independently, using distinct reviewer IDs. Use one reviewer when necessary and label the limitation. A reviewer must supply one reason for each exclusion. Inspect the primary full text and record page or section in the full-text rationale.

Prepare a JSON array of records with `id`, `title`, `url` and optional `doi`. Prepare a decision array with `study_id`, `stage` (`title` or `full-text`), `reviewer`, `decision` (`include` or `exclude`) and an optional `reason` required for exclusions and adjudication. Calibrate reviewers on a pilot set. Resolve an actual conflict using a separate reviewer entry with `adjudication: true` and a reason.

Run `cer.py screen CORPUS.json DECISIONS.json --reviews 2` and save its JSON to the task workspace. Record unavailable full text and pending conflicts as limits. The tool collapses exact, normalized DOI or arXiv identifiers and the same URL; review possible near-duplicates manually. Use its counts to document the screening flow and carry included studies into the claim ledger. Retain documents only as permitted.
