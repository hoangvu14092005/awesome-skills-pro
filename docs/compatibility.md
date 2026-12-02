# Compatibility

| Component | Target |
| --- | --- |
| Codex CLI | 0.171.0-alpha.13.2 is the minimum tested version for installation and discovery. See the acceptance report for verified operations and remaining model-turn gates. Other Codex versions are unverified. |
| Agent Plugins | Official 1.0.0 portable root manifest and OpenAI extension. |
| Python | 3.10 or newer. Standard library runtime. See test evidence for versions used. |
| Git | Lookup and graph use local Git; maintainer audit uses Git network access. |
| uv | Dependency-free lock. No virtual environment is shipped. |
| Research network | Optional public requests to GitHub, Hacker News, Crossref and arXiv. Host network policy and rate limits apply. |

The release uses the portable manifest alone. ZIP installation and discovery were verified on Linux and Windows with the listed CLI version. No compatibility manifest means there is no precedence combination in this package. No plugin hooks or MCP servers are present, so plugin hook trust and MCP runtime tests are inapplicable. Codex-native tools can have their own configuration and authorization. See [acceptance](acceptance.md).
