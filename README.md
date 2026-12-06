# Awesome Skills Pro

[English](README.md) · [Tiếng Việt](README.vi.md)

![Awesome Skills Pro — Engineering and Research for Codex, connecting specialist methods in one plugin](docs/images/engineering-research-hero.png)

**A Codex plugin for software engineering and technical research, from a request to a verified result.**

Awesome Skills Pro brings methods from **11 Engineering and Research sources** into **Codex Engineering Research**. Describe the task, and Codex selects a suitable method for each step, reads the resources it needs, performs the work, and checks the outcome.

[Features](#features) · [Try it](#usage) · [Installation](#installation) · [How it works](#how-it-works) · [Sources](#sources) · [Contributing](#contributing)

<a id="features"></a>
## From bug fixes to design decisions

- **Engineering with verification.** Clarify requirements, investigate failures, implement changes, run tests, and review the affected behavior.
- **Research with traceable evidence.** Review literature, assess sources, distinguish findings from hypotheses, and document limitations.
- **Research connected to implementation.** Carry evidence through design decisions, acceptance criteria, and executable tests.
- **Methods selected for the task.** Load the expertise needed at the current stage. Small tasks follow a short path; larger tasks share one plan.
- **Reuse before expansion.** Ponytail methods help identify existing functionality, choose a sufficient change, and track technical debt.

<a id="usage"></a>
## Describe the task. Codex coordinates the steps.

After installation, open a new Codex chat in your project and describe what you need.

### Fix a bug

> Fix the average function so it returns None for an empty list. Add and run a regression test, then report the actual result.

**Expected deliverables** include the fix, a test that reproduces the failure, and its execution result. Codex chooses a debugging or implementation method suited to the problem.

### Investigate a technical question

> Write a brief on the stability of Python sorting. Use primary documentation, cite URLs, and record the access date and the limits of the conclusion.

**Expected deliverables** include a concise synthesis, sources supporting its claims, and the conditions under which they apply. Supply documents or ask for a search scoped by topic, version, and time period.

### Turn evidence into working software

> Read the Python documentation and design a parser that accepts only YYYY-MM-DD. Record the sources and decision, implement the parser, and test leap days, invalid dates, and compact date strings.

**Expected deliverables** follow the chain source → decision → acceptance criteria → code → tests.

You can also request a diff review, codebase architecture analysis, or “Find shortcut comments in the code and write a technical debt ledger.” To browse individual methods, open the offline HTML catalog included in the package.

<a id="installation"></a>
## Get started with Codex

**Requirements** are Python 3.10+, Git, uv, and a Codex CLI with the `codex plugin` command. Full.8 was acceptance-tested with CLI version `0.171.0-alpha.13.2`. Model runs require a Codex login. Tasks using external services need the appropriate accounts and resources.

### Build and install Full

Run these commands in your terminal:

```sh
git clone https://github.com/hoangvu14092005/awesome-skills-pro.git
cd awesome-skills-pro

uv run --with-requirements full/requirements-build.txt python scripts/build_full_plugin.py

python -B tests/check_full_plugin.py dist/codex-engineering-research-1.1.0-full.8.zip --keep-base dist/full8-check

codex plugin marketplace add ./dist/full8-check/pkg --json
codex plugin add codex-engineering-research@codex-engineering-research-full --json
```

The verification step checks the checksum and installs the package in a separate Codex home. The final two commands register the extracted package with your Codex configuration. Keep `dist/full8-check/pkg` after installation. If the verification directory already exists, choose a new name and update the registration path accordingly.

Open a **new chat in your project workspace** and try one of the requests above. The extracted package contains `skill-catalog.html` for browsing.

The builder fetches pinned revisions and produces a ZIP, checksum, provenance report, and catalog in `dist/`. Full is built locally under the licenses of its components. See the [Full guide](docs/full-plugin.md) for installation from an existing ZIP and [isolated installation](docs/installation.md) for testing with a separate configuration. Some linked guides are in Vietnamese.

### Update or roll back

Keep the previous extraction, build and verify the new version, then register the marketplace using the target directory. Start a new chat and check the version after switching. The [maintenance guide](docs/maintenance.md) describes replacement, recovery, and task-data checks.

<a id="how-it-works"></a>
## How the methods work together

![Architecture from a request through Codex, specialist selection, and pinned resources to results in the project workspace](docs/images/architecture.png)

The `engineering-research` skill is the automatic entry point. Codex identifies the goal and current stage. An offline helper searches the registry by stage, domain, and task authorization. Each lookup returns up to three candidates; instructions are read after checksum verification.

Execution uses the tools and permissions of the Codex session. Code, tests, documents, and results belong to the project workspace. Changes affecting external services must fit the authorized scope.

| Engineering | Research | Research → Engineering |
|---|---|---|
| Understand requirements → sufficient design → implement → test/review | Question → source discovery → assessment → synthesis and citation checks | Evidence → decision → acceptance criteria → implementation → evaluation |

## Status and verified scope

The current Full version is **1.1.0-full.8**, containing **1,053 specialist skills**. **914 skills are eligible for automatic selection**; the remaining skills can be invoked explicitly. One coordinating skill allows implicit invocation. Inclusion in the package, selection eligibility, and successful execution are separate verification milestones.

The three workflows illustrated above and one Ponytail debt-ledger scenario have run in Codex. The report records unverified areas and token measurements. Overall cost or latency savings have yet to be established. [Full.8 report](docs/full8-integration.md) · [Subsequent acceptance checks](docs/acceptance.md)

<a id="sources"></a>
## Methods from 11 sources

| Source | Contribution to this collection |
|---|---|
| [OpenAI Plugins](https://github.com/openai/plugins) | Packaging conventions, discovery, and service-specific expertise. |
| [Matt Pocock](https://github.com/mattpocock/skills) | Requirements, domain modeling, design, and technical research. |
| [Superpowers](https://github.com/obra/superpowers) | Planning, debugging, TDD, and verification. |
| [Addy Osmani](https://github.com/addyosmani/agent-skills) | Review and production quality. |
| [Last30Days](https://github.com/mvanhorn/last30days-skill) | Recent discovery and community signals. |
| [Academic Research Skills](https://github.com/Imbad0202/academic-research-skills-codex) | Literature reviews and academic citation practices. |
| [AI Research Skills](https://github.com/Orchestra-Research/AI-Research-SKILLs) | AI/ML, experiments, evaluation, and reproducibility. |
| [Graphify](https://github.com/Graphify-Labs/graphify) | Codebase structure and dependency analysis. |
| [Planning with Files](https://github.com/OthmanAdi/planning-with-files) | Durable file-based plans and progress. |
| [ECC](https://github.com/affaan-m/ECC) | Domain methods, context management, and evaluation. |
| [Ponytail](https://github.com/DietrichGebert/ponytail) | Sufficient changes, review, audits, and technical debt tracking. |

The first ten sources are pinned in `upstream.lock.json`; Ponytail is pinned in `full/ponytail.lock.json`. Artifacts record revisions, checksums, and licenses for imported components. Maintainers review content, distribution rights, and compatibility before updating a source. [Provenance and attribution](THIRD_PARTY_NOTICES.md)

<a id="contributing"></a>
## Contributing

Start with `full/skills/engineering-research/` for orchestration, `full/*.json` for selection rules, or `scripts/build_full_plugin.py` for packaging. Tests live in `tests/`.

Describe the problem, observable behavior change, and verification evidence in a contribution. For new skills or upstream content, include the source, revision, license, and conditions of use. Development conventions are in `AGENTS.md`.

Run these checks before building:

```sh
uv lock --check
python scripts/cer.py validate
python -B -m unittest discover -s tests -v
```

Routing and runtime changes require checks against an extracted artifact. Replacing the active installation requires all three naturally selected Codex workflows to pass on that exact candidate. See [maintenance](docs/maintenance.md) and [README maintenance](docs/readme-maintenance.md) for acceptance, change history, and image updates.

<details>
<summary>Portable edition and repository layout</summary>

Alongside Full, the repository maintains portable version `1.1.0` with CER's original workflows, schema-based state, and helpers. Build it with `python scripts/cer.py build`. It uses the `codex-engineering-research-local` marketplace. See [portable architecture](docs/architecture.md) and [usage](docs/usage.md).

```text
full/          Full entry skill, selector, and source metadata
scripts/       Build, usage comparison, and internal CLI
tests/         Logic, artifact, and workflow checks
src/cer/       Portable helpers
workflows/     Portable workflows and references
docs/          Guides, images, and acceptance reports
examples/      Examples by mode
```

</details>

## License

Original CER code is licensed under [MIT](LICENSE). Full components retain their own licenses, including the Academic Research Suite's noncommercial restriction. Read the [third-party notices](THIRD_PARTY_NOTICES.md) before use or redistribution.

[Changelog](CHANGELOG.md) · [Full guide](docs/full-plugin.md) · [Acceptance](docs/acceptance.md) · [Maintenance](docs/maintenance.md)

[Offline native/custom trial receipt audit](docs/trial-audit.md).
