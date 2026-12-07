import tempfile
import unittest
from pathlib import Path

from support import Harness, put
from test_state import claim


class ContractBoundaryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.h = Harness(Path(temporary.name))

    def check_claims(self, claims):
        path = put(self.h.base / "claims.json", {"schema_version": 1, "claims": claims})
        return self.h.cli("contract", "claims", path, ok=False)

    def research_handoff(self, record):
        return {
            "schema_version": 1, "task_id": self.h.task,
            "question": "Does the documented format cover this input?",
            "conclusion": "Check supported input before expanding the format.",
            "claims": [record], "decision": "Retain the supported format",
            "decision_claim_ids": [record["id"]], "alternatives": ["Accept more input"],
            "implementation_impact": ["Parser scope"], "acceptance_criteria": self.h.criteria,
        }

    def engineering_handoff(self, status="pass"):
        self.h.init()
        diff = put(self.h.root / "change.patch", "Proposed parser change").name
        receipt = {"id": "executed-test", "kind": "command", "status": status,
                   "detail": "Observed parser check result", "locator": "progress.md"}
        self.h.attach_receipt("diff", diff, receipt, advance=False)
        return {
            "schema_version": 1, "task_id": self.h.task,
            "changes": [{"requirement_id": "R1", "artifact": diff, "description": "Update parser",
                         "test_evidence_ids": [receipt["id"]]}],
            "tests": [receipt], "baseline_failures": [], "unverified": [], "remaining_risks": [],
        }

    def register(self, kind, handoff, *, ok=False):
        location = put(self.h.root / "handoff.json", handoff)
        return self.h.cli("state", "update", *self.h.selector, "--generation", self.h.generation,
                          "--output", kind, location.name, ok=ok)

    def test_duplicate_claim_ids_are_rejected_by_standalone_validation(self):
        error = self.check_claims([claim(), claim(statement="A conflicting claim using the same ID.")])
        self.assertIn("duplicate id: C1", error)

    def test_publication_cannot_follow_source_access(self):
        error = self.check_claims([claim(published_on="2026-12-03", accessed_on="2026-12-02")])
        self.assertIn("C1: publication date follows access date", error)

    def test_research_handoff_requires_a_registered_canonical_ledger(self):
        self.h.mode = "RESEARCH-TO-ENGINEERING"
        self.h.init()
        record = claim()
        put(self.h.root / "ledger.json", {"schema_version": 1, "claims": [record]})
        error = self.register("research_handoff", self.research_handoff(record))
        self.assertIn("requires one canonical claim ledger", error)

    def test_research_handoff_cannot_base_a_decision_only_on_a_hypothesis(self):
        self.h.mode = "RESEARCH-TO-ENGINEERING"
        self.h.init()
        record = claim(kind="hypothesis")
        self.h.attach("claim_ledger", {"schema_version": 1, "claims": [record]}, advance=False)
        error = self.register("research_handoff", self.research_handoff(record))
        self.assertIn("design decision needs primary evidence", error)

    def test_engineering_handoff_rejects_a_modified_test_receipt(self):
        handoff = self.engineering_handoff()
        handoff["tests"][0]["detail"] = "Unrecorded assertion about what was tested"
        error = self.register("engineering_handoff", handoff)
        self.assertIn("test receipt does not match recorded execution evidence", error)
        plan = self.h.cli("state", "resume", *self.h.selector)
        self.assertEqual([output["kind"] for output in plan["outputs"]], ["diff"])

    def test_engineering_handoff_rejects_an_unregistered_change_file(self):
        handoff = self.engineering_handoff()
        untracked = put(self.h.root / "other.patch", "Separate unrecorded work")
        handoff["changes"][0]["artifact"] = untracked.name
        error = self.register("engineering_handoff", handoff)
        self.assertIn("change needs a recorded diff or experiment report", error)

    def test_engineering_handoff_accepts_an_explicit_gap_for_a_failed_check(self):
        handoff = self.engineering_handoff(status="fail")
        error = self.register("engineering_handoff", handoff)
        self.assertIn("missing passing test or explicit gap", error)
        self.assertIn("R1", error)
        handoff["unverified"] = ["R1"]
        handoff["baseline_failures"] = ["The parser fixture fails before the change."]
        saved = self.register("engineering_handoff", handoff, ok=True)
        self.assertIn("engineering_handoff", [output["kind"] for output in saved["outputs"]])
        self.assertEqual(saved["evidence"][0]["status"], "fail")

    def test_engineering_handoff_rejects_gaps_for_unknown_requirements(self):
        handoff = self.engineering_handoff(status="fail")
        handoff["unverified"] = ["R1", "R9"]
        error = self.register("engineering_handoff", handoff)
        self.assertIn("handoff contains unknown unverified requirements", error)
        self.assertIn("R9", error)
        saved = self.h.cli("state", "resume", *self.h.selector)
        self.assertEqual([output["kind"] for output in saved["outputs"]], ["diff"])

    def test_context_hides_a_handoff_before_its_receiving_stage(self):
        handoff = self.engineering_handoff()
        self.register("engineering_handoff", handoff, ok=True)
        context = self.h.cli("state", "context", *self.h.selector)
        self.assertEqual(context["stage"], "requirements")
        self.assertIsNone(context["handoff_artifact"])

    def test_hybrid_verification_context_keeps_research_handoff(self):
        self.h.mode = "RESEARCH-TO-ENGINEERING"
        self.h.init()
        record = claim()
        self.h.attach("research_protocol", "Scope of supported parser formats")
        self.h.attach("source_log", "Primary parser documentation", ev_kind="source")
        self.h.attach("claim_ledger", {"schema_version": 1, "claims": [record]}, ev_kind="source")
        path, _ = self.h.attach("research_handoff", self.research_handoff(record), ev_kind="source")
        self.h.attach("diff", "Implementation linked to the parser decision")
        context = self.h.cli("state", "context", *self.h.selector)
        self.assertEqual(context["stage"], "verification")
        self.assertEqual(context["handoff_artifact"], {"kind": "research_handoff", "path": path})

    def test_verification_requires_fresh_execution_even_with_valid_handoff(self):
        handoff = self.engineering_handoff()
        for kind in ("requirements", "design", "diff"):
            self.h.attach(kind, f"Recorded {kind}")
        report = put(self.h.root / "verification.md", "Verification results")
        handoff_path = put(self.h.root / "handoff.json", handoff)
        options = ("state", "update", *self.h.selector, "--generation", self.h.generation,
                   "--output", "verification", report.name, "--output", "engineering_handoff", handoff_path.name,
                   "--advance")
        receipt = dict(handoff["tests"][0], id="fresh-check", kind="inspection")
        receipt_path = put(self.h.base / "fresh.json", receipt)
        error = self.h.cli(*options, "--evidence", receipt_path, ok=False)
        self.assertIn("new passing evidence of an applicable kind", error)
        context = self.h.cli("state", "context", *self.h.selector)
        self.assertEqual(context["stage"], "verification")
        self.assertEqual(context["generation"], self.h.generation)
        put(receipt_path, dict(receipt, kind="experiment"))
        accepted = self.h.cli(*options, "--evidence", receipt_path)
        self.assertEqual(accepted["stage"], "review")

    def test_research_handoff_decision_must_carry_its_selected_claim(self):
        self.h.mode = "RESEARCH-TO-ENGINEERING"
        self.h.init()
        record = claim()
        selected = claim(id="C2", statement="The selected parser format has an explicit boundary.")
        self.h.attach("claim_ledger", {"schema_version": 1, "claims": [record, selected]}, advance=False)
        handoff = self.research_handoff(record)
        handoff["decision_claim_ids"] = [selected["id"]]
        error = self.register("research_handoff", handoff)
        self.assertIn("handoff refers to missing claim IDs", error)

    def test_research_handoff_rejects_duplicate_canonical_ledgers(self):
        self.h.mode = "RESEARCH-TO-ENGINEERING"
        self.h.init()
        record = claim()
        original = {"schema_version": 1, "claims": [record]}
        self.h.attach("claim_ledger", original, advance=False)
        other = put(self.h.root / "second-ledger.json", original)
        receipt = {"id": "ledger-review", "kind": "source", "status": "pass",
                   "detail": "Reviewed another claim ledger", "locator": other.name}
        self.h.attach_receipt("claim_ledger", other.name, receipt, advance=False)
        error = self.register("research_handoff", self.research_handoff(record))
        self.assertIn("research handoff requires one canonical claim ledger", error)

    def test_engineering_change_must_reference_a_receipt_in_its_handoff(self):
        handoff = self.engineering_handoff()
        additional = dict(handoff["tests"][0], id="additional-test")
        self.h.attach_receipt("diff", handoff["changes"][0]["artifact"], additional, advance=False)
        handoff["changes"][0]["test_evidence_ids"] = [additional["id"]]
        error = self.register("engineering_handoff", handoff)
        self.assertIn("change needs a recorded diff or experiment report and test IDs", error)
        handoff["tests"].append(additional)
        saved = self.register("engineering_handoff", handoff, ok=True)
        self.assertEqual(saved["outputs"][-1]["kind"], "engineering_handoff")
