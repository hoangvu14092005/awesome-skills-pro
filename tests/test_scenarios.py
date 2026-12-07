import os
from pathlib import Path
import sys
import tempfile
import unittest

from support import CER, Harness, put, run
from test_state import claim


def verify_python(root, code):
    return run(sys.executable, "-I", "-c", code, cwd=root)


# Use explicit installed helper path to replay the exact same scenarios from a ZIP.
SCENARIO_CER = Path(os.environ.get("CER_SCENARIO_HELPER", CER))


class ScenarioTests(unittest.TestCase):
    def test_small_bug_short_path_with_real_failure_and_fix(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Harness(Path(tmp), cer=SCENARIO_CER)
            route = h.cli("route", "--short", "--use", "diagnosis")
            self.assertEqual(route["stage"], "short")
            source = put(h.root / "average.py", "def average(values):\n    return sum(values) / len(values)\n")
            code = ("import runpy; avg=runpy.run_path('average.py')['average']; "
                    "assert avg([]) is None; assert avg([2, 4]) == 3")
            before = verify_python(h.root, code)
            self.assertNotEqual(before.returncode, 0)
            self.assertIn("ZeroDivisionError", before.stderr)
            put(source, "def average(values):\n    return sum(values) / len(values) if values else None\n")
            self.assertEqual(verify_python(h.root, code).returncode, 0)
            self.assertFalse((h.root / ".cer").exists())

    def record_test(self, h, diff_path, filename, script):
        check = run(sys.executable, "-I", "-c", script, cwd=h.root)
        self.assertEqual(check.returncode, 0, check.stderr)
        verification = f"{h.prefix}/verification.md"
        put(h.root / verification, f"Command: python -I -c {script}\nExit: {check.returncode}\n")
        evidence = {"id": "test-run", "kind": "command", "status": "pass",
                    "detail": f"Python -I verified {filename}, exit {check.returncode}",
                    "locator": verification}
        handoff = f"{h.prefix}/engineering_handoff.json"
        put(h.root / handoff, {
            "schema_version": 1, "task_id": h.task, "changes": [
                {"requirement_id": "R1", "artifact": diff_path, "description": f"Implemented {filename}",
                 "test_evidence_ids": ["test-run"]}], "tests": [evidence],
            "baseline_failures": [], "unverified": [], "remaining_risks": [],
        })
        result = h.attach_receipt("verification", verification, evidence, extra=("--output", "engineering_handoff", handoff))
        self.assertEqual(result["stage"], "review")
        context = h.cli("state", "context", *h.selector)
        self.assertEqual(context["handoff_artifact"], {
            "kind": "engineering_handoff", "path": handoff,
        })
        h.attach("review_report", "Reviewed the change and its observed executable acceptance evidence.")
        plan = h.cli("state", "resume", *h.selector)
        self.assertEqual(plan["stage"], "complete")
        self.assertEqual(len(list((h.root / ".cer").rglob("task_plan.md"))), 1)

    def test_multistage_feature_with_requirement_test_trace(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Harness(Path(tmp), cer=SCENARIO_CER)
            h.criteria = [{"id": "R1", "text": "Import unique normalized names in input order."}]
            h.init()
            h.attach("requirements", "R1: De-duplicate names after stripping whitespace.")
            h.attach("design", "Keep the first occurrence in CSV input order; skip empty values.")
            diff = "importer.py"
            put(h.root / diff, "def names(rows):\n    return list(dict.fromkeys(x for row in rows if (x := row.strip())))\n")
            h.attach_receipt("diff", diff, {"id": "diff", "kind": "inspection", "status": "pass",
                                           "detail": "Reviewed importer.py against R1", "locator": diff})
            self.record_test(h, diff, diff, "import runpy; f=runpy.run_path('importer.py')['names']; "
                             "assert f([' Ann ', '', 'Ann', 'Bob']) == ['Ann', 'Bob']")

    def test_research_brief_with_primary_paper_and_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Harness(Path(tmp), mode="RESEARCH", cer=SCENARIO_CER)
            h.init()
            h.attach("research_protocol", "Does the Transformer use recurrence in its architecture?")
            h.cli("route", "--mode", "RESEARCH", "--stage", "discovery", "--use", "literature")
            url = "https://arxiv.org/abs/1706.03762"
            h.attach("source_log", f"Primary paper abstract: {url}. Scope: published architecture.", ev_kind="source")
            record = claim(statement="The Transformer architecture in the paper dispenses with recurrence.",
                           url=url, published_on="2017-06-12",
                           limitations=["Describes the paper's architecture, not all subsequent models."])
            h.attach("claim_ledger", {"schema_version": 1, "claims": [record]}, ev_kind="source")
            h.attach("research_brief", f"C1: {record['statement']} {url}\nLimit: {record['limitations'][0]}")
            h.attach("citation_review", "C1 maps to the original paper abstract and preserves its scope.", ev_kind="source")
            self.assertEqual(h.cli("state", "resume", *h.selector)["stage"], "complete")

    def test_hybrid_preserves_claims_through_decision_and_executable_tests(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Harness(Path(tmp), mode="RESEARCH-TO-ENGINEERING", cer=SCENARIO_CER)
            h.criteria = [{"id": "R1", "text": "Strict ISO YYYY-MM-DD parses valid days and rejects compact forms."}]
            h.init()
            h.attach("research_protocol", "How can we enforce a narrower date contract?")
            url = "https://docs.python.org/3/library/datetime.html#datetime.date.fromisoformat"
            h.attach("source_log", f"Python datetime API: {url}", ev_kind="source")
            record = claim(statement="Current date.fromisoformat supports more than YYYY-MM-DD.", url=url)
            h.attach("claim_ledger", {"schema_version": 1, "claims": [record]}, ev_kind="source")
            handoff, _ = h.attach("research_handoff", {"schema_version": 1, "task_id": h.task,
                "question": "How can we enforce a narrower date contract?", "conclusion": "Validate the shape first.",
                "claims": [record], "decision": "Gate input shape then call date.fromisoformat.",
                "alternatives": ["Use fromisoformat directly"], "decision_claim_ids": ["C1"],
                "implementation_impact": ["Wrap parsing with one public strict API."],
                "acceptance_criteria": h.criteria}, ev_kind="source")
            context = h.cli("state", "context", *h.selector)
            self.assertEqual(context["stage"], "implementation")
            self.assertEqual(context["handoff_artifact"], {"kind": "research_handoff", "path": handoff})
            diff = "strictdate.py"
            put(h.root / diff, "import re\nfrom datetime import date\ndef strict(value):\n"
                "    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):\n"
                "        raise ValueError('Use YYYY-MM-DD')\n    return date.fromisoformat(value)\n")
            h.attach_receipt("diff", diff, {"id": "diff", "kind": "inspection", "status": "pass",
                                           "detail": "Added syntax gate and parser", "locator": diff})
            self.record_test(h, diff, diff, "import runpy; f=runpy.run_path('strictdate.py')['strict']; "
                             "assert f('2024-02-29').day == 29\n"
                             "for bad in ['20240229', '2024-02-31']:\n"
                             "    try: f(bad)\n    except ValueError: continue\n    raise AssertionError(bad)")
