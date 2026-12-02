import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("selector", ROOT / "full/skills/engineering-research/select_skill.py")
selector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(selector)


class FullRoutingTests(unittest.TestCase):
    def test_empty_query_never_selects_a_restricted_fallback(self):
        row = dict(id=selector.DEFAULT["implement"], intents=["implement"], description="",
                   requires=["external-write"])
        with self.assertRaisesRegex(ValueError, "unrestricted fallback"):
            selector.find([row], "engineering", "implement", "")

    def test_exact_kotlin_and_scoped_share(self):
        def item(name, **extra):
            return dict(id=name, intents=["implement"], description="Kotlin patterns for Kotlin", **extra)
        rows = [item(selector.DEFAULT["implement"]), item("ecc-kotlin-patterns"),
                item("ecc-kotlin-ktor-patterns"), item("service-dropbox-share", domain=["dropbox","share"],
                                                       requires=["external-share"])]
        def ids(query, permissions=()):
            return [r["id"] for r in selector.find(rows,"engineering","implement",query,permissions)]
        self.assertEqual(ids("Kotlin patterns")[0], "ecc-kotlin-patterns")
        self.assertNotIn("service-dropbox-share", ids("Dropbox share", ["private-read"]))
        self.assertNotIn("service-dropbox-share", ids("share", ["external-share"]))
        self.assertEqual(ids("Dropbox share", ["external-share"])[0], "service-dropbox-share")
        with self.assertRaisesRegex(ValueError, "authorization"):
            selector.read(rows, "service-dropbox-share")

    def test_extended_inventory_has_exclusive_decisions(self):
        inventory = json.loads((ROOT / "full/extended-routes.json").read_text())
        self.assertEqual(len(inventory), 574)
        for decision in inventory.values():
            if "reason" in decision:
                self.assertEqual(set(decision), {"reason"})
            else:
                self.assertIn(decision["intent"], selector.DEFAULT)
                self.assertTrue(selector.terms(decision["keywords"]))

    def test_every_intent_has_a_named_fallback(self):
        policy = json.loads((ROOT / "full/eligibility.json").read_text())
        self.assertEqual(set(policy), set(selector.DEFAULT))
        for intent, name in selector.DEFAULT.items():
            self.assertIn(name, policy[intent])

    def test_specific_method_wins_and_stage_limits_candidates(self):
        def row(name, intents, description=""):
            return {"id": name, "description": description, "intents": intents}
        default = row(selector.DEFAULT["implement"], ["implement"])
        specialist = row("ecc-rust-testing", ["implement"])
        data = [default, specialist, row("other-rust", ["literature"]), row("unsupported-rust", [])]
        ids = lambda q: [r["id"] for r in selector.find(data, "engineering", "implement", q)]
        self.assertEqual(ids("Rust testing"), [specialist["id"], default["id"]])
        self.assertEqual(ids(""), [default["id"]])
        with self.assertRaises(ValueError):
            selector.find(data, "research", "implement", "rust")
        with self.assertRaises(ValueError):
            selector.read(data, "unsupported-rust")
