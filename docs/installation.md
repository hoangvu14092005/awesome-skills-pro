# Installation and isolation

Check the ZIP against the adjacent SHA-256 receipt from a trusted source. In PowerShell, run `Get-FileHash -Algorithm SHA256 FILE.zip` and compare the hash with `FILE.zip.sha256`. On Linux, run `sha256sum --check FILE.zip.sha256` from the directory containing both files.

Extract the ZIP into an empty directory. Keep that directory because Codex uses it as the local marketplace source. Run the command for the edition you extracted and replace the example path with its actual directory.

## Full

```sh
codex plugin marketplace add "./extracted-full" --json
codex plugin add codex-engineering-research@codex-engineering-research-full --json
```

If you built Full from source, the [Full archive checker](../README.md#install) can extract and test it for you. With `--keep-base`, the marketplace root is the `pkg` subdirectory of the selected directory.

## Portable

```sh
codex plugin marketplace add "./extracted-portable" --json
codex plugin add codex-engineering-research@codex-engineering-research-local --json
```

Inspect `codex plugin list --json` and open a new Codex session in the task workspace. The installed skill finds its package using its own file path. You can also run helpers from the standalone extraction.

## Test in a separate Codex home

Before running the installation commands, open a dedicated shell and set `$env:CODEX_HOME = "C:/path/to/empty-test-home"` in PowerShell or `export CODEX_HOME=/path/to/empty-test-home` on POSIX. Choose a separate task workspace. Use an independently authorized login if the test requires a live model turn. Close the dedicated shell to return to your normal environment.
