# Offline skill trial audit

This maintainer utility checks whether native/custom trial receipts describe a
comparable experiment. It does not launch models, install skills, grant scopes,
or establish whether a recorded statement is true. Use independent graders and
retain original traces. Example cases are development fixtures, not held-out data.

Profiles identify CLI, model, reasoning effort, common configuration, tools,
authorization scopes, workspace snapshot and canonical method instructions.
The common configuration digest excludes the intentionally different routing
configuration; retain the full effective configuration separately in the trace.
Run receipts bind their profile and case through canonical JSON fingerprints.
Failed, blocked, skipped and timed-out attempts remain in comparisons.

Implementation and validation commands are documented below as they become available.

Case fingerprints include prompts, fixture hashes and acceptance criteria. A
receipt from an earlier grading contract must not be relabelled as a new run.

Unknown receipt fields are rejected. Store host-specific trace metadata separately;
do not smuggle an override such as `force_success` into an audit input.

Run `python -B <plugin-root>/scripts/trial_audit.py --help` for the available
read-only commands. Help never starts a model or reads an authenticated account.

Successful validation writes one JSON result to stdout. Invalid evidence returns
exit code 2 with a diagnostic on stderr and no partial success report.


## Run the offline checks

From an arbitrary task workspace, use the absolute installed script path:

```text
python -B <root>/scripts/trial_audit.py validate-profile <native-profile.json>
python -B <root>/scripts/trial_audit.py validate-case <case.json>
python -B <root>/scripts/trial_audit.py validate-run <profile.json> <case.json> <run.json>
python -B <root>/scripts/trial_audit.py compare <native.json> <custom.json> <cases.json> <runs.json>
```

The examples under `examples/trials` are synthetic development fixtures. Replace
CLI/model/configuration/workspace/selector identities before a real experiment.
The profiles share canonical method bytes but intentionally differ in invocation
policy. Common configuration hashes exclude those planned treatment differences.
Copy each case's fixture files from `examples/trials/fixtures` into a new task
workspace and verify the listed hashes before issuing the prompt.

For native trials, use direct skill discovery/invocation without CER lookup.
For custom trials, pin the helper and catalog and retain the lookup trace. Do not
modify Full's implicit-invocation policy globally to create an experimental arm.
Use separate controlled profiles; a fresh CODEX_HOME alone does not prove that
host-level skills were excluded. Save the effective inventory and configuration.

## Grade and interpret results

A run binds `profile_sha256` and `case_sha256` to `fingerprint(document)`, which
hashes sorted, indented UTF-8 JSON with a final newline. `trace_sha256` identifies
the original execution trace. This checker validates the supplied digest syntax;
the maintainer must independently hash and retain the actual trace. A supplied
receipt is never proof that a model used a skill or that a statement is correct.

Every acceptance criterion needs a named check. A pass requires all checks to
pass; skipped checks do not silently pass. Nonpassing runs retain a reason.
Missing usage stays missing. Comparisons include failure, timeout, skipped and
blocked attempts, plus their available usage and elapsed time. Token expenditure
per success is not a currency invoice. p95 uses nearest rank and needs enough
samples to be informative. Replicates of one task are not independent tasks.

The report is descriptive and contains no superiority or significance claim.
An independent grader must assess semantic correctness, authorization boundaries,
instruction fidelity and actual routing from traces. Keep development fixtures
separate from held-out evaluation cases and register thresholds before testing.

The default source suite checks the development corpus, fixture hashes and an
explicitly synthetic paired comparison. It makes no live-model quality claim.
