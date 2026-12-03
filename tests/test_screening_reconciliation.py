import unittest

from support import ROOT
from cer.core import CerError
from cer.screening import screen


def study(identifier, url, **fields):
    return {"id": identifier, "title": f"Study {identifier}", "url": url, **fields}


def review(study_id, reviewer, decision="include", stage="title", **fields):
    return {"study_id": study_id, "reviewer": reviewer, "decision": decision,
            "stage": stage, **fields}


class ScreeningReconciliationTests(unittest.TestCase):

    def test_transitive_identity_matches_keep_first_study(self):
        corpus = [
            study("publisher", "https://journal.example/2025/retrieval", doi="10.1234/retrieval"),
            study("archive", "https://arxiv.org/abs/2501.00001v1"),
            study("link", "https://arxiv.org/pdf/2501.00001v2.pdf", doi="10.1234/RETRIEVAL"),
        ]
        report = screen(corpus, [], reviews=2)

        self.assertEqual(report["duplicates"], {"archive": "publisher", "link": "publisher"})
        self.assertEqual(report["counts"]["screened_unique"], 1)
        self.assertEqual(report["dispositions"], {"publisher": {"status": "title_pending", "reasons": []}})

    def test_duplicate_url_cannot_merge_distinct_dois(self):
        corpus = [
            study("published", "https://journal.example/article#abstract", doi="10.1234/first"),
            study("other", "https://JOURNAL.example/article#methods", doi="10.1234/second"),
        ]
        with self.assertRaisesRegex(CerError, "conflicting DOIs"):
            screen(corpus, [], reviews=2)
