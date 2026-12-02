# Task state and resume

- **Input** Target workspace, explicit task ID, coordinator session and accepted criteria.
- **Output** Validated Markdown state, notes and linked artifacts.
- **Owner** Coordinator.
- **Dependency** Python 3.10+, with Git for commit revision detection.
- **Exit** The plan and referenced artifacts can be re-read in the same workspace.

Use `python <plugin-root>/scripts/cer.py` with these subcommands. Examples use `--workspace .`, which means the target workspace, and `--session demo-1`, the coordinator's session token.

- Write a JSON array such as `[{"id":"R1","text":"Negative inputs return a typed error"}]` in the workspace and run `state init --workspace . --task api-errors --session demo-1 --mode ENGINEERING --goal "Expose stable validation errors" --criteria criteria.json --next-action "Inspect API callers"`.
- Store stable outputs in `.cer/tasks/api-errors/outputs/` or as project-relative files. Record observations in `findings.md` and dated command results in `progress.md`. A worker uses a separate output path.
- Write a JSON evidence object with `id`, `kind` (`source`, `command`, `experiment`, `inspection`), `status` (`pass`, `fail`, `blocked`, `skipped`), `detail` and `locator`. Use the actual command and result for tests. Run `state update --workspace . --task api-errors --session demo-1 --generation 0 --output requirements .cer/tasks/api-errors/outputs/requirements.md --evidence evidence.json --next-action "Decide the API design" --advance`. For other stages use the output kind from the registry.
- Run `state show` for the current generation and `state resume` with the same workspace, task and session to check artifacts and Git HEAD. Inspect drift before re-recording revised artifacts. Use `--refresh-revision` after checking a new revision and preserving the relevant evidence. For deliberate coordinator takeover use `state update --transfer NEW_SESSION` with the existing session and current generation. Preserve the task ID. Without Git, checkpoint hashes still check linked files.
- Run `state migrate` explicitly on a supported v1 plan. Keep the generated backup. Unsupported future schemas and foreign workspace copies require manual recovery.
