# Installation and isolation

1. Verify the archive checksum using `Get-FileHash -Algorithm SHA256 FILE.zip` in PowerShell or `sha256sum FILE.zip` on Linux. Compare the value with the adjacent checksum.
2. Extract into an empty local directory. Keep that directory as the source root.
3. To test without changing personal configuration, launch a dedicated shell and set `$env:CODEX_HOME = "C:/path/to/empty-test-home"` in PowerShell or `export CODEX_HOME=/path/to/empty-test-home` on POSIX. Choose a different workspace for the task. No upstream plugin is needed. Use an independently authorized login in that home if a live model turn is required.
4. Run the marketplace and install commands in [README](../README.md). Inspect `codex plugin list --json`, then start a new session in the task workspace.

The installed skill can find the package using its own file path. Running helpers from the standalone extraction is also supported. Package resources are read-only. Task files should be isolated from other tasks and protected according to the workspace's policies.
