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

    def test_legacy_arxiv_versions_resolve_to_canonical_study(self):
        corpus = [
            study("abstract", "https://arxiv.org/abs/hep-ex/0307015v1"),
            study("pdf", "https://export.arxiv.org/pdf/hep-ex/0307015v2.pdf"),
            study("other", "https://arxiv.org/abs/hep-ex/0307016"),
        ]
        report = screen(corpus, [], reviews=2)

        self.assertEqual(report["duplicates"], {"pdf": "abstract"})
        self.assertEqual(report["counts"]["screened_unique"], 2)

    def test_duplicate_study_review_names_the_canonical_record(self):
        corpus = [
            study("primary", "https://doi.org/10.1234/a"),
            study("mirror", "https://mirror.example/paper", doi="10.1234/A"),
        ]
        with self.assertRaisesRegex(CerError, "canonical study primary"):
            screen(corpus, [review("mirror", "r1")], reviews=1)

    def test_full_text_pending_and_exclusion_counts_reconcile(self):
        ids = ["eligible", "pending", "included"]
        corpus = [study(identifier, f"https://journal.example/{identifier}") for identifier in ids]
        decisions = [review(identifier, reviewer) for identifier in ids for reviewer in ("r1", "r2")]
        decisions.extend([
            review("eligible", "r1", "exclude", "full-text", reason="No comparator"),
            review("eligible", "r2", "exclude", "full-text", reason="No baseline"),
            review("pending", "r1", stage="full-text"),
            review("included", "r1", stage="full-text"),
            review("included", "r2", stage="full-text"),
        ])
        report = screen(corpus, decisions, reviews=2)

        counts = report["counts"]
        self.assertEqual(counts["full_text_eligible"], 3)
        self.assertEqual((counts["full_text_pending"], counts["full_text_excluded"], counts["included"]),
                         (1, 1, 1))
        self.assertEqual(report["exclusion_reasons"]["full-text"],
                         {"No baseline | No comparator": 1})
        self.assertEqual([row["id"] for row in report["included"]], ["included"])

    def test_multiple_adjudicators_cannot_resolve_one_conflict(self):
        corpus = [study("paper", "https://journal.example/paper")]
        decisions = [
            review("paper", "r1"),
            review("paper", "r2", "exclude", reason="Outside outcome"),
            review("paper", "r3", adjudication=True, reason="Outcome is in scope"),
            review("paper", "r4", adjudication=True, reason="Outcome was secondary"),
        ]
        with self.assertRaisesRegex(CerError, "one adjudicator"):
            screen(corpus, decisions, reviews=2)

    def test_adjudication_requires_conflicting_ordinary_reviews(self):
        corpus = [study("paper", "https://journal.example/paper")]
        decisions = [
            review("paper", "r1"),
            review("paper", "r2"),
            review("paper", "r3", "exclude", adjudication=True, reason="Outside outcome"),
        ]
        with self.assertRaisesRegex(CerError, "conflicting reviews"):
            screen(corpus, decisions, reviews=2)

    def test_study_url_rejects_empty_user_information(self):
        for url in ("https://@journal.example/paper", "https://:@journal.example/paper"):
            with self.subTest(url=url):
                with self.assertRaisesRegex(CerError, "public HTTP or HTTPS locator"):
                    screen([study("paper", url)], [], reviews=1)
