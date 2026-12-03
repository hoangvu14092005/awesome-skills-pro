"""Local diagnostics. External and model checks are explicit."""
import shutil
import subprocess
import sys

from .core import ROOT, fail_if
from .research import discover


def run_status(args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, errors="replace", check=False, timeout=15)
        return result.returncode, (result.stdout + result.stderr).strip()
    except (OSError, subprocess.TimeoutExpired):
        return None, ""


def doctor(probe_network=False, check_auth=False):
    version = ".".join(map(str, sys.version_info[:3]))
    checks = {"core": {"status": "ready", "python": version},
              "hooks": {"status": "not-applicable", "detail": "package declares no hooks or trust requirement"},
              "git": {"status": "ready" if shutil.which("git") else "dependency-missing"},
              "network": {"status": "unverified", "detail": "use --probe-network for a public request"},
              "codex_model": {"status": "unverified", "detail": "use --check-auth for a login-status check"},
              "large_ml_run": {"status": "resource-unavailable", "detail": "no GPU or external run requested"}}
    codex = shutil.which("codex")
    if codex:
        code, output = run_status([codex, "--version"])
        checks["codex"] = {"status": "ready" if code == 0 else "unverified",
                           "version": output.splitlines()[0] if code == 0 and output.startswith("codex-cli ") else None}
        if check_auth:
            code, output = run_status([codex, "login", "status"])
            if code == 0:
                status = "ready"
            elif code is None or "not logged in" not in output.casefold():
                status = "unverified"
            else:
                status = "authorization-missing"
            checks["codex_model"] = {"status": status, "model_turn": "unverified"}
    else:
        checks["codex"] = {"status": "dependency-missing"}
        if check_auth:
            checks["codex_model"] = {"status": "dependency-missing", "model_turn": "unverified"}
    if probe_network:
        result = discover("Python packaging", "2024-01-01", "2025-01-01", ["crossref"], 1)
        available = result["provider_coverage"][0]
        checks["network"] = {"status": "verified" if available["status"] == "pass" else "resource-unavailable",
                             "provider": "crossref", "detail": available["detail"]}
    return checks


def setup():
    fail_if(sys.version_info < (3, 10), "Python 3.10+ is required")
    fail_if(not (ROOT / "capabilities.json").is_file(), "package is missing its capability registry")
    return {"status": "ready", "dependency_changes": [],
            "next": "Use Codex marketplace and plugin commands documented in README.md."}
