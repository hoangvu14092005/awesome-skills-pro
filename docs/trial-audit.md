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
