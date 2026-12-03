import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from support import run
from cer.core import CerError, dump, load
from cer.package import build, validate_root, verify_archive


class PackageSourceValidationTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.directory = Path(workspace.name)
        result = build(output=self.directory / "release")
        self.root = self.directory / "plugin"
        verify_archive(Path(result["archive"]), self.root)

    def test_nonstring_version_has_a_clean_cli_diagnostic(self):
        path = self.root / "plugin.json"
        manifest = load(path)
        manifest["version"] = 1
        path.write_text(dump(manifest), encoding="utf-8")
        result = run(sys.executable, self.root / "scripts/cer.py", "validate", "--artifact",
                     cwd=self.directory)

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("invalid portable manifest identity, schema or SemVer", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_case_insensitive_duplicate_filenames_are_rejected(self):
        path = self.root / "package-files.json"
        allowlist = load(path)
        allowlist["files"].append("readme.md")
        path.write_text(dump(allowlist), encoding="utf-8")

        with self.assertRaisesRegex(CerError, "case collision in allowlist"):
            validate_root(self.root)
