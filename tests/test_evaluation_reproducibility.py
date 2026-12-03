import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from support import put
from cer.core import CerError
from cer.evaluation import evaluate


class PairedEvaluationTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        directory = Path(scratch.name)
        self.baseline = directory / "baseline.json"
        self.candidate = directory / "candidate.json"

    def compare(self, baseline, candidate, **overrides):
        put(self.baseline, baseline)
        put(self.candidate, candidate)
        options = {"direction": "higher", "min_effect": 0.0, "seed": 42, "resamples": 200}
        return evaluate(self.baseline, self.candidate, **(options | overrides))

    def test_mixed_paired_effects_are_preserved_in_slice_summaries(self):
        baseline = [{"id": "a", "score": 5, "slice": "short"},
                    {"id": "b", "score": 6, "slice": "short"},
                    {"id": "c", "score": 4},
                    {"id": "d", "score": 8}]
        candidate = [dict(row, score=score) for row, score in zip(baseline, [7, 5, 4, 10])]
        report = self.compare(baseline, candidate)

        self.assertEqual(report["effect"], 0.75)
        self.assertEqual(report["counts"], {"better": 2, "worse": 1, "equal": 1})
        self.assertEqual(report["slices"], {
            "all": {"cases": 2, "effect": 1.0, "better": 1, "worse": 0, "equal": 1},
            "short": {"cases": 2, "effect": 0.5, "better": 1, "worse": 1, "equal": 0},
        })

    def test_receipt_hashes_the_original_json_bytes(self):
        baseline = b'[{"id":"a","score":1},{"id":"b","score":2}]'
        candidate = b'[ {"id": "a", "score": 1}, {"id": "b", "score": 2} ]\r\n'
        self.baseline.write_bytes(baseline)
        self.candidate.write_bytes(candidate)
        report = evaluate(self.baseline, self.candidate, "higher", 0.0, 42, 100)

        self.assertEqual(report["assessment"], "no_observed_effect")
        self.assertEqual(report["input_sha256"], {
            "baseline": hashlib.sha256(baseline).hexdigest(),
            "candidate": hashlib.sha256(candidate).hexdigest(),
        })

    def test_seeded_results_are_stable_across_input_order(self):
        baseline = [{"id": str(number), "score": 0} for number in range(5)]
        candidate = [dict(row, score=score) for row, score in zip(baseline, [-1, 2, 0, 10, -2])]
        ordered = self.compare(baseline, candidate, seed=1, resamples=100)
        shuffled = self.compare(baseline[2:] + baseline[:2], list(reversed(candidate)),
                                seed=1, resamples=100)

        self.assertEqual(ordered["effect"], 1.8)
        self.assertEqual(ordered["interval_95"], shuffled["interval_95"])
        self.assertEqual(ordered["counts"], shuffled["counts"])
        self.assertNotEqual(ordered["input_sha256"], shuffled["input_sha256"])

    def test_large_integer_scores_retain_unit_differences(self):
        baseline = [{"id": "a", "score": 10**20}, {"id": "b", "score": 10**20 + 2}]
        candidate = [{"id": "a", "score": 10**20 + 1}, {"id": "b", "score": 10**20 + 3}]
        report = self.compare(baseline, candidate)

        self.assertEqual(report["effect"], 1)
        self.assertEqual(report["interval_95"], [1, 1])
        self.assertEqual(report["counts"], {"better": 2, "worse": 0, "equal": 0})

    def test_threshold_interpretation_uses_bootstrap_interval(self):
        baseline = [{"id": "a", "score": 2}, {"id": "b", "score": 4}]
        candidate = [{"id": "a", "score": 3}, {"id": "b", "score": 7}]
        for minimum, verdict in [(1, "threshold_supported"), (2, "inconclusive"), (4, "below_threshold")]:
            with self.subTest(minimum=minimum):
                report = self.compare(baseline, candidate, min_effect=minimum)

                self.assertEqual(report["interval_95"], [1, 3])
                self.assertEqual(report["assessment"], verdict)

    def test_bootstrap_rejects_total_draws_beyond_budget(self):
        cases = [{"id": str(number), "score": 0} for number in range(501)]
        with self.assertRaisesRegex(CerError, "bootstrap budget exceeded"):
            self.compare(cases, cases, resamples=10_000)

    def test_duplicate_case_ids_cannot_overwrite_scores(self):
        baseline = [{"id": "a", "score": 1}, {"id": "b", "score": 2}]
        candidate = [{"id": "a", "score": 1}, {"id": "b", "score": 2}, {"id": "b", "score": 9}]
        with self.assertRaisesRegex(CerError, "duplicate case ID: b"):
            self.compare(baseline, candidate)
