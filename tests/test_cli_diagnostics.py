from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import call, patch

from support import CER, ROOT, isolated_environment, put, run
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

    def test_requested_auth_check_reports_missing_codex_dependency(self):
        with patch("cer.runtime.shutil.which", return_value=None), patch("cer.runtime.run_status") as probe:
            result = invoke("doctor", "--check-auth")
        self.assertEqual(result.returncode, 0, result.stderr)
        checks = json.loads(result.stdout)
        self.assertEqual(checks["codex_model"]["status"], "dependency-missing")
        self.assertEqual(checks["codex_model"]["model_turn"], "unverified")
        probe.assert_not_called()

    def test_child_diagnostics_tolerate_non_utf8_output(self):
        runner = """
import json
import sys
from cer.runtime import run_status

child = "import sys; sys.stdout.buffer.write(bytes([255, 10]))"
print(json.dumps(run_status([sys.executable, "-c", child])))
"""
        env = {"PYTHONPATH": str(ROOT / "src")}
        with patch.dict("os.environ", env):
            result = run(sys.executable, "-B", "-X", "utf8", "-c", runner)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [0, "\ufffd"])

    def test_auth_probe_requires_the_full_flag(self):
        with patch("cer.runtime.shutil.which", return_value="codex fixture"), patch(
            "cer.runtime.run_status", return_value=(0, "codex-cli 0.6.0")
        ) as probe:
            result = invoke("doctor", "--check")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("--check", result.stderr)
        probe.assert_not_called()

    def test_doctor_defaults_to_local_checks(self):
        fixture = "path with spaces/codex"
        with patch("cer.runtime.shutil.which", side_effect={"git": "git", "codex": fixture}.get), patch(
            "cer.runtime.run_status", return_value=(0, "codex-cli 0.6.0")
        ) as probe, patch("cer.runtime.discover") as network:
            result = invoke("doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        checks = json.loads(result.stdout)
        self.assertEqual(checks["codex"], {"status": "ready", "version": "codex-cli 0.6.0"})
        self.assertEqual(checks["network"]["status"], "unverified")
        self.assertEqual(checks["codex_model"]["status"], "unverified")
        probe.assert_called_once_with([fixture, "--version"])
        network.assert_not_called()

    def test_missing_git_does_not_hide_codex_or_python(self):
        with patch("cer.runtime.shutil.which", side_effect={"git": None, "codex": "stub"}.get), patch(
            "cer.runtime.run_status", return_value=(0, "codex-cli 0.6.0")
        ):
            result = invoke("doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        checks = json.loads(result.stdout)
        self.assertEqual(checks["git"]["status"], "dependency-missing")
        self.assertEqual(checks["codex"]["status"], "ready")
        self.assertEqual(checks["core"], {"status": "ready", "python": ".".join(map(str, sys.version_info[:3]))})

    def test_unrecognized_version_output_is_not_published(self):
        with patch("cer.runtime.shutil.which", return_value="stub"), patch(
            "cer.runtime.run_status", return_value=(0, "unrecognized diagnostic text")
        ):
            result = invoke("doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["codex"], {"status": "ready", "version": None})
        self.assertNotIn("unrecognized diagnostic text", result.stdout + result.stderr)

    def test_version_failure_marks_codex_unverified(self):
        with patch("cer.runtime.shutil.which", return_value="stub"), patch(
            "cer.runtime.run_status", return_value=(1, "codex-cli 0.6.0")
        ):
            result = invoke("doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["codex"], {"status": "unverified", "version": None})

    def test_version_timeout_keeps_doctor_reporting(self):
        with patch("cer.runtime.shutil.which", return_value="stub"), patch(
            "cer.runtime.subprocess.run", side_effect=TimeoutExpired(["stub", "--version"], 15)
        ) as process:
            result = invoke("doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        checks = json.loads(result.stdout)
        self.assertEqual(checks["codex"]["status"], "unverified")
        self.assertEqual(checks["core"]["status"], "ready")
        self.assertEqual(process.call_args.kwargs["timeout"], 15)

    def test_missing_executable_after_discovery_degrades_cleanly(self):
        with patch("cer.runtime.shutil.which", return_value="stub"), patch(
            "cer.runtime.subprocess.run", side_effect=FileNotFoundError("fixture disappeared")
        ):
            result = invoke("doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["codex"], {"status": "unverified", "version": None})
        self.assertEqual(result.stderr, "")

    def test_successful_auth_status_does_not_verify_a_model_turn(self):
        with patch("cer.runtime.shutil.which", return_value="stub"), patch(
            "cer.runtime.run_status", side_effect=[(0, "codex-cli 0.6.0"), (0, "logged in")]
        ) as local, patch("cer.runtime.discover") as network:
            result = invoke("doctor", "--check-auth")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["codex_model"], {"status": "ready", "model_turn": "unverified"})
        self.assertEqual(local.call_args_list, [call(["stub", "--version"]), call(["stub", "login", "status"])])
        network.assert_not_called()

    def test_explicit_signed_out_result_reports_missing_authorization(self):
        with patch("cer.runtime.shutil.which", return_value="stub"), patch(
            "cer.runtime.run_status", side_effect=[(0, "codex-cli 0.6.0"), (1, "NOT LOGGED IN")]
        ):
            result = invoke("doctor", "--check-auth")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["codex_model"],
                         {"status": "authorization-missing", "model_turn": "unverified"})

    def test_unexpected_auth_exit_reports_unverified_without_leaking_output(self):
        with patch("cer.runtime.shutil.which", return_value="stub"), patch(
            "cer.runtime.run_status", side_effect=[(0, "codex-cli 0.6.0"), (1, "fixture diagnostic only")]
        ):
            result = invoke("doctor", "--check-auth")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["codex_model"],
                         {"status": "unverified", "model_turn": "unverified"})
        self.assertNotIn("fixture diagnostic only", result.stdout + result.stderr)

    def test_network_probe_only_verifies_bounded_public_provider_coverage(self):
        provider_result = {"provider_coverage": [{"status": "pass", "detail": "query returned zero matches"}],
                           "leads": []}
        with patch("cer.runtime.shutil.which", return_value=None), patch(
            "cer.runtime.discover", return_value=provider_result
        ) as network:
            result = invoke("doctor", "--probe-network")
        self.assertEqual(result.returncode, 0, result.stderr)
        checks = json.loads(result.stdout)
        self.assertEqual(checks["network"], {"status": "verified", "provider": "crossref",
                                             "detail": "query returned zero matches"})
        self.assertEqual(checks["codex_model"]["status"], "unverified")
        network.assert_called_once_with("Python packaging", "2024-01-01", "2025-01-01", ["crossref"], 1)

    def test_network_probe_failure_does_not_override_auth_status(self):
        provider_result = {"provider_coverage": [{"status": "fail", "detail": "fixture timeout"}]}
        with patch("cer.runtime.shutil.which", return_value="stub"), patch(
            "cer.runtime.run_status", side_effect=[(0, "codex-cli 0.6.0"), (0, "logged in")]
        ), patch("cer.runtime.discover", return_value=provider_result):
            result = invoke("doctor", "--probe-network", "--check-auth")
        self.assertEqual(result.returncode, 0, result.stderr)
        checks = json.loads(result.stdout)
        self.assertEqual(checks["network"], {"status": "resource-unavailable", "provider": "crossref",
                                             "detail": "fixture timeout"})
        self.assertEqual(checks["codex_model"], {"status": "ready", "model_turn": "unverified"})


class SetupCliTests(unittest.TestCase):
    def test_setup_preserves_the_task_and_home(self):
        with TemporaryDirectory(prefix="cer-setup-") as temporary:
            base = Path(temporary)
            workspace = base / "task"
            workspace.mkdir()
            home = base / "home"
            home.mkdir()
            marker = put(workspace / "input.txt", "example input")
            config = put(home / "config.toml", "example configuration")
            before = {path.relative_to(base): path.stat().st_mtime_ns for path in base.rglob("*")}

            result = run(sys.executable, "-B", CER, "setup", cwd=workspace,
                         env=isolated_environment(home))

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["dependency_changes"], [])
            self.assertEqual(marker.read_text(encoding="utf-8"), "example input")
            self.assertEqual(config.read_text(encoding="utf-8"), "example configuration")
            self.assertEqual({path.relative_to(base): path.stat().st_mtime_ns for path in base.rglob("*")}, before)

    def test_setup_requires_the_package_capability_registry(self):
        with TemporaryDirectory(prefix="cer-setup-") as temporary, patch("cer.runtime.ROOT", Path(temporary)):
            result = invoke("setup")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("missing its capability registry", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_setup_does_not_spawn_installers_or_probe_providers(self):
        with patch("cer.runtime.subprocess.run") as launcher, patch("cer.runtime.discover") as network:
            result = invoke("setup")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "ready")
        launcher.assert_not_called()
        network.assert_not_called()


class RouteCliTests(unittest.TestCase):
    def test_route_resolves_the_package_registry_even_with_a_workspace_shadow(self):
        with TemporaryDirectory(prefix="cer-route-") as temporary:
            workspace = Path(temporary)
            shadow = put(workspace / "capabilities.json", "not a registry")
            result = run(sys.executable, "-B", CER, "route", "--mode", "ENGINEERING", cwd=workspace)
            self.assertEqual(shadow.read_text(encoding="utf-8"), "not a registry")
        self.assertEqual(result.returncode, 0, result.stderr)
        route = json.loads(result.stdout)
        self.assertEqual(route["stage"], "requirements")
        self.assertEqual([module["id"] for module in route["modules"]], ["requirements"])

    def test_repeated_use_preserves_required_then_first_requested_module_order(self):
        result = invoke("route", "--short", "--use", "literature", "--use", "verification",
                        "--use", "diagnosis", "--use", "literature")
        self.assertEqual(result.returncode, 0, result.stderr)
        route = json.loads(result.stdout)
        self.assertEqual([module["id"] for module in route["modules"]],
                         ["verification", "literature", "diagnosis"])

    def test_short_route_rejects_either_durable_argument_on_its_own(self):
        for flag, value in (("--mode", "ENGINEERING"), ("--stage", "requirements")):
            with self.subTest(flag=flag):
                result = invoke("route", "--short", flag, value)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("short route cannot carry a durable stage", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_stage_from_another_mode_is_rejected(self):
        result = invoke("route", "--mode", "ENGINEERING", "--stage", "discovery",
                        "--use", "literature")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("unknown stage 'discovery' for ENGINEERING", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_other_optional_modules_do_not_satisfy_the_discovery_choice(self):
        result = invoke("route", "--mode", "RESEARCH", "--stage", "discovery",
                        "--use", "study-screening")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("select at least one", result.stderr)
        self.assertIn("literature", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_verification_route_requires_both_declared_output_kinds(self):
        result = invoke("route", "--mode", "ENGINEERING", "--stage", "verification")
        self.assertEqual(result.returncode, 0, result.stderr)
        route = json.loads(result.stdout)
        self.assertEqual(route["exit_outputs_all"], ["verification", "engineering_handoff"])
        self.assertNotIn("exit_outputs_any_of", route)
        self.assertEqual([module["id"] for module in route["modules"]], ["verification", "handoff"])

    def test_unknown_mode_does_not_return_an_available_stage(self):
        result = invoke("route", "--mode", "PLANNING")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("unknown mode: PLANNING", result.stderr)
        self.assertEqual(result.stdout, "")
