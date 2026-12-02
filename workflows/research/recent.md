# Recent technical discovery

- **Input** A concrete question, date basis, desired window and time/provider budget.
- **Output** `source_log` with actual coverage, links, dates and reason for each candidate.
- **Owner** Coordinator.
- **Dependency** Authorized Codex search, or network access for public adapters.
- **Exit** The log distinguishes coverage from gaps and facts from community leads.

If no window is specified, use the latest 30 inclusive calendar days and report the reference date and time zone. Search separate lanes for primary material (release notes, official docs, proceedings) and community activity (issues, discussions, practitioner reports). Use the shipped helper for bounded public leads, for example `cer.py discover "python packaging" --start 2026-05-01 --end 2026-05-30 --provider github --provider hackernews --provider crossref --limit 5`. The helper's date window uses UTC. Use dates from the actual task and additional authorized Codex search where useful. Record query, provider, requested window, actual results, failures and any expanded window separately. Hacker News leads link to the discussion and preserve the submitted page URL when available. Examine the underlying source separately for technical claims.

Cluster duplicate leads while preserving archival links. Compare recurring community observations with primary sources or direct tests. A lack of indexed leads does not establish a lack of activity. If a provider is blocked, finish independent coverage and disclose the gap. Avoid private accounts or paid API queries without consent.
