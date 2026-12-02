from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from support import put, run
from cer.core import CerError
from cer.graph import build, query


class GraphTests(unittest.TestCase):
    def test_dependencies_impact_and_freshness(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(run("git", "init", "-q", root).returncode, 0)
            put(root / "src/pkg/__init__.py", "# package")
            put(root / "src/pkg/base.py", "def storage(): return 1\n")
            put(root / "src/pkg/middle.py", "from .base import storage\n")
            put(root / "application.py", "import pkg.middle\n")
            put(root / "broken.py", "def syntax error\n")
            index = ".cer/tasks/one/graph.json"
            result = build(root, "one", index)
            self.assertEqual(result["files"], 5)
            self.assertEqual(result["diagnostics"][0]["path"], "broken.py")
            impact = query(root, "one", index, "storage", "impact", 2)
            self.assertEqual(impact["matches"][-1]["path"],
                             ["src/pkg/base.py", "src/pkg/middle.py", "application.py"])
            dependency = query(root, "one", index, "application.py", "dependencies", 1)
            self.assertIn("src/pkg/middle.py", [m["file"] for m in dependency["matches"]])
            with self.assertRaisesRegex(CerError, "belongs to its task|another task"):
                query(root, "two", index, "storage", "impact", 1)
            put(root / "src/pkg/base.py", "def storage(): return 2\n")
            with self.assertRaisesRegex(CerError, "stale"):
                query(root, "one", index, "storage", "impact", 1)
