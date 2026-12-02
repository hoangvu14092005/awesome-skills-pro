import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from support import Harness, put


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.h = Harness(Path(directory.name))
        self.baseline = [{"id": str(i), "score": i, "slice": "small" if i < 4 else "large"}
                         for i in range(8)]
        self.candidate = [dict(row, score=row["score"] - 2) for row in reversed(self.baseline)]

    def evaluate(self, ok=True, **extra):
        baseline = put(self.h.root / "baseline.json", self.baseline)
        candidate = put(self.h.root / "candidate.json", self.candidate)
        options = [arg for key, value in extra.items() for arg in ("--" + key, str(value))]
        return self.h.cli("evaluate", baseline, candidate, *options, ok=ok)

    def test_matching_order_direction_slices_and_determinism(self):
        args = {"direction":"lower", "min-effect":1, "seed":7, "resamples":200}
        result = self.evaluate(**args)
        self.assertEqual(result, self.evaluate(**args))
        self.assertEqual(result["effect"], 2)
        self.assertEqual(result["interval_95"], [2, 2])
        self.assertEqual(result["counts"], {"better": 8, "worse": 0, "equal": 0})
        self.assertEqual(result["slices"]["small"]["cases"], 4)
        self.assertEqual(len(result["input_sha256"]["baseline"]), 64)
        self.assertEqual(result["assessment"], "threshold_supported")

    def test_missing_cases_changed_slice_and_nonfinite_scores_are_rejected(self):
        removed = self.candidate.pop()
        self.assertIn("matching case IDs", self.evaluate(ok=False))
        self.candidate.append(dict(removed, slice="changed"))
        self.assertIn("slice differs", self.evaluate(ok=False))
        self.candidate[-1] = dict(removed, score=float("nan"))
        self.assertIn("finite score", self.evaluate(ok=False))

    def test_equal_results_do_not_claim_improvement_at_zero_threshold(self):
        self.candidate = self.baseline
        result = self.evaluate()
        self.assertEqual(result["effect"], 0)
        self.assertEqual(result["assessment"], "no_observed_effect")
