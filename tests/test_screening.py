import unittest

from support import Harness, put
from pathlib import Path
from tempfile import TemporaryDirectory


class ScreeningTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.h = Harness(Path(directory.name))
        self.sources = [{"id": "a", "url": "https://doi.org/10.5555/abc", "title": "A result",
                         "doi": "10.5555/ABC"},
                        {"id": "b", "url": "https://example.org/a", "title": "A result",
                         "doi": "https://doi.org/10.5555/abc"},
                        {"id": "c", "url": "https://arxiv.org/abs/2401.00001v1", "title": "Another result"},
                        {"id": "d", "url": "https://example.org/d", "title": "Unrelated result"},
                        {"id": "e", "url": "https://example.org/e", "title": "A result"}]

    def run_screening(self, decisions, ok=True):
        corpus = put(self.h.root / "corpus.json", self.sources)
        log = put(self.h.root / "decisions.json", decisions)
        return self.h.cli("screen", corpus, log, "--reviews", "2", ok=ok)

    def test_deduplication_conflicts_adjudication_and_conservation(self):
        decisions = [
            {"study_id":"a","stage":"title","reviewer":"r1","decision":"include"},
            {"study_id":"a","stage":"title","reviewer":"r2","decision":"exclude","reason":"Population"},
            {"study_id":"a","stage":"title","reviewer":"r3","decision":"include","adjudication":True,
             "reason":"Population is in scope per abstract"},
            {"study_id":"a","stage":"full-text","reviewer":"r1","decision":"include"},
            {"study_id":"a","stage":"full-text","reviewer":"r2","decision":"include"},
            {"study_id":"c","stage":"title","reviewer":"r1","decision":"include"},
            {"study_id":"c","stage":"title","reviewer":"r2","decision":"exclude","reason":"Ineligible design"},
            {"study_id":"d","stage":"title","reviewer":"r1","decision":"exclude","reason":"Topic"},
            {"study_id":"d","stage":"title","reviewer":"r2","decision":"exclude","reason":"Topic"},
        ]
        report = self.run_screening(decisions)
        self.assertEqual(report["counts"], {"identified":5,"duplicates":1,"screened_unique":4,
            "title_excluded":1,"title_pending":2,"full_text_eligible":1,
            "full_text_pending":0,"full_text_excluded":0,"included":1})
        self.assertEqual(report["duplicates"], {"b":"a"})
        self.assertEqual(report["conflicts"], [{"study_id":"c","stage":"title"}])
        self.assertEqual([study["id"] for study in report["included"]], ["a"])

    def test_rejects_duplicate_review_and_full_text_before_title_eligibility(self):
        row = {"study_id":"a","stage":"title","reviewer":"r1","decision":"include"}
        self.assertIn("duplicate reviewer", self.run_screening([row, row], ok=False))
        self.assertIn("requires title inclusion",
                      self.run_screening([dict(row, stage="full-text")], ok=False))
        self.assertIn("exclusion reason",
                      self.run_screening([dict(row, decision="exclude")], ok=False))
