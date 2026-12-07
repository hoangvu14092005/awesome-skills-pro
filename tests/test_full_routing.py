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

    def test_named_method_beats_incidental_description_overlap(self):
        default = dict(id=selector.DEFAULT["implement"], intents=["implement"], description="Regression checks")
        requested = dict(id="ecc-pytorch-patterns", intents=["implement"], description="PyTorch conventions")
        incidental = dict(id="ecc-parallel-execution-optimizer", intents=["implement"],
                          description="Resume training from an optimizer checkpoint without losing scheduler state")
        query = "Apply PyTorch patterns to resume training from an optimizer checkpoint without losing scheduler state"
        rows = [default, requested, incidental]
        self.assertEqual(selector.find(rows, "engineering", "implement", query)[0]["id"], requested["id"])

    def test_named_method_still_needs_the_right_stage_and_all_scopes(self):
        default = dict(id=selector.DEFAULT["implement"], intents=["implement"], description="Regression checks")
        specialist = dict(id="service-workspace-report", intents=["evidence"], description="Workspace report",
                          domain=["workspace", "report"], requires=["private-read", "external-write"])
        query = "Use workspace report to prepare the weekly summary"
        rows = [default, specialist]
        filters = selector.find(rows, "hybrid", "implement", query, ["private-read", "external-write"])
        self.assertEqual([item["id"] for item in filters], [default["id"]])
        specialist["intents"] = ["implement"]
        filters = selector.find(rows, "hybrid", "implement", query, ["private-read"])
        self.assertEqual([item["id"] for item in filters], [default["id"]])
        filters = selector.find(rows, "hybrid", "implement", query, ["private-read", "external-write"])
        self.assertEqual(filters[0]["id"], specialist["id"])

    def test_mixed_language_query_distinguishes_csharp_from_cpp(self):
        rows = [
            dict(id=selector.DEFAULT["diagnose"], intents=["diagnose"], description="Systematic debugging"),
            dict(id="ecc-cpp-testing", intents=["diagnose"], description="C++ testing"),
            dict(id="ecc-csharp-testing", intents=["diagnose"], description="C# testing"),
        ]
        for language, expected in (("C#", "ecc-csharp-testing"), ("C++", "ecc-cpp-testing"),
                                   ("C++20", "ecc-cpp-testing")):
            with self.subTest(language=language):
                query = f"Phân tích lỗi {language} testing ở parser"
                self.assertEqual(selector.find(rows, "engineering", "diagnose", query)[0]["id"], expected)

    def test_literal_full_id_disambiguates_methods_with_the_same_name(self):
        default = dict(id=selector.DEFAULT["review"], intents=["review"], description="Project review")
        chosen = dict(id="source-change-review", intents=["review"], description="Review a patch.")
        other = dict(id="other-change-review", intents=["review"],
                     description="Inspect proposed dependency updates in the network configuration.")
        query = "Use source-change-review to inspect proposed dependency updates in the network configuration"
        self.assertEqual(selector.find([default, chosen, other], "engineering", "review", query)[0]["id"],
                         chosen["id"])

    def test_literal_priority_requires_a_complete_identifier(self):
        default = dict(id="addy-code-review-and-quality", intents=["review"], description="")
        embedded = dict(id="source-change-review", intents=["review"], description="Review a patch.")
        relevant = dict(id="other-change-review", intents=["review"],
                        description="Inspect proposed dependency updates in the network configuration.")
        rows = [default, embedded, relevant]
        for prefix in ("source-change-review_copy", "ésource-change-review", "source-change-review-mẫu"):
            with self.subTest(prefix=prefix):
                query = f"Inspect proposed dependency updates in the network configuration ({prefix})"
                self.assertEqual(selector.find(rows, "engineering", "review", query)[0]["id"],
                                 "other-change-review")
        query = "Use `source-change-review` to inspect proposed dependency updates in the network configuration"
        self.assertEqual(selector.find(rows, "engineering", "review", query)[0]["id"], "source-change-review")

    def test_language_aliases_require_boundaries_even_next_to_unicode_letters(self):
        rows = [
            dict(id="superpowers-systematic-debugging", intents=["diagnose"], description=""),
            dict(id="ecc-cpp-testing", intents=["diagnose"], description=""),
            dict(id="ecc-csharp-testing", intents=["diagnose"], description=""),
        ]
        for text in ("Rà soát mãéc#", "Rà soát C++ổ"):
            with self.subTest(text=text):
                matches = selector.find(rows, "engineering", "diagnose", text)
                self.assertEqual([match["id"] for match in matches], ["superpowers-systematic-debugging"])
        for text, expected in (("Rà soát C#12", "ecc-csharp-testing"), ("Rà soát C++23", "ecc-cpp-testing")):
            with self.subTest(text=text):
                matches = selector.find(rows, "engineering", "diagnose", text)
                self.assertEqual(matches[0]["id"], expected)

    def test_decomposed_vietnamese_query_matches_the_same_accented_description(self):
        rows = [
            dict(id="addy-code-review-and-quality", intents=["review"], description=""),
            dict(id="source-audit", intents=["review"], description="đánh dấu"),
            dict(id="source-find", intents=["review"], description="đanh dâu"),
        ]
        query = "đa\u0301nh dâ\u0301u"
        methods = selector.find(rows, "engineering", "review", query)
        self.assertEqual([method["id"] for method in methods], ["source-audit", "addy-code-review-and-quality"])

    def test_equal_scores_have_the_same_catalog_id_order_after_reordering(self):
        rows = [
            dict(id="zed-csv", intents=["implement"], description="CSV rows"),
            dict(id="superpowers-test-driven-development", intents=["implement"], description="Regression tests"),
            dict(id="aaa-csv", intents=["implement"], description="CSV rows"),
        ]
        expected = ["aaa-csv", "zed-csv", "superpowers-test-driven-development"]
        for ordering in (rows, list(reversed(rows))):
            with self.subTest(ordering=[row["id"] for row in ordering]):
                matches = selector.find(ordering, "engineering", "implement", "CSV")
                self.assertEqual([match["id"] for match in matches], expected)

    def test_shortlist_is_bounded_to_two_matches_and_the_default(self):
        rows = [
            dict(id="superpowers-test-driven-development", intents=["implement"], description="Regression tests"),
            *[dict(id=f"guide-{name}-csv", intents=["implement"], description="Rows")
              for name in ("alpha", "beta", "gamma", "delta")],
        ]
        matches = selector.find(rows, "engineering", "implement", "CSV")
        self.assertEqual(matches, [
            {"id": "guide-alpha-csv", "purpose": "Rows"},
            {"id": "guide-beta-csv", "purpose": "Rows"},
            {"id": "superpowers-test-driven-development", "purpose": "Regression tests"},
        ])

    def test_ordered_name_phrase_beats_a_rearranged_match_with_more_description_terms(self):
        rows = [
            dict(id="addy-code-review-and-quality", intents=["review"], description=""),
            dict(id="first-layout-read", intents=["review"], description="Inspect the layout."),
            dict(id="other-read-layout", intents=["review"],
                 description="Compare sidebar interactions, focus, contrast, spacing and alignment between breakpoints."),
        ]
        query = "Use layout read to compare sidebar interactions, focus, contrast, spacing and alignment between breakpoints"
        matches = selector.find(rows, "engineering", "review", query)
        self.assertEqual(matches[0]["id"], "first-layout-read")
