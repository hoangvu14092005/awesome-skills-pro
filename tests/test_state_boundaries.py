import shutil
import tempfile
import unittest
from pathlib import Path

from support import Harness, put


class StateBoundaryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.h = Harness(Path(temporary.name))

    @property
    def plan_path(self):
        return self.h.root / f".cer/tasks/{self.h.task}/task_plan.md"

    def update(self, *options, ok=True):
        data = self.h.cli("state", "update", *self.h.selector,
                          "--generation", self.h.generation, *options, ok=ok)
        if ok:
            self.h.generation = data["generation"]
        return data

    def show(self):
        return self.h.cli("state", "show", "--workspace", self.h.root, "--task", self.h.task)

    def evidence(self, identity, kind="inspection", status="pass"):
        return {"id": identity, "kind": kind, "status": status,
                "detail": "Recorded check", "locator": "progress.md"}

    def test_retry_preserves_notes_from_partial_initialization(self):
        note = put(self.plan_path.with_name("findings.md"), "A note from the first attempt")
        plan = self.h.init()
        self.assertEqual(note.read_text(encoding="utf-8"), "A note from the first attempt")
        self.assertTrue(self.plan_path.with_name("progress.md").is_file())
        self.assertEqual(self.h.cli("state", "resume", *self.h.selector), plan)

    def test_repeated_initialization_preserves_existing_checkpoint(self):
        self.h.init()
        previous = self.update("--next-action", "Continue from the checkpoint")
        original = self.plan_path.read_bytes()
        criteria = put(self.h.base / "new-criteria.json", [{"id": "R2", "text": "Do other work"}])
        error = self.h.cli("state", "init", *self.h.selector, "--mode", self.h.mode,
                           "--goal", "Replace the task", "--criteria", criteria,
                           "--next-action", "Start over", ok=False)
        self.assertIn("task already exists", error)
        self.assertEqual(self.plan_path.read_bytes(), original)
        self.assertEqual(self.show(), previous)

    def test_resume_rejects_a_checkpoint_copied_to_another_workspace(self):
        self.h.init()
        copy = self.h.base / "copied-workspace"
        shutil.copytree(self.h.root, copy)
        error = self.h.cli("state", "resume", "--workspace", copy, "--task", self.h.task,
                           "--session", self.h.session, ok=False)
        self.assertIn("bound to another workspace or task ID", error)
        self.assertEqual(self.h.cli("state", "resume", *self.h.selector)["task_id"], self.h.task)

    def test_resume_rejects_renaming_a_task_directory(self):
        self.h.init()
        moved = self.plan_path.parent.with_name("renamed-task")
        self.plan_path.parent.rename(moved)
        error = self.h.cli("state", "resume", "--workspace", self.h.root,
                           "--task", moved.name, "--session", self.h.session, ok=False)
        self.assertIn("bound to another workspace or task ID", error)

    def test_resume_names_the_missing_companion_note(self):
        self.h.init()
        self.plan_path.with_name("progress.md").unlink()
        error = self.h.cli("state", "resume", *self.h.selector, ok=False)
        self.assertIn("missing task artifact progress.md", error)

    def test_update_preserves_the_markdown_body(self):
        self.h.init()
        body = "\n## Notes\n\n- Preserve this coordinator note.\n---\n"
        original = self.plan_path.read_text(encoding="utf-8")
        frontmatter = original.split("\n---\n", 1)[0]
        put(self.plan_path, f"{frontmatter}\n---\n{body}")
        plan = self.update("--next-action", "Review the notes")
        self.assertEqual(plan["next_action"], "Review the notes")
        self.assertEqual(self.plan_path.read_text(encoding="utf-8").split("\n---\n", 1)[1], body)

    def test_context_exposes_recent_evidence_and_document_links(self):
        self.h.init()
        records = [self.evidence(f"E{index}") for index in range(7)]
        options = []
        for record in records:
            path = put(self.h.base / f"{record['id']}.json", record)
            options.extend(("--evidence", path))
        self.update(*options)
        context = self.h.cli("state", "context", *self.h.selector)
        self.assertEqual(context["recent_evidence"], records[-5:])
        self.assertEqual(self.show()["evidence"], records)
        self.assertEqual(len(context["task_documents"]), 3)
        for name in context["task_documents"]:
            self.assertTrue((self.h.root / name).is_file(), name)

    def test_removed_input_is_reported_as_checkpoint_drift(self):
        self.h.init()
        source = put(self.h.root / "input.txt", "Recorded configuration")
        checkpoint = self.update("--input", "configuration", source.name)
        source.unlink()
        error = self.h.cli("state", "resume", *self.h.selector, ok=False)
        self.assertIn("artifact_changes': ['input.txt']", error)
        self.assertEqual(self.show(), checkpoint)

    def test_relinking_an_updated_input_replaces_its_checksum(self):
        self.h.init()
        source = put(self.h.root / "observations.md", "Original observations")
        previous = self.update("--input", "notes", source.name)
        put(source, "Reviewed observations")
        updated = self.update("--input", "notes", source.name)
        self.assertEqual(len(updated["inputs"]), 1)
        self.assertNotEqual(updated["inputs"][0]["sha256"], previous["inputs"][0]["sha256"])
        self.assertEqual(self.h.cli("state", "resume", *self.h.selector), updated)

    def test_refresh_revision_rejects_unreviewed_artifact_changes(self):
        self.h.init()
        source = put(self.h.root / "input.md", "Approved input")
        previous = self.update("--input", "notes", source.name)
        put(source, "Changed input")
        error = self.update("--refresh-revision", ok=False)
        self.assertIn("revalidate changed artifacts before checkpointing", error)
        self.assertEqual(self.show(), previous)
        updated = self.update("--input", "notes", source.name, "--refresh-revision")
        self.assertEqual(self.h.cli("state", "resume", *self.h.selector), updated)

    def test_session_transfer_is_atomic_when_artifacts_drift(self):
        self.h.init()
        source = put(self.h.root / "input.md", "Approved input")
        checkpoint = self.update("--input", "notes", source.name)
        put(source, "Unreviewed update")
        error = self.update("--transfer", "session-2", ok=False)
        self.assertIn("checkpoint drift", error)
        self.assertEqual(self.show(), checkpoint)

    def test_duplicate_evidence_leaves_the_checkpoint_intact(self):
        self.h.init()
        receipt = put(self.h.base / "evidence.json", self.evidence("E1"))
        checkpoint = self.update("--evidence", receipt)
        put(receipt, self.evidence("E1", status="fail"))
        error = self.update("--evidence", receipt, ok=False)
        self.assertIn("duplicate id: E1", error)
        self.assertEqual(self.show(), checkpoint)

    def test_duplicate_criteria_leave_the_original_plan_intact(self):
        checkpoint = self.h.init()
        criteria = put(self.h.base / "duplicate-criteria.json", [
            {"id": "R2", "text": "Keep the original behavior."},
            {"id": "R2", "text": "Replace the original behavior."},
        ])
        error = self.update("--criteria", criteria, ok=False)
        self.assertIn("duplicate id: R2", error)
        self.assertEqual(self.show(), checkpoint)

    def test_implementation_cannot_rewrite_agreed_criteria(self):
        self.h.init()
        revised = [{"id": "R2", "text": "Use the narrower acceptance check."}]
        criteria = put(self.h.base / "criteria-revised.json", revised)
        self.assertEqual(self.update("--criteria", criteria)["acceptance_criteria"], revised)
        self.h.attach("requirements", "R2 requirements")
        self.h.attach("design", "R2 design")
        put(criteria, [{"id": "R3", "text": "Replace the agreed check."}])
        error = self.update("--criteria", criteria, ok=False)
        self.assertIn("acceptance criteria can change only while scoping or deciding", error)
        self.assertEqual(self.show()["acceptance_criteria"], revised)

    def test_blocked_stage_advances_only_when_the_blocker_is_cleared(self):
        self.h.init()
        blocked = self.update("--blocker", "Waiting for the acceptance fixture")
        artifact = put(self.h.root / "requirements.md", "R1 scope")
        receipt = put(self.h.base / "receipt.json", self.evidence("scope-check"))
        options = ("--output", "requirements", artifact.name, "--evidence", receipt, "--advance")
        error = self.update(*options, ok=False)
        self.assertIn("resolve recorded blockers", error)
        self.assertEqual(self.show(), blocked)
        next_plan = self.update(*options, "--clear-blockers")
        self.assertEqual(next_plan["stage"], "design")
        self.assertEqual(next_plan["blockers"], [])

    def test_a_past_passing_receipt_cannot_authorize_advancement(self):
        self.h.init()
        self.h.attach("requirements", "R1 scope", advance=False)
        checkpoint = self.show()
        error = self.update("--advance", ok=False)
        self.assertIn("new passing evidence", error)
        self.assertEqual(self.show(), checkpoint)

    def test_verification_requires_both_exit_artifacts(self):
        self.h.init()
        for kind in ("requirements", "design", "diff"):
            self.h.attach(kind, f"Recorded {kind}")
        checkpoint = self.show()
        review = put(self.h.root / "verification.md", "Test command exited successfully")
        receipt = put(self.h.base / "verify.json", self.evidence("executable-check", kind="command"))
        error = self.update("--output", "verification", review.name,
                            "--evidence", receipt, "--advance", ok=False)
        self.assertIn("requires all exit artifacts", error)
        self.assertIn("engineering_handoff", error)
        self.assertEqual(self.show(), checkpoint)

    def test_malformed_update_rows_return_contract_errors_without_writing(self):
        checkpoint = self.h.init()
        examples = [
            ("--criteria", ["invalid criterion"], "$.acceptance_criteria[0]: expected"),
            ("--evidence", ["invalid receipt"], "$.evidence[0]: expected"),
        ]
        for flag, payload, diagnostic in examples:
            with self.subTest(flag=flag):
                path = put(self.h.base / "malformed.json", payload)
                error = self.update(flag, path, ok=False)
                self.assertIn(diagnostic, error)
                self.assertEqual(self.show(), checkpoint)

    def test_context_carries_current_requirements_and_blocked_next_action(self):
        self.h.init()
        criteria = [{"id": "R2", "text": "Verify the stricter input format."}]
        path = put(self.h.base / "criteria.json", criteria)
        checkpoint = self.update("--criteria", path, "--blocker", "Waiting on the sample",
                                 "--next-action", "Inspect the UTF-8 sample")
        context = self.h.cli("state", "context", *self.h.selector)
        self.assertEqual(context["acceptance_criteria"], criteria)
        self.assertEqual(context["blockers"], ["Waiting on the sample"])
        self.assertEqual(context["next_action"], "Inspect the UTF-8 sample")
        self.assertEqual(context["generation"], checkpoint["generation"])

    def test_changing_a_previous_stage_output_blocks_the_next_advance(self):
        self.h.init()
        requirements, _ = self.h.attach("requirements", "R1 scope")
        checkpoint = self.show()
        put(self.h.root / requirements, "Edited R1 scope after design started")
        design = put(self.h.root / "design.md", "Design based on the previous requirements")
        receipt = put(self.h.base / "design-check.json", self.evidence("design-check"))
        error = self.update("--output", "design", design.name, "--evidence", receipt,
                            "--advance", ok=False)
        self.assertIn("checkpoint drift", error)
        self.assertIn(requirements, error)
        self.assertEqual(self.show(), checkpoint)

    def test_coordinator_notes_cannot_be_registered_as_exit_artifacts(self):
        checkpoint = self.h.init()
        for name in ("task_plan.md", "findings.md", "progress.md", ".lock"):
            with self.subTest(name=name):
                path = self.plan_path.with_name(name).relative_to(self.h.root).as_posix()
                error = self.update("--output", "requirements", path, ok=False)
                self.assertIn("use a separate output file for evidence", error)
        self.assertEqual(self.show(), checkpoint)

    def test_migrating_a_current_task_is_read_only(self):
        self.h.init()
        checkpoint = self.update("--next-action", "Continue from the current checkpoint")
        original = self.plan_path.read_bytes()
        result = self.h.cli("state", "migrate", *self.h.selector)
        self.assertEqual(result, checkpoint)
        self.assertEqual(self.plan_path.read_bytes(), original)
        self.assertFalse(self.plan_path.with_name("task_plan.v1.md.bak").exists())

    def test_current_generation_does_not_authorize_another_coordinator(self):
        self.h.init()
        checkpoint = self.update("--transfer", "next-coordinator")
        error = self.update("--next-action", "Overwrite the new coordinator's plan", ok=False)
        self.assertIn("coordinator session mismatch", error)
        self.h.session = "next-coordinator"
        context = self.h.cli("state", "context", *self.h.selector)
        self.assertEqual(context["generation"], checkpoint["generation"])
        self.assertEqual(context["next_action"], checkpoint["next_action"])

    def test_null_criteria_payload_does_not_create_a_checkpoint(self):
        checkpoint = self.h.init()
        path = put(self.h.base / "null-criteria.json", "null")
        error = self.update("--criteria", path, ok=False)
        self.assertIn("acceptance criteria must be a JSON array", error)
        self.assertEqual(self.show(), checkpoint)
