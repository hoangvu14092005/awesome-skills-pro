import unittest
from unittest.mock import patch

from support import ROOT
from cer.runtime import doctor, setup


class RuntimeTests(unittest.TestCase):
    def test_set_up_without_dependency_mutation(self):
        self.assertEqual(setup()["dependency_changes"], [])

    def test_missing_binaries_auth_and_unavailable_resources(self):
        with patch("cer.runtime.shutil.which", return_value=None):
            out = doctor()
        self.assertEqual(out["git"]["status"], "dependency-missing")
        self.assertEqual(out["codex"]["status"], "dependency-missing")
        self.assertEqual(out["core"]["status"], "ready")
        with patch("cer.runtime.shutil.which", side_effect=lambda name: name), patch(
            "cer.runtime.run_status", side_effect=[(0, "codex-cli 0.171.0-alpha.13.2"), (1, "Not logged in")]
        ):
            out = doctor(check_auth=True)
        self.assertEqual(out["codex_model"]["status"], "authorization-missing")
        self.assertEqual(out["codex_model"]["model_turn"], "unverified")
        self.assertEqual(out["hooks"]["status"], "not-applicable")
        self.assertEqual(out["large_ml_run"]["status"], "resource-unavailable")
