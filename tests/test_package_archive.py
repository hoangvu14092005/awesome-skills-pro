import hashlib
import os
import stat
import sys
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from support import ROOT, run
from cer.core import CerError, dump, load
from cer.package import build, verify_archive


class ArchiveVerificationTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.directory = Path(workspace.name)
        self.result = build(output=self.directory / "release")
        self.archive = Path(self.result["archive"])
        self.receipt = Path(self.result["provenance"])
        self.extracted = self.directory / "verified"

    def edit_receipt(self, update):
        receipt = load(self.receipt)
        update(receipt)
        self.receipt.write_text(dump(receipt), encoding="utf-8")

    def test_failed_receipt_verification_allows_retry(self):
        original = self.receipt.read_bytes()
        self.extracted.mkdir()
        self.edit_receipt(lambda receipt: receipt.update(license="Unknown"))
        with self.assertRaisesRegex(CerError, "provenance receipt"):
            verify_archive(self.archive, self.extracted)

        self.assertEqual(list(self.extracted.iterdir()), [])
        self.receipt.write_bytes(original)
        report = verify_archive(self.archive, self.extracted)

        self.assertEqual(report["sha256"], self.result["sha256"])
        self.assertTrue((self.extracted / "plugin.json").is_file())

    def test_nonempty_destination_keeps_existing_file(self):
        self.extracted.mkdir()
        original = self.extracted / "notes.txt"
        original.write_bytes(b"maintainer notes")
        with self.assertRaisesRegex(CerError, "empty directory"):
            verify_archive(self.archive, self.extracted)

        self.assertEqual(list(self.extracted.iterdir()), [original])
        self.assertEqual(original.read_bytes(), b"maintainer notes")

    def test_checksum_requires_the_matching_archive_filename(self):
        checksum = self.archive.with_suffix(".zip.sha256")
        checksum.write_text(f"{self.result['sha256']}  another-release.zip\n", encoding="utf-8")

        with self.assertRaisesRegex(CerError, "checksum mismatch"):
            verify_archive(self.archive, self.extracted)
        self.assertFalse(self.extracted.exists())

    def test_per_file_receipt_digest_must_match(self):
        self.edit_receipt(lambda receipt: receipt["files"]["README.md"].update(sha256="0" * 64))

        with self.assertRaisesRegex(CerError, "provenance file hash mismatch: README.md"):
            verify_archive(self.archive, self.extracted)
        self.assertFalse(self.extracted.exists())

    def test_provenance_tracks_the_exact_reference_lock(self):
        self.edit_receipt(lambda receipt: receipt["reference_provenance"].reverse())

        with self.assertRaisesRegex(CerError, "provenance receipt"):
            verify_archive(self.archive, self.extracted)
        self.assertFalse(self.extracted.exists())

    def test_provenance_cannot_list_an_unshipped_file(self):
        def add_record(receipt):
            receipt["files"]["not-shipped.txt"] = receipt["files"]["README.md"]

        self.edit_receipt(add_record)
        with self.assertRaisesRegex(CerError, "provenance receipt"):
            verify_archive(self.archive, self.extracted)

    def test_receipt_inventory_and_file_classification(self):
        receipt = load(self.receipt)
        with zipfile.ZipFile(self.archive) as archive:
            self.assertEqual(set(receipt["files"]), set(archive.namelist()))
            for name in ("README.md", "docs/images/engineering-research-hero.png"):
                self.assertEqual(receipt["files"][name], {
                    "sha256": hashlib.sha256(archive.read(name)).hexdigest(),
                    "classification": "original implementation",
                })
        self.assertEqual(receipt["third_party_files"], [])

    def test_archive_uses_canonical_timestamp_and_member_modes(self):
        with zipfile.ZipFile(self.archive) as archive:
            self.assertEqual({row.date_time for row in archive.infolist()}, {(1980, 1, 1, 0, 0, 0)})
            self.assertEqual({row.create_system for row in archive.infolist()}, {3})
            self.assertEqual({row.external_attr >> 16 for row in archive.infolist()},
                             {stat.S_IFREG | 0o644})
            self.assertEqual({row.compress_type for row in archive.infolist()}, {zipfile.ZIP_STORED})

    def test_build_from_source_ignores_unlisted_local_files(self):
        verify_archive(self.archive, self.extracted)
        (self.extracted / ".env.test").write_text("DEMO_MODE=true", encoding="utf-8")
        (self.extracted / "local-notes.md").write_text("Local draft", encoding="utf-8")
        for capability in load(ROOT / "capabilities.json")["capabilities"]:
            for name in capability["tests"]:
                target = self.extracted / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / name).read_bytes())
        rebuilt = build(root=self.extracted, output=self.directory / "second")

        self.assertEqual(rebuilt["sha256"], self.result["sha256"])
        with zipfile.ZipFile(rebuilt["archive"]) as archive:
            self.assertNotIn(".env.test", archive.namelist())
            self.assertNotIn("local-notes.md", archive.namelist())

    def test_builder_rejects_file_count_that_verifier_cannot_accept(self):
        verify_archive(self.archive, self.extracted)
        allowlist = self.extracted / "package-files.json"
        names = load(allowlist)["files"]
        for number in range(301 - len(names)):
            name = f"sample-{number:03}.txt"
            (self.extracted / name).write_text("Example", encoding="utf-8")
            names.append(name)
        allowlist.write_text(dump({"files": names}), encoding="utf-8")
        output = self.directory / "oversize"

        with self.assertRaisesRegex(CerError, "archive exceeds validation bounds"):
            build(root=self.extracted, output=output, source=False)
        self.assertFalse(list(output.glob("*.zip*")))

    def test_rebuild_is_independent_of_source_line_endings_and_mtime(self):
        verify_archive(self.archive, self.extracted)
        readme = self.extracted / "README.md"
        original = readme.read_bytes()
        readme.write_bytes(original.replace(b"\n", b"\r\n"))
        os.utime(readme, (1_000_000_000, 1_000_000_000))

        rebuilt = build(root=self.extracted, output=self.directory / "second", source=False)

        self.assertEqual(Path(rebuilt["archive"]).read_bytes(), self.archive.read_bytes())
        self.assertEqual(Path(rebuilt["provenance"]).read_bytes(), self.receipt.read_bytes())

    def test_zip_members_use_sorted_allowlist_order(self):
        listed = load(ROOT / "package-files.json")["files"]
        with zipfile.ZipFile(self.archive) as archive:
            self.assertEqual(archive.namelist(), sorted(listed))

    def test_byte_change_is_rejected_before_extraction(self):
        with self.archive.open("ab") as saved:
            saved.write(b"accidental transfer suffix")

        with self.assertRaisesRegex(CerError, "archive checksum mismatch"):
            verify_archive(self.archive, self.extracted)
        self.assertFalse(self.extracted.exists())

    def test_changed_member_timestamp_is_rejected(self):
        changed = self.archive.with_name("altered-time.zip")
        with zipfile.ZipFile(self.archive) as original, zipfile.ZipFile(changed, "w") as rebuilt:
            for entry in original.infolist():
                contents = original.read(entry)
                if entry.filename == "README.md":
                    entry.date_time = (2025, 1, 1, 0, 0, 0)
                rebuilt.writestr(entry, contents)
        checksum = hashlib.sha256(changed.read_bytes()).hexdigest()
        changed.with_suffix(".zip.sha256").write_text(f"{checksum}  {changed.name}\n", encoding="utf-8")

        with self.assertRaisesRegex(CerError, "invalid ZIP entry: README.md"):
            verify_archive(changed, self.extracted)
        self.assertFalse(self.extracted.exists())

    def test_extract_to_empty_current_directory_preserves_directory_identity(self):
        self.extracted.mkdir()
        original_inode = self.extracted.stat().st_ino
        result = run(sys.executable, ROOT / "scripts/cer.py", "verify-archive", self.archive,
                     "--extract-to", ".", cwd=self.extracted)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.extracted.stat().st_ino, original_inode)
        self.assertTrue((self.extracted / "plugin.json").is_file())
        self.assertFalse(list(self.extracted.glob(".cer-verify-*")))
