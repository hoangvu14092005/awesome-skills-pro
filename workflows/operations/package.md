# Package identity and discovery

- **Input** Release archive, checksum and supported Codex CLI.
- **Output** Local marketplace registration, one installed plugin and one discoverable skill.
- **Owner** Operator.
- **Dependency** Codex CLI with portable plugins and local marketplace support.
- **Exit** The installed version matches the extracted archive and the new Codex session can see the skill.

Follow the README's two installation commands from a task workspace outside the package. Verify SHA-256 before installation, keep the extracted files available while the local catalog is registered, and check the result of `codex plugin list --json`. Start a new Codex session for discovery. Use a dedicated `CODEX_HOME` for acceptance. Do not put task state into the marketplace source. Handle an upgrade by switching the local source to a separate verified extraction and comparing versions and task state; keep the previous release for rollback.
