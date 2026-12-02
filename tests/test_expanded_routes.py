import unittest

from support import ROOT
from cer.core import CerError
from cer.registry import registry, route


class ExpandedRoutes(unittest.TestCase):
    def test_specialists_are_available_only_at_relevant_stages(self):
        cases = (
            ("ENGINEERING", "design", "api-evolution", "workflows/engineering/api-evolution.md"),
            ("ENGINEERING", "implementation", "ui-accessibility", "workflows/engineering/ui-accessibility.md"),
            ("ENGINEERING", "verification", "browser-validation", "workflows/engineering/browser-validation.md"),
            ("ENGINEERING", "review", "defensive-security", "workflows/engineering/defensive-security.md"),
            ("ENGINEERING", "review", "performance", "workflows/engineering/performance.md"),
            ("ENGINEERING", "review", "delivery-operations", "workflows/engineering/delivery-operations.md"),
            ("RESEARCH-TO-ENGINEERING", "decision", "decision-records", "workflows/shared/decision-records.md"),
            ("RESEARCH", "discovery", "study-screening", "workflows/research/screening.md"),
            ("RESEARCH", "synthesis", "paired-evaluation", "workflows/experiments/paired-evaluation.md"),
        )
        for mode, stage, capability, module in cases:
            with self.subTest(capability=capability):
                required_choices = {"discovery": ["literature"], "synthesis": ["experiment"]}
                select = [*required_choices.get(stage, []), capability]
                modules = route(mode, stage, select)["modules"]
                self.assertIn((capability, module), {(m["id"], m["module"]) for m in modules})
                self.assertNotIn(capability, [m["id"] for m in route(short=True)["modules"]])
        with self.assertRaisesRegex(CerError, "not allowed"):
            route("RESEARCH", "evidence", ["delivery-operations"])

    def test_short_path_stays_small(self):
        caps = route(short=True, selected=["performance"])["modules"]
        self.assertEqual([m["id"] for m in caps], ["verification", "performance"])
        self.assertEqual(registry()["short"]["required"], ["verification"])
