import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from support import ROOT, run
from cer.core import CerError, dump, load
from cer.package import check_upstreams, fetched_blobs, sync


class UpstreamPackageVerificationTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.lock = load(ROOT / "upstream.lock.json")
        self.lock_path = self.root / "upstream.lock.json"
        self.write_lock()

    def write_lock(self):
        self.lock_path.write_text(dump(self.lock), encoding="utf-8")

    def test_offline_lock_check_reads_only_metadata(self):
        with mock.patch("cer.package.git_bytes", side_effect=AssertionError("Unexpected Git command")):
            report = check_upstreams(self.root)

        self.assertEqual(report, {
            "sources": len(self.lock["sources"]),
            "blobs": sum(len(entry["files"]) for entry in self.lock["sources"]),
            "verification": "lock metadata only",
        })

    def test_duplicate_repository_is_rejected(self):
        self.lock["sources"][1]["repository"] = self.lock["sources"][0]["repository"]
        self.write_lock()

        with self.assertRaisesRegex(CerError, "duplicate repository"):
            check_upstreams(self.root)

    def test_locked_references_cannot_be_marked_as_redistributed(self):
        self.lock["sources"][0]["redistributed"] = True
        self.write_lock()

        with self.assertRaisesRegex(CerError, "reference-only upstreams"):
            check_upstreams(self.root)

    def test_lock_requires_nonblank_branch_and_license(self):
        entry = self.lock["sources"][0]
        for field in ("default_branch", "license"):
            for invalid in ("   ", 123):
                with self.subTest(field=field, invalid=invalid):
                    original = entry[field]
                    entry[field] = invalid
                    self.write_lock()
                    with self.assertRaisesRegex(CerError, "invalid upstream provenance"):
                        check_upstreams(self.root)
                    entry[field] = original

    def test_local_blob_audit_uses_commit_bytes(self):
        repo = self.root / "example-reference"
        hooks = self.root / "empty-hooks"
        repo.mkdir()
        hooks.mkdir()

        def git(*args):
            result = run("git", "-C", repo, "-c", f"core.hooksPath={hooks}",
                         "-c", "user.name=Archive test", "-c", "user.email=archive@example.test", *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()

        git("init", "-q", "--object-format=sha1")
        expected = b"Committed audit content\n"
        (repo / "README.md").write_bytes(expected)
        git("-c", "core.autocrlf=false", "add", "README.md")
        git("commit", "-q", "--no-gpg-sign", "-m", "Pin reference content")
        revision = git("rev-parse", "HEAD")
        (repo / "README.md").write_bytes(b"Changed worktree content\n")
        entry = {"repository": "https://github.com/example/reference", "files": [{"path": "README.md"}]}

        self.assertEqual(fetched_blobs(entry, revision, checkout=self.root), [
            {"path": "README.md", "sha256": hashlib.sha256(expected).hexdigest()},
        ])

    def test_sync_refuses_a_revision_that_differs_from_reviewed_head(self):
        entry = self.lock["sources"][0]
        original = self.lock_path.read_bytes()
        discovered = "f" * 40
        with mock.patch("cer.package.remote_head", return_value=("main", discovered)), \
                mock.patch("cer.package.fetched_blobs", side_effect=AssertionError("Unexpected fetch")):
            with self.assertRaisesRegex(CerError, f"review the new default revision before syncing: {discovered}"):
                sync(self.root, entry["repository"], entry["revision"], apply=True)

        self.assertEqual(self.lock_path.read_bytes(), original)

    def test_dry_run_reports_changed_files_but_preserves_lock(self):
        original = self.lock_path.read_bytes()
        entry = self.lock["sources"][0]
        revised = "f" * 40
        blobs = [dict(row, sha256="f" * 64) if row["path"] == "README.md" else row
                 for row in entry["files"]]
        with mock.patch("cer.package.remote_head", return_value=("next", revised)), \
                mock.patch("cer.package.fetched_blobs", return_value=blobs):
            report = sync(self.root, entry["repository"], revised)

        self.assertEqual(report["changed_audited_paths"], ["README.md"])
        self.assertEqual(report["default_branch"], "next")
        self.assertFalse(report["applied"])
        self.assertEqual(self.lock_path.read_bytes(), original)

    def test_license_sync_requires_nonblank_review_note(self):
        original = self.lock_path.read_bytes()
        entry = self.lock["sources"][1]
        revised = "f" * 40
        blobs = [dict(row, sha256="f" * 64) if row["path"] == "LICENSE" else row
                 for row in entry["files"]]
        with mock.patch("cer.package.remote_head", return_value=("next", revised)), \
                mock.patch("cer.package.fetched_blobs", return_value=blobs):
            for note in (None, "  "):
                with self.subTest(note=note):
                    with self.assertRaisesRegex(CerError, "supply --license-note"):
                        sync(self.root, entry["repository"], revised, license_note=note, apply=True)
                    self.assertEqual(self.lock_path.read_bytes(), original)
            report = sync(self.root, entry["repository"], revised,
                          license_note="Reviewed license text for this revision", apply=True)

        updated = load(self.lock_path)["sources"][1]
        self.assertTrue(report["applied"])
        self.assertEqual(updated["revision"], revised)
        self.assertEqual(updated["default_branch"], "next")
        self.assertEqual(updated["files"], blobs)
        self.assertEqual(updated["license"], "Reviewed license text for this revision")

    def test_sync_preserves_license_with_blank_optional_note(self):
        entry = self.lock["sources"][0]
        revised = "f" * 40
        with mock.patch("cer.package.remote_head", return_value=("next", revised)), \
                mock.patch("cer.package.fetched_blobs", return_value=entry["files"]):
            sync(self.root, entry["repository"], revised, license_note="  ", apply=True)

        updated = load(self.lock_path)["sources"][0]
        self.assertEqual(updated["revision"], revised)
        self.assertEqual(updated["license"], entry["license"])
