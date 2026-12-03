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
