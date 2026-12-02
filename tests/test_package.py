from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from support import ROOT, run
from cer.core import CerError, dump, load
from cer.package import build, check_upstreams, validate_root, verify_archive


class PackageTests(unittest.TestCase):
    def test_readme_png_survives_packaging_and_invalid_png_is_rejected(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            archive = Path(build(output=base / "dist")["archive"])
            extracted = base / "plugin"
            verify_archive(archive, extracted)
            image = "docs/images/engineering-research-hero.png"
            self.assertEqual((extracted / image).read_bytes(), (ROOT / image).read_bytes())
            (extracted / image).write_bytes(b"invalid image")
            with self.assertRaisesRegex(CerError, "invalid PNG release input"):
                validate_root(extracted)

    def test_deterministic_build_allowlist_and_isolated_helper(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            first = build(output=base / "one")
            second = build(output=base / "two")
            self.assertEqual(first["sha256"], second["sha256"])
            self.assertEqual(Path(first["archive"]).read_bytes(), Path(second["archive"]).read_bytes())
            extracted = base / "plugin with spaces"
            actual = verify_archive(Path(first["archive"]), extracted)
            self.assertEqual(actual["files"], first["files"])
            self.assertFalse(list(extracted.rglob("*.egg-info")))
            workspace = base / "outside"
            workspace.mkdir()
            import sys
            runtime = run(sys.executable, extracted / "scripts/cer.py", "validate", "--artifact", cwd=workspace)
            self.assertEqual(runtime.returncode, 0, runtime.stderr)
            self.assertFalse(list(extracted.rglob("__pycache__")))
            (extracted / "extra.txt").write_text("not in archive", encoding="utf-8")
            with self.assertRaisesRegex(CerError, "unexpected artifact files"):
                validate_root(extracted)

    def test_checksum_required_and_upstream_lock(self):
        self.assertEqual(check_upstreams(ROOT)["sources"], 10)
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            archive = Path(build(output=base / "dist")["archive"])
            archive.with_suffix(".zip.sha256").write_text("bad sha", encoding="utf-8")
            with self.assertRaisesRegex(CerError, "checksum"):
                verify_archive(archive, base / "plugin")

    def test_builder_rejects_missing_screening_or_evaluation_helpers(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            archive = Path(build(output=base / "dist")["archive"])
            extracted = base / "plugin"
            verify_archive(archive, extracted)
            allowlist = extracted / "package-files.json"
            original = load(allowlist)
            for missing in ("src/cer/screening.py", "src/cer/evaluation.py"):
                with self.subTest(missing=missing):
                    allowlist.write_text(dump({"files": [name for name in original["files"] if name != missing]}),
                                         encoding="utf-8")
                    with self.assertRaisesRegex(CerError, "package dependency closure missing"):
                        validate_root(extracted)
