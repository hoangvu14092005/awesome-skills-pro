# Maintainer operations

- **Input** Source tree, explicit release request or reviewed reference commit.
- **Output** Validated deterministic archive or an explicit reference lock change.
- **Owner** Maintainer.
- **Dependency** Python, Git for upstream audit and Codex CLI for product acceptance.
- **Exit** Build matches the allowlist; installed acceptance outcomes are recorded.

Run `cer.py validate`, unit/contract scenarios, `cer.py build` and `cer.py verify-archive` into an empty directory. Run the installed-Codex suite in a separate home and target workspace. Record versions, results and blocked live checks. Publish only with separate authorization.

Use `cer.py upstreams check --remote` to verify historic pinned Git blobs. For a candidate update, manually review its README, manifests, relevant workflow/script and license before using `upstreams sync REPO --revision SHA`. Inspect the summary and rerun with `--apply` only after review. A changed license needs an explicit updated note. License and tooling decisions stay in the source audit. This command updates through Git blob reads and never executes upstream code.
