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
