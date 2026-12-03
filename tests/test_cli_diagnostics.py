from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from subprocess import CompletedProcess
import unittest
from unittest.mock import patch

from support import ROOT
from cer.cli import main


def invoke(*args):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = main(args)
        except SystemExit as exc:
            code = exc.code
    return CompletedProcess(args, code, out.getvalue(), err.getvalue())


class DoctorCliTests(unittest.TestCase):
    def test_network_probe_requires_the_full_flag(self):
        with patch("cer.runtime.shutil.which", return_value=None), patch(
            "cer.runtime.discover", return_value={"provider_coverage": [{"status": "pass", "detail": "stub"}]}
        ) as network:
            result = invoke("doctor", "--probe")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("--probe", result.stderr)
        network.assert_not_called()
