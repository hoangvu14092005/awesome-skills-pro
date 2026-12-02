# Codebase structure and impact

- **Input** Git workspace, task ID, symbol/file and bounded traversal direction.
- **Output** Task-local Python dependency index and explainable import paths.
- **Owner** Coordinator or an authorized read-scope worker.
- **Dependency** Python 3.10+, Git, and access to the target workspace.
- **Exit** The current snapshot passes freshness and consequential edges are checked in source.

Start with source search. Build the graph when a structural or impact question benefits from it. Example commands:

    cer.py graph build --workspace . --task impact --output .cer/tasks/impact/graph.json
    cer.py graph query --workspace . --task impact --index .cer/tasks/impact/graph.json --target src/pkg/api.py --direction impact --depth 3

Build indexes Python files reported by Git and records syntax-level definitions and static import edges. Override `--source-root` when necessary. Query accepts exact paths or unique top-level names and offers reverse impact or forward dependencies. Paths and distances show how a candidate was reached. It checks the fingerprint and refuses stale, foreign or ambiguous indices. Inspect diagnostics and source for each consequential path. Dynamic imports, generated wiring, calls, runtime behavior, and languages other than Python require source-native tools. Record reduced coverage, and use bounded source search when indexing is unavailable. Do not infer behavior from graph absence.
