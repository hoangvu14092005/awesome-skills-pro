import unittest

from support import ROOT
from cer.experiment import smoke


class ExperimentTests(unittest.TestCase):
    def test_seeded_baseline_and_trained_rule(self):
        trial = smoke(42)
        self.assertEqual(trial, smoke(42))
        self.assertEqual(trial["dataset"]["train"] + trial["dataset"]["holdout"], 96)
        self.assertAlmostEqual(trial["baseline"]["value"], trial["baseline"]["correct"] / 32)
        self.assertGreater(trial["candidate"]["value"], trial["baseline"]["value"])
        self.assertTrue(trial["hypothesis_supported"])
        self.assertEqual(len(trial["code_sha256"]), 64)
        self.assertNotEqual(smoke(43)["seed"], trial["seed"])
