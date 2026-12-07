# Acceptance procedure

## Full.11 orchestration regression candidate · 7 December 2026

- Lock and package validation passed. The source suite ran 261 cases with 260 passing and the opt-in Codex CLI lifecycle case skipped. A separate Portable ZIP extraction passed all 150 cases with lifecycle testing enabled. CI now includes the Portable routing registry tests in that isolated harness.
- Full.11 installed in an isolated Codex home using CLI `0.174.0-alpha.17`. Discovery found 1,054 skills and one implicitly enabled coordinator. Full.11 ZIP SHA-256 `f68aaf78d908b6d5b90fe7f26b7a773aa627553d62b33d3094b34a13e23dbd7d`.
- Full.10 and Full.11 produced the same ranks for the 37 task queries and 1,071 queries derived from specialist names and stages. All 37 task queries placed the expected specialist first. The packaged Full.11 audit shortlisted all 1,071 name-derived cases, placing 1,069 first and two second. The 101 conditional routes passed with the required terms and scopes and were excluded when a required term or scope was removed.
- Replaying the saved Full.8 events preserved the Engineering, Research, Hybrid, and Debt routing verdicts. The revised checker accepts literal Python calls and supported PowerShell and POSIX shell wrappers. New model turns on Full.11 remain pending for activation.

## Full.10 routing and handoffs · 7 December 2026

- Adding C# and C++ diagnostic requests to the packaged lookup suite produced 36 first choices out of 37 on Full.9 and 37 out of 37 on Full.10. The C# case had selected C++ in Full.9. A separate regression covers two specialists with the same title and different IDs. Across 1,071 name-based stage queries, both versions put 1,069 methods first and the remaining two second.
- All 101 conditional routes ranked first with the required terms and scopes. Each route was omitted from the shortlist when any one required term or scope was removed.
- The new live acceptance checker ties each loaded method to its selector call and verifies that Hybrid loads evidence before implementation. A synthetic trace with Hybrid shortlists and unrelated loaded methods passed the old route check and failed the new one. Replaying saved Full.8 traces still passed Engineering, Research, Hybrid, and Debt. No new model turns were run.
- Lock and package validation passed. The source suite ran 213 cases with 212 passing and the optional CLI lifecycle case skipped. The Portable harness then passed all 124 cases against the extracted ZIP with the lifecycle case enabled. Its Engineering and Hybrid scenarios verified the stage-specific handoff path returned on resume.
- Full.10 installed in an isolated Codex home using CLI `0.174.0-alpha.17`. Discovery found 1,054 skills and one coordinator enabled for implicit invocation. Full.10 ZIP SHA-256 `1a6acf5899df33920c7ee10f591b62249925eaab24ba08cead9a6dffb65b72cb`. Activation still requires three live natural-language cases on this exact build.

## Full.9 orchestration candidate · 7 December 2026

The Full.9 coordinator chooses its next method from the requested deliverable and available evidence. Hybrid work carries the source, decision, and testable acceptance criterion into implementation. Portable also clarifies what the receiving stage needs at a handoff.

- Lock and package validation passed. The source suite passed 202 of 203 cases, with the opt-in CLI lifecycle test skipped. The separate Portable ZIP harness passed all 124 cases with lifecycle testing enabled.
- The Full.9 ZIP installed into an isolated Codex home using CLI `0.174.0-alpha.17`. It had 1,054 discoverable skills, 914 eligible specialists, and one implicitly enabled coordinator. ZIP SHA-256: `2c0647a991999d19c822f8c29c205d181f8ec2d7ac6ad33e42a6a69957cc86cc`.
- On 35 task-shaped lookup cases, the first-choice count rose from 34 to 35. The new checkpoint-resume case selected PyTorch patterns ahead of a generic optimizer. All 101 conditional routes passed their domain and authorization checks. Across 1,071 name-based stage queries, all methods were shortlisted and first-choice counts held at 1,069.

These checks cover offline selection, discovery, and package behavior. This round leaves the three live natural-language acceptance cases pending. Full.8 remains the latest candidate to pass those cases.

## Packaging, diagnostics and catalog acceptance · 4 December 2026

Lock and package validation passed on the combined changes. The source suite ran 199 cases, with 198 passing and the opt-in Codex CLI lifecycle test skipped. The copied Portable harness then passed all 122 tests with that lifecycle test enabled against a verified ZIP extracted into a separate directory. The new graph and CLI checks run from that extraction in CI. Network and authentication probe results are supplied by test fixtures.

The Full ZIP rebuilt from the pinned sources retained the previously verified SHA-256 `3ff512e852f77a2da9ae672583c9f4019ef15e6f117c461a0338fb004869dff4`. Isolated installation found 1,054 enabled skills and passed all 34 lookup cases. The catalog from that extraction passed the browser suite in Chrome and Edge, including Vietnamese search, pagination focus and the manual copy dialog.

To replay the catalog checks, run `node tests/check_full_catalog_browser.mjs BROWSER PATH_TO_EXTRACTED_PKG/skill-catalog.html` with a Node.js runtime that provides WebSocket and a local Chrome or Edge executable path. This round used Node.js 24. The live model acceptance turns were not part of this verification round.

## Regression acceptance · 3 December 2026

Lock and package validation passed for the combined change. The default source suite ran 111 cases, with 110 passing and the opt-in Codex CLI lifecycle check skipped. In a separate run, the copied Portable harness passed all 71 tests against the verified, extracted ZIP, including the Codex CLI lifecycle check. Research provider responses used offline fixtures. This acceptance round did not execute the three live model turns required for activation of a new Full candidate.

## Current Full release

See the [Full.8 integration report](full8-integration.md) for the historical release checksum, observed model turns and usage results. The dated sections below describe earlier versions.

Use three checks when evaluating a new Full candidate.

1. Run the source suite. It verifies code behavior, including the rules that control which options the selector can return.
2. Build the candidate and run `python -B tests/check_full_plugin.py` against its ZIP. The checker verifies extraction, installed skill discovery and the first-ranked specialist on curated task-shaped queries. Save the JSON result alongside the candidate checksum.
3. Before activating a different installed candidate, run the three natural-language model cases against that exact checksum. Use the [maintenance commands](maintenance.md) and record failed or blocked turns in the acceptance report.

## Full.6 · 2 December 2026

34 source tests passed. The extracted and installed archive exposes 910 eligible methods, 139 explicit-only specialists and one implicit entry. See [the 240 decisions](full6-route-review.md). All 101 newly admitted methods ranked first on their declared domain query. They disappeared with an empty domain or a missing required scope. Kotlin patterns ranked first. All 334 Full.5 additions also ranked first on their name-derived queries. These tests exercise retrieval. They do not perform external operations.

Three independently scored Vietnamese model turns passed on Codex CLI 0.171.0-alpha.13.2. The candidate completed the regression fix, primary-source brief and source-to-parser handoff. Full.5 and Full.6 each ran once per prompt. Live evidence is under `dist/acceptance-full.6/`.

| Case | Input tokens Full.5 → Full.6 | Seconds Full.5 → Full.6 |
|---|---:|---:|
| engineering | 183882 → 184504 | 38.9 → 35.2 |
| research | 222960 → 184733 | 60.9 → 50.1 |
| hybrid | 313895 → 287575 | 83.8 → 78.8 |

## Full.5 · 2 December 2026

All 574 previously manual skills have a disposition in `full/extended-routes.json`. 334 entered stage-specific retrieval; 240 remain selectable directly. The installed registry has 809 eligible originals and one implicit entry. Of the 334 new specialists, name-derived domain queries placed 329 first and 333 within the first three. The Kotlin patterns specialist missed the shortlist for its generic domain query. These are retrieval checks, not real task executions.

33 source tests passed. The archive installed in an isolated home on Codex CLI 0.171.0-alpha.13.2. Three fresh Vietnamese turns passed on the extracted candidate. Engineering selected Superpowers TDD, Research selected Matt Research, and Hybrid used both. The event streams, independent assertions, durations and usage counters are in `dist/acceptance-full.5/`. Source documents were provided for reproducibility. Each version has one observation per case.

| Case | Input tokens Full.4 → Full.5 | Seconds Full.4 → Full.5 |
|---|---:|---:|
| Engineering | 272560 → 183882 | 46.9 → 38.9 |
| Research | 457032 → 222960 | 95.7 → 60.9 |
| Hybrid | 406165 → 313895 | 96.4 → 83.8 |

Across these three turns, input excluding cached tokens changed from 106253 to 88033. Output tokens changed from 6191 to 5579. Token counts are not invoice amounts.

## Full distribution · 2 December 2026

Candidate `1.1.0-full.4` passed three natural-language Vietnamese turns on Windows with Codex CLI `0.171.0-alpha.13.2`. The Full ZIP includes 1,049 original specialists across ten source trees, 475 eligible for automatic lookup and one implicitly enabled coordinator. A separate fresh installation reported 1,050 discoverable skills. Two builds from identical local Git objects produced SHA-256 `6946c33ebe6ba1f5615a7a8bf716ea2566368d03278da46f8bb25355c03dace5`. Lock validation, portable source validation and 32 unit/integration tests passed.

| Natural request | Observed method and acceptance | Seconds, Full.2 → Full.4 |
|---|---|---|
| Fix an empty-list average | Superpowers TDD, regression test and independent numeric check | 33.9 → 46.9 |
| Explain Python sort stability | Matt Research, cited CPython documentation, date, example and limitation | 57.3 → 95.7 |
| Derive and implement a strict date contract | Addy Source-Driven Development → Superpowers TDD, cited decision, leap-day acceptance and rejection tests | 60.6 → 96.4 |

The technical research fixtures contain the pinned primary CPython documents. These turns verify synthesis from supplied sources. Each version ran once per prompt, with different execution concurrency. All three candidate runs used more input tokens than the baseline. External connectors, live provider discovery and the remaining specialists were not exercised by these three turns.

The hybrid grader initially missed CPython's compact-date example `20191204`. Rechecking the same decision document with the corrected date matcher passed. The original score and CLI event stream are retained. Local evidence is under `dist/acceptance-full.4/` (install, per-case checks, usage and event streams). See `docs/maintenance.md` for the reproducible trial commands.

Use the packaged ZIP as input in a clean Codex home and a separate job workspace. Verify checksum and provenance, then install with the exact CLI commands in the README. The maintainer acceptance suite checks install, discovery, repeat install, task isolation, and a synthetic compatible upgrade/rollback while reading and resuming existing tasks. The staged artifacts and test harness do not require upstream installations.

Run the deterministic scenarios for the short repair, staged feature, scholarly brief and hybrid handoff. These exercise real helper commands and real project test invocations. For natural-language invocation and model-led execution, run the separate live suite with an explicitly authorized Codex home and budget. Record whether Codex loaded the installed SKILL.md and exercised its registry. Do not infer model behavior from discovery or deterministic helpers.

The source checkout's acceptance results identify observed commands, versions, outcomes and remaining gaps. Release checksum and machine-readable evidence are stored next to the built archive.

## Maintainer commands

Set `CER_RUN_CODEX=1` in the process environment and run `python -B -m unittest discover -s tests -p test_codex.py -v`. Set `CER_TEST_ARCHIVE` to an existing ZIP and `CER_CODEX_EVIDENCE` to a destination JSON path. To require an exact inventory, use a clean OS user and set `CER_STRICT_DISCOVERY=1`. A fresh `CODEX_HOME` alone may still detect host-level skills on an existing OS user.

For an authorized model run, use a separately signed-in home with a known budget. From the source root run `python tests/run_live_codex.py --home PATH --archive dist/codex-engineering-research-1.1.0.zip --evidence dist/acceptance/model.json --case bug --case research`. Add `--case feature`, `--case hybrid` or `--case experiment` as needed. This runner uses natural-language requests and distinguishes a tool-executed registry route from model claims.
