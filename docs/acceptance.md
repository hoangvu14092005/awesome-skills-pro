# Acceptance procedure

Use the packaged ZIP as input in a clean Codex home and a separate job workspace. Verify checksum and provenance, then install with the exact CLI commands in the README. The maintainer acceptance suite checks install, discovery, repeat install, task isolation, and a synthetic compatible upgrade/rollback while reading and resuming existing tasks. The staged artifacts and test harness do not require upstream installations.

Run the deterministic scenarios for the short repair, staged feature, scholarly brief and hybrid handoff. These exercise real helper commands and real project test invocations. For natural-language invocation and model-led execution, run the separate live suite with an explicitly authorized Codex home and budget. Record whether Codex loaded the installed SKILL.md and exercised its registry. Do not infer model behavior from discovery or deterministic helpers.

The source checkout's acceptance results identify observed commands, versions, outcomes and remaining gaps. Release checksum and machine-readable evidence are stored next to the built archive.

## Maintainer commands

Set `CER_RUN_CODEX=1` in the process environment and run `python -B -m unittest discover -s tests -p test_codex.py -v`. Set `CER_TEST_ARCHIVE` to an existing ZIP and `CER_CODEX_EVIDENCE` to a destination JSON path. To require an exact inventory, use a clean OS user and set `CER_STRICT_DISCOVERY=1`. A fresh `CODEX_HOME` alone may still detect host-level skills on an existing OS user.

For an authorized model run, use a separately signed-in home with a known budget. From the source root run `python tests/run_live_codex.py --home PATH --archive dist/codex-engineering-research-1.0.0.zip --evidence dist/acceptance/model.json --case bug --case research`. Add `--case feature`, `--case hybrid` or `--case experiment` as needed. This runner uses natural-language requests and distinguishes a tool-executed registry route from model claims.
