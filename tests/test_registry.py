import unittest

from support import ROOT
from cer.core import CerError
from cer.registry import next_stage, registry, route, stage_for


class RegistryTests(unittest.TestCase):
    def test_short_modes_and_optional_stage_rules(self):
        short = route(selected=["diagnosis"], short=True)
        self.assertEqual([m["id"] for m in short["modules"]], ["verification", "diagnosis"])
        self.assertEqual(short["exit_outputs_any_of"], [])
        engineering = route("ENGINEERING")
        self.assertEqual(engineering["stage"], "requirements")
        verification = route("ENGINEERING", "verification")
        self.assertEqual(verification["exit_outputs_all"], ["verification", "engineering_handoff"])
        discovery = route("RESEARCH", "discovery", ["recent-discovery", "literature"])
        self.assertEqual(discovery["exit_outputs_any_of"], ["source_log"])
        hybrid = route("RESEARCH-TO-ENGINEERING", "decision")
        self.assertEqual([row["id"] for row in hybrid["modules"]], ["design", "handoff"])
        self.assertEqual(hybrid["exit_outputs_any_of"], ["research_handoff"])
        with self.assertRaises(CerError):
            route("RESEARCH", "discovery")
        with self.assertRaises(CerError):
            route("ENGINEERING", "implementation", ["academic-writing"])

    def test_public_entry_uses_registry_tools_and_module_contracts(self):
        entry = (ROOT / "skills/cer-workflow/SKILL.md").read_text(encoding="utf-8")
        for ref in ("capabilities.json", "route --short", "--mode MODE --stage STAGE", "read-only"):
            self.assertIn(ref, entry)
        for capability in registry()["capabilities"]:
            content = (ROOT / capability["module"]).read_text(encoding="utf-8")
            for token in ("**Input**", "**Output**", "**Owner**", "**Dependency**", "**Exit**"):
                self.assertIn(token, content, capability["id"])
        self.assertEqual(stage_for("RESEARCH")["owner"], "coordinator")

    def test_full_state_sequence_is_traversable(self):
        actual = ["requirements"]
        while actual[-1] != "complete":
            actual.append(next_stage("ENGINEERING", actual[-1]))
        self.assertEqual(actual, ["requirements", "design", "implementation", "verification", "review", "complete"])

    def test_research_review_requests_citation_evidence(self):
        review = route("RESEARCH", "review")
        self.assertEqual([row["id"] for row in review["modules"]], ["verification", "academic-writing"])
        self.assertEqual(review["exit_outputs_any_of"], ["citation_review"])
        self.assertNotIn("exit_outputs_all", review)

    def test_hybrid_experiment_accepts_a_report_or_a_diff(self):
        implementation = route("RESEARCH-TO-ENGINEERING", "implementation", ["experiment", "ml-methods"])
        self.assertEqual([row["id"] for row in implementation["modules"]], ["experiment", "ml-methods"])
        self.assertEqual(implementation["exit_outputs_any_of"], ["diff", "experiment_report"])

    def test_research_synthesis_needs_a_synthesis_method(self):
        with self.assertRaisesRegex(CerError, "academic-writing.*experiment"):
            route("RESEARCH", "synthesis", ["paired-evaluation"])
        synthesis = route("RESEARCH", "synthesis", ["experiment", "paired-evaluation"])
        self.assertEqual([row["id"] for row in synthesis["modules"]], ["experiment", "paired-evaluation"])

    def test_selecting_required_modules_does_not_duplicate_work(self):
        chosen = route("ENGINEERING", "design", ["plan", "api-evolution", "api-evolution", "codebase"])
        self.assertEqual([row["id"] for row in chosen["modules"]], ["design", "plan", "api-evolution", "codebase"])

    def test_complete_route_clears_previous_stage_specialists(self):
        complete = route("RESEARCH-TO-ENGINEERING", "complete")
        self.assertEqual(complete["modules"], [])
        self.assertEqual(complete["exit_outputs_any_of"], [])
        with self.assertRaisesRegex(CerError, "task already complete"):
            next_stage("RESEARCH-TO-ENGINEERING", "complete")

    def test_short_route_cannot_pick_a_durable_handoff(self):
        with self.assertRaisesRegex(CerError, "handoff"):
            route(short=True, selected=["handoff"])

    def test_unknown_stage_reports_its_mode(self):
        with self.assertRaisesRegex(CerError, "unknown stage 'implementation' for RESEARCH"):
            next_stage("RESEARCH", "implementation")

    def test_next_stage_rejects_unknown_modes_with_a_registry_error(self):
        with self.assertRaisesRegex(CerError, "unknown mode: PLANNING"):
            next_stage("PLANNING", "design")

    def test_short_route_rejects_explicit_blank_durable_flags(self):
        for options in ({"mode": ""}, {"stage": ""}):
            with self.subTest(options=options):
                with self.assertRaisesRegex(CerError, "short route cannot carry a durable stage"):
                    route(short=True, **options)

    def test_route_preserves_order_and_gate_choices_from_a_generator(self):
        selection = (name for name in ["literature", "study-screening"])
        discovery = route("RESEARCH", "discovery", selection)
        self.assertEqual([row["id"] for row in discovery["modules"]], ["literature", "study-screening"])
