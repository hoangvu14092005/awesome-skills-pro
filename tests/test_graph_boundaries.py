import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from support import Harness, put, run


class GraphBoundaryTests(unittest.TestCase):
    index = ".cer/tasks/scenario/graph.json"

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.h = Harness(Path(temporary.name))
        self.git("init", "-q")

    def git(self, *args):
        result = run("git", "-C", self.h.root, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def source(self, name, body):
        return put(self.h.root / name, body)

    def build(self, *options, ok=True):
        return self.h.cli("graph", "build", "--workspace", self.h.root,
                          "--task", self.h.task, "--output", self.index, *options, ok=ok)

    def query(self, target, *, direction="dependencies", depth=1, ok=True):
        return self.h.cli("graph", "query", "--workspace", self.h.root, "--task", self.h.task,
                          "--index", self.index, "--target", target, "--direction", direction,
                          "--depth", depth, ok=ok)

    def targets(self, target):
        return [row["file"] for row in self.query(target)["matches"]]

    @property
    def index_path(self):
        return self.h.root / self.index

    def test_ignored_untracked_python_files_do_not_appear_in_the_graph(self):
        self.source(".gitignore", "scratch/\n")
        self.source("scratch/generated.py", "def generated(): pass\n")
        self.source("worker.py", "def work(): pass\n")
        self.assertEqual(self.build()["files"], 1)
        self.assertIn("target not found: generated", self.query("generated", ok=False))

    def test_tracked_python_remains_visible_after_becoming_ignored(self):
        self.source("cached.py", "def tracked(): pass\n")
        self.git("add", "cached.py")
        self.source(".gitignore", "*.py\n")
        self.assertEqual(self.build()["files"], 1)
        self.assertEqual(self.query("tracked")["target"], "cached.py")

    def test_task_local_python_is_excluded_even_when_tracked(self):
        self.source(".cer/tasks/scenario/worker.py", "def checkpoint(): pass\n")
        self.git("add", "--force", ".cer/tasks/scenario/worker.py")
        self.source("worker.py", "def work(): pass\n")
        self.assertEqual(self.build()["files"], 1)
        self.assertIn("target not found: checkpoint", self.query("checkpoint", ok=False))

    def test_deleted_tracked_python_is_excluded_from_new_snapshots(self):
        removed = self.source("legacy.py", "def obsolete(): pass\n")
        self.git("add", "legacy.py")
        removed.unlink()
        self.source("current.py", "def current(): pass\n")
        self.assertEqual(self.build()["files"], 1)
        self.assertEqual(self.query("current")["target"], "current.py")

    def test_ignored_files_do_not_invalidate_existing_graph(self):
        self.source(".gitignore", "scratch.py\n")
        self.source("runner.py", "def run(): pass\n")
        self.build()
        self.source("scratch.py", "def cleanup(): pass\n")
        self.assertEqual(self.query("run")["target"], "runner.py")

    def test_untracked_python_addition_invalidates_existing_graph(self):
        self.source("original.py", "def original(): pass\n")
        self.build()
        self.source("added.py", "def added(): pass\n")
        self.assertIn("graph index is stale", self.query("original", ok=False))
        self.build()
        self.assertEqual(self.query("added")["target"], "added.py")

    def test_non_python_changes_do_not_invalidate_index(self):
        self.source("pipeline.py", "def pipeline(): pass\n")
        self.source("README.md", "First version")
        self.build()
        self.source("README.md", "Second version")
        self.assertEqual(self.query("pipeline")["target"], "pipeline.py")

    def test_repeated_builds_produce_identical_index_bytes(self):
        fixtures = {
            "src/pkg/use.py": "from . import inner\nimport pkg.inner\n",
            "src/pkg/inner.py": "async def run(): pass\n",
            "bad.py": "def bad syntax\n",
            "src/pkg/__init__.py": "",
        }
        for name, body in fixtures.items():
            self.source(name, body)
        first = self.build()
        payload = self.index_path.read_bytes()
        for name, body in reversed(list(fixtures.items())):
            (self.h.root / name).unlink()
            self.source(name, body)
        self.assertEqual(self.build(), first)
        self.assertEqual(self.index_path.read_bytes(), payload)

    def test_source_file_renames_invalidate_index_even_with_same_content(self):
        path = self.source("before.py", "def entry(): pass\n")
        self.build()
        path.rename(path.with_name("after.py"))
        self.assertIn("graph index is stale", self.query("entry", ok=False))
        self.build()
        self.assertEqual(self.query("entry")["target"], "after.py")

    def test_non_git_workspace_subdirectory_is_rejected(self):
        folder = self.source("nested/file.py", "def entry(): pass\n").parent
        error = self.h.cli("graph", "build", "--workspace", folder, "--task", self.h.task,
                           "--output", self.index, ok=False)
        self.assertIn("graph workspace must be the Git root", error)
        self.assertFalse((folder / self.index).exists())

    def test_external_libraries_do_not_create_internal_dependencies(self):
        self.source("job.py", "import pathlib\nfrom collections import deque\n")
        self.source("version.py", "__version__ = '1.0'\n")
        self.assertEqual(self.build()["import_edges"], 0)
        self.assertEqual(self.targets("job.py"), [])

    def test_nested_definitions_do_not_become_public_symbol_queries(self):
        self.source("entry.py", "class Handler:\n    def method(self): pass\n\nasync def start():\n    def nested(): pass\n")
        self.build()
        expected = [
            {"kind": "ClassDef", "line": 1, "name": "Handler"},
            {"kind": "AsyncFunctionDef", "line": 4, "name": "start"},
        ]
        self.assertEqual(self.query("start")["symbols"], expected)
        for name in ("method", "nested"):
            with self.subTest(name=name):
                self.assertIn(f"target not found: {name}", self.query(name, ok=False))

    def test_namespace_packages_without_init_have_static_edges(self):
        self.source("src/namespace/module.py", "VALUE = 3\n")
        self.source("runner.py", "from namespace import module\n")
        self.build()
        self.assertEqual(self.targets("runner.py"), ["src/namespace/module.py"])

    def test_package_initializer_relative_import_resolves_sibling(self):
        self.source("src/pkg/__init__.py", "from . import tool\n")
        self.source("src/pkg/tool.py", "def inspect(): pass\n")
        self.build()
        self.assertEqual(self.targets("src/pkg/__init__.py"), ["src/pkg/tool.py"])

    def test_relative_import_beyond_package_does_not_match_local_files(self):
        self.source("src/pkg/client.py", "from ... import service\n")
        self.source("src/service.py", "def run(): pass\n")
        self.build()
        self.assertEqual(self.targets("src/pkg/client.py"), [])

    def test_explicit_roots_resolve_multiple_source_directories(self):
        self.source("backend/service.py", "from shared import token\n")
        self.source("components/shared/token.py", "VALUE = 2\n")
        self.build("--source-root", "backend", "--source-root", "components")
        self.assertEqual(self.targets("backend/service.py"), ["components/shared/token.py"])
        self.assertEqual(json.loads(self.index_path.read_text(encoding="utf-8"))["source_roots"],
                         ["backend", "components"])

    def test_ambiguous_modules_are_reported_without_a_guessed_target(self):
        self.source("core/settings.py", "VALUE = 1\n")
        self.source("extensions/settings.py", "VALUE = 2\n")
        self.source("runner.py", "import settings\n")
        summary = self.build("--source-root", "core", "--source-root", "extensions")
        collision = {"path": "settings", "reason": "ambiguous module; local edges omitted"}
        self.assertEqual(summary["diagnostics"], [collision])
        result = self.query("runner.py")
        self.assertEqual(result["matches"], [])
        self.assertEqual(result["diagnostics"], [collision])

    def test_ambiguous_symbol_can_be_disambiguated_by_exact_path(self):
        self.source("alpha.py", "def configure(): pass\n")
        self.source("beta.py", "def configure(): pass\n")
        self.build()
        error = self.query("configure", ok=False)
        self.assertIn("ambiguous symbol; use an exact path", error)
        self.assertIn("alpha.py", error)
        self.assertIn("beta.py", error)
        self.assertEqual(self.query("beta.py")["target"], "beta.py")

    def test_cycles_yield_each_dependency_once(self):
        self.source("a.py", "import b\n")
        self.source("b.py", "import c\n")
        self.source("c.py", "import a\nimport b\n")
        self.build()
        matches = self.query("a.py", depth=10)["matches"]
        self.assertEqual(matches, [
            {"file": "b.py", "distance": 1, "path": ["a.py", "b.py"]},
            {"file": "c.py", "distance": 2, "path": ["a.py", "b.py", "c.py"]},
        ])

    def test_equal_distance_paths_choose_a_stable_shortest_trail(self):
        self.source("entry.py", "import zeta\nimport alpha\n")
        self.source("alpha.py", "import core\n")
        self.source("zeta.py", "import core\n")
        self.source("core.py", "VALUE = 1\n")
        self.build()
        matches = self.query("entry.py", depth=2)["matches"]
        self.assertEqual(matches[-1],
                         {"file": "core.py", "distance": 2, "path": ["entry.py", "alpha.py", "core.py"]})
        self.assertEqual([row["file"] for row in matches], ["alpha.py", "zeta.py", "core.py"])

    def test_depth_zero_returns_symbols_without_traversing(self):
        self.source("entry.py", "import helper\ndef start(): pass\n")
        self.source("helper.py", "def help(): pass\n")
        self.build()
        result = self.query("start", depth=0)
        self.assertEqual(result["matches"], [])
        self.assertEqual(result["symbols"][0]["name"], "start")

    def test_foreign_index_is_rejected_even_for_an_identical_tree(self):
        self.source("runner.py", "def run(): pass\n")
        self.build()
        other_workspace = self.h.base / "copy"
        shutil.copytree(self.h.root, other_workspace)
        error = self.h.cli("graph", "query", "--workspace", other_workspace, "--task", self.h.task,
                           "--index", self.index, "--target", "runner.py", ok=False)
        self.assertIn("incompatible graph or different task workspace", error)

    def test_graph_workspace_can_use_non_ascii_names(self):
        workspace = self.h.root.with_name("日本語")
        self.h.root.rename(workspace)
        self.h.root = workspace
        self.source("module.py", "def start(): pass\n")
        environment = dict(os.environ, PYTHONUTF8="0")
        result = run(sys.executable, self.h.cer, "graph", "build", "--workspace", workspace,
                     "--task", self.h.task, "--output", self.index, cwd=workspace, env=environment)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.query("start")["target"], "module.py")

    def test_query_rejects_malformed_index_with_rebuild_diagnostic(self):
        for payload in ("[]", "null", '{"unexpected": true}'):
            with self.subTest(payload=payload):
                self.source(self.index, payload)
                error = self.query("entry.py", ok=False)
                self.assertIn("incompatible graph or different task workspace", error)
                self.assertIn("rebuild it in the selected task workspace", error)
                self.assertNotIn("Traceback", error)

    def test_query_explains_how_to_rebuild_an_index_with_missing_or_wrong_fields(self):
        self.source("entry.py", "import runner\n")
        self.source("runner.py", "def run(): pass\n")
        self.build()
        valid = json.loads(self.index_path.read_text(encoding="utf-8"))
        for field, invalid in (
            ("fingerprint", None),
            ("nodes", []),
            ("imports", [["entry.py"]]),
            ("imports", [["entry.py", "absent.py"]]),
            ("diagnostics", {}),
        ):
            with self.subTest(field=field, invalid=invalid):
                put(self.index_path, {**valid, field: invalid})
                error = self.query("entry.py", ok=False)
                self.assertIn("rebuild it", error)
                self.assertEqual(json.loads(self.index_path.read_text(encoding="utf-8"))[field], invalid)
        for field in ("fingerprint", "nodes", "imports", "diagnostics"):
            with self.subTest(missing=field):
                put(self.index_path, {key: value for key, value in valid.items() if key != field})
                self.assertIn("rebuild it", self.query("entry.py", ok=False))

    def test_query_explains_how_to_rebuild_a_truncated_index(self):
        self.source(self.index, '{"schema_version": 1,')
        self.assertIn("rebuild it", self.query("entry.py", ok=False))

    def test_syntax_diagnostic_includes_line_and_other_files_stay_queryable(self):
        self.source("broken.py", "VALUE = 1\ndef malformed(\n")
        self.source("working.py", "def known(): pass\n")
        result = self.build()
        self.assertEqual(result["diagnostics"], [
            {"path": "broken.py", "reason": "parse error: SyntaxError", "line": 2},
        ])
        self.assertEqual(self.query("known")["target"], "working.py")
