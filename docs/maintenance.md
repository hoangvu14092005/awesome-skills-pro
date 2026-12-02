# Maintenance

For the Full distribution run the source suite, build with `scripts/build_full_plugin.py`, then run `python -B tests/check_full_plugin.py <zip> --keep-base <new-trial-directory> --evidence <install.json>`. On Windows, `tests/run_full_trial.ps1 -TrialRoot <trial-directory> -CodexExe <standalone-codex.exe> -Evidence <evidence-directory>` exercises three real model turns using the existing Codex login and a temporary process-scoped marketplace. Each case gets a fresh workspace. Keep raw event streams local. Activate the candidate only after all three pass against its checksum. Record the prior marketplace path for rollback. Provider quota errors block activation.

Use the version in `plugin.json` as authoritative. Keep schema revisions independent of the product version. Change the release changelog, run `uv lock --check`, source checks and `python scripts/cer.py build`. Verify the ZIP into an empty directory with `verify-archive`. Published releases require separate authorization. CI keeps build artifacts as run outputs.

The upstream lock records reference blob hashes. `upstreams check --remote` verifies those pinned bytes. For a new release audit the candidate from scratch, then run the maintenance workflow's explicit sync. Build ignores unlisted local files, including credentials, git metadata, environments and task state. The archive has deterministic timestamps, ordering and modes.

Task state v2 reads the explicit v1 legacy layout after a checked migration. Run `state migrate` with the current coordinator. The captured v1 Markdown is saved as `task_plan.v1.md.bak`. For manual recovery, verify the backup matches the intended workspace and the older runtime supports its schema. Preserve the current plan and notes before restoring a copy of the backup, since newer changes would otherwise disappear from the active plan. Future unrecognized versions fail before mutation. Release updates with compatible schemas need no task migration.

See [the maintainer workflow](../workflows/operations/maintenance.md) and [acceptance](acceptance.md).
