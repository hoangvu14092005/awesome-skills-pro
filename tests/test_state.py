import concurrent.futures
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from support import Harness, put, run
from cer.core import CerError
from cer.state import parse, serialize, mutate


def claim(**replace):
    return {"id": "C1", "statement": "Specified formats are documented.", "kind": "fact",
            "confidence": "high", "url": "https://docs.python.org/3/library/datetime.html",
            "published_on": None, "accessed_on": "2026-12-02", "primary": True,
            "limitations": ["Applies to documented Python behavior."], **replace}


class StateTests(unittest.TestCase):
    def test_requires_evidence_and_exit_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Harness(Path(tmp))
            h.init()
            self.assertIn("exit artifact", h.cli("state", "update", *h.selector,
                                                 "--generation", 0, "--advance", ok=False))
            art = put(h.root / "requirements.md", "R1 inspection")
            evidence = put(h.base / "failed.json", {"id": "E0", "kind": "command", "status": "fail",
                                                    "detail": "Exit code 1", "locator": "test"})
            self.assertIn("passing evidence", h.cli("state", "update", *h.selector, "--generation", 0,
                          "--output", "requirements", art.name, "--evidence", evidence, "--advance", ok=False))
            self.assertEqual(h.cli("state", "resume", *h.selector)["generation"], 0)

    def test_concurrent_coordinator_updates_allow_only_one_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Harness(Path(tmp))
            h.init()

            def update(next_action):
                args = SimpleNamespace(criteria=None, blockers=None, evidence=[], inputs=[], outputs=[],
                                       next_action=next_action, refresh_revision=False,
                                       advance=False, transfer=None)
                try:
                    return mutate(h.root, h.task, h.session, 0, args)["generation"]
                except CerError as exc:
                    return str(exc)

            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                values = list(executor.map(update, ["action A", "action B"]))
            self.assertCountEqual(values, [1, "stale task generation; reload the plan"])

    def test_resume_drift_task_isolation_session_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Harness(Path(tmp))
            run("git", "init", "-q", h.root)
            cmd = ["git", "-C", h.root, "-c", "user.name=CER", "-c", "user.email=cer@example.invalid",
                   "commit", "--allow-empty", "-qm"]
            self.assertEqual(run(*cmd, "initial").returncode, 0)
            h.init()
            artifact, _ = h.attach("requirements", "First workspace artifact")
            h.task = "second"
            h.init()
            self.assertIn("another task", h.cli("state", "update", *h.selector, "--generation", 0,
                          "--output", "requirements", artifact, ok=False))
            self.assertEqual(h.cli("state", "resume", *h.selector)["stage"], "requirements")
            h.task = "scenario"
            self.assertEqual(run(*cmd, "new revision").returncode, 0)
            self.assertIn("revision_changed': True", h.cli("state", "resume", *h.selector, ok=False))
            h.cli("state", "update", *h.selector, "--generation", 1, "--refresh-revision",
                  "--transfer", "session-2")
            self.assertIn("session mismatch", h.cli("state", "resume", *h.selector, ok=False))
            h.session = "session-2"
            self.assertEqual(h.cli("state", "context", *h.selector)["generation"], 2)
            put(h.root / artifact, "unreviewed changes")
            self.assertIn("artifact_changes", h.cli("state", "resume", *h.selector, ok=False))

    def test_migration_backup_and_future_schema_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Harness(Path(tmp))
            plan = h.init()
            path = h.root / ".cer/tasks/scenario/task_plan.md"
            _, body = parse(path)
            plan.pop("generation")
            legacy = serialize(dict(plan, schema_version=1), body)
            put(path, legacy)
            self.assertIn("state migrate", h.cli("state", "resume", *h.selector, ok=False))
            migrated = h.cli("state", "migrate", *h.selector)
            self.assertEqual(migrated["schema_version"], 2)
            self.assertEqual((path.parent / "task_plan.v1.md.bak").read_text(encoding="utf-8"), legacy)
            self.assertEqual(h.cli("state", "resume", *h.selector)["goal"], plan["goal"])
            backup = path.parent / "task_plan.v1.md.bak"
            put(path, backup.read_text(encoding="utf-8"))
            self.assertEqual(h.cli("state", "migrate", *h.selector), migrated)
            invalid = serialize(dict(migrated, schema_version=800), body)
            put(path, invalid)
            self.assertIn("unsupported task schema", h.cli("state", "migrate", *h.selector, ok=False))
            self.assertEqual(path.read_text(encoding="utf-8"), invalid)

    def test_research_handoff_rejects_invented_claim_and_untracked_criterion(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Harness(Path(tmp), mode="RESEARCH-TO-ENGINEERING")
            h.init()
            h.attach("research_protocol", "Question and search scope")
            h.attach("source_log", "Python documentation", ev_kind="source")
            h.attach("claim_ledger", {"schema_version": 1, "claims": [claim()]}, ev_kind="source")
            data = {"schema_version": 1, "task_id": h.task, "question": "How is it parsed?",
                    "conclusion": "Validate supported format", "claims": [claim(statement="Invented record")],
                    "decision": "Parse after shape check", "decision_claim_ids": ["C1"],
                    "alternatives": ["Parse directly"], "implementation_impact": ["Wrap date parser"],
                    "acceptance_criteria": h.criteria}
            path = put(h.root / "handoff.json", data).name
            options = ("state", "update", *h.selector, "--generation", 3, "--output", "research_handoff", path)
            self.assertIn("canonical claim", h.cli(*options, ok=False))
            data["claims"] = [claim()]
            data["acceptance_criteria"] = [{"id": "R99", "text": "Unknown criterion"}]
            put(h.root / path, data)
            self.assertIn("acceptance criteria", h.cli(*options, ok=False))
