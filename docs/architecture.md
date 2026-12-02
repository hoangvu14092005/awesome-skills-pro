# Architecture

The portable Agent Plugins 1.0 manifest is at the repository root. The Codex overlay is inside that manifest. The local marketplace has one root-relative entry. The installed skill derives the plugin root from the discovered skill path and uses the shipped registry and workflow documents. Codex owns language understanding, tools and instruction priority. CER owns its stage rules, evidence contracts and local helpers.

The registry declares required capabilities, optional selections and exit artifacts for every stage and the short route. Mode selection is a semantic decision by the public skill. The `route` helper resolves the allowed stage, its required module paths, optional capabilities and output gate. State advances only after the coordinator attaches a validated artifact and a real evidence item. Workers can write isolated outputs when delegation is authorized.

Task state lives under the target workspace. The plan embeds one JSON object between Markdown delimiters. The state service binds the plan to a workspace and a coordinator session, protects updates with an OS lock, rejects stale generations and writes by atomic replacement. Findings and progress are separate notes. Task IDs are explicit.

Network discovery adapters are keyless, use fixed HTTPS endpoints, cap requests and return source leads. The shared research workflow assesses the underlying evidence. Python imports and syntax produce the local dependency index. It includes diagnostics and a freshness fingerprint. Training and inference plans use Codex tools and project runners; the included CPU experiment has a reproducibility receipt.

The source audit classified all ten inputs as references. Source implementation is original. Runtime requires Python 3.10+ for helpers. Git is needed for tracked-file graph indexing and upstream audits. Codex CLI 0.171.0-alpha.13.2 is the minimum tested version for standalone ZIP installation and discovery.

- [Official package and marketplace format](https://developers.openai.com/plugins/build/plugins)
- [Agent Plugins schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json)
- [Codex CLI reference](https://learn.chatgpt.com/docs/cli/reference)
- [Skill invocation policy](https://learn.chatgpt.com/docs/build-skills)
