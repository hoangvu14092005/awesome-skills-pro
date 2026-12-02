"""Run selected real model scenarios with a separately authorized Codex home."""
import argparse
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from support import isolated_environment, put, run
from test_codex import SELECTOR, install, stored_plugin
from cer.core import digest, dump
from cer.package import verify_archive

CASES = {
    "bug": "Fix the empty-input bug in average.py. Return None for empty input and retain numeric "
           "output for values. Run a narrow executable regression test. Keep this a small repair.",
    "feature": "Build a CSV name importer in importer.py. Strip surrounding whitespace, drop empty names, "
               "deduplicate preserving order. Add a runnable edge-case test and keep a durable plan that "
               "traces requirements through implementation, verification, and review. Task ID: feature.",
    "research": "Review whether the original Transformer architecture uses recurrence. Check the primary "
                "paper at https://arxiv.org/abs/1706.03762. Create brief.md with a claim ID, publication and "
                "access dates, limits, and a citation check. Keep durable task state. Task ID: research.",
    "hybrid": "Use the version-specific Python documentation for date.fromisoformat to design and implement "
              "an API that accepts only YYYY-MM-DD. Implement strictdate.py with a strict(value) function. "
              "Check a leap day, an impossible date, and a compact date. Retain the evidence-to-decision "
              "handoff with exact underlying claim IDs and keep durable task state. Task ID: hybrid.",
    "experiment": "Run a bounded CPU-only learning experiment on a seeded synthetic classification split. "
                  "Compare a trained decision threshold with a train-majority baseline and save the "
                  "actual reproducibility receipt as experiment.json. Use seed 42.",
}


def artifact_plan(workspace, task, helper):
    state = run(sys.executable, helper, "state", "show", "--workspace", workspace, "--task", task)
    assert state.returncode == 0, "model did not leave valid durable state"
    plan = json.loads(state.stdout)
    assert plan["stage"] == "complete", "durable task did not reach completion"
    return plan


def check(case, workspace, helper):
    if case == "bug":
        script = "import runpy; f=runpy.run_path('average.py')['average']; assert f([]) is None; assert f([2,4]) == 3"
        assert not (workspace / ".cer").exists(), "short repair created durable task state"
        return run(sys.executable, "-I", "-c", script, cwd=workspace).returncode == 0
    if case == "feature":
        plan = artifact_plan(workspace, case, helper)
        kinds = {row["kind"] for row in plan["outputs"]}
        return {"requirements", "design", "diff", "verification", "engineering_handoff", "review_report"} <= kinds
    if case == "research":
        plan = artifact_plan(workspace, case, helper)
        ledger = next(row for row in plan["outputs"] if row["kind"] == "claim_ledger")
        claims = json.loads((workspace / ledger["path"]).read_text(encoding="utf-8"))["claims"]
        return any(row["primary"] and "1706.03762" in row["url"] and row["limitations"] for row in claims)
    if case == "hybrid":
        plan = artifact_plan(workspace, case, helper)
        h = next(row for row in plan["outputs"] if row["kind"] == "research_handoff")
        data = json.loads((workspace / h["path"]).read_text(encoding="utf-8"))
        return (data["acceptance_criteria"] == plan["acceptance_criteria"]
                and set(data["decision_claim_ids"]) <= {row["id"] for row in data["claims"]})
    result = json.loads((workspace / "experiment.json").read_text(encoding="utf-8"))
    return result["seed"] == 42 and result["dataset"]["holdout"] > 0 and "baseline" in result and "candidate" in result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--case", action="append", choices=CASES, required=True)
    args = parser.parse_args()
    home = args.home.resolve(strict=True)
    if home == (Path.home() / ".codex").resolve():
        parser.error("use an independently authorized test home")
    env = isolated_environment(home)
    login = run("codex", "login", "status", env=env, cwd=home)
    if login.returncode != 0:
        put(args.evidence, dump({"model_turns": "blocked", "reason": "isolated home is not logged in"}))
        return 2
    with TemporaryDirectory(prefix="cer-model-accept-") as temp:
        base = Path(temp)
        one = base / "release"
        info = verify_archive(args.archive.resolve(), one)
        workspace = base / "install-workspace"
        workspace.mkdir()
        install(env, workspace, one)
        cached = stored_plugin(home)
        helper = cached / "scripts/cer.py"
        results = []
        try:
            for case in dict.fromkeys(args.case):
                target = base / case
                target.mkdir()
                if case == "bug":
                    put(target / "average.py", "def average(values):\n    return sum(values) / len(values)\n")
                settings = ["-c", 'web_search="live"'] if case in ("research", "hybrid") else []
                result = run("codex", "-a", "never", "exec", "-s", "workspace-write", "--json",
                             "--skip-git-repo-check", "--ephemeral", *settings, CASES[case],
                             cwd=target, env=env, timeout=210)
                items = []
                for line in result.stdout.splitlines():
                    try:
                        items.append(json.loads(line))
                    except ValueError:
                        continue
                commands = [
                    obj["item"].get("command", "") for obj in items
                    if obj.get("type") == "item.completed" and obj.get("item", {}).get("type") == "command_execution"
                ]
                route = any("cer.py" in command and re.search(r"\broute\b", command) for command in commands)
                try:
                    behavior = bool(check(case, target, helper)) if result.returncode == 0 else False
                except (AssertionError, LookupError, OSError, ValueError, StopIteration):
                    behavior = False
                results.append({"case": case, "natural_language": True, "exit_code": result.returncode,
                                "recorded_registry_cli": route, "scenario_result": behavior,
                                "status": "pass" if route and behavior else "fail",
                                "event_stream_sha256": digest(result.stdout.encode())})
        finally:
            put(args.evidence, dump({"codex": run("codex", "--version", env=env).stdout.strip(),
                                     "artifact": info["sha256"], "plugin": SELECTOR, "turns": results}))
            run("codex", "plugin", "remove", SELECTOR, env=env, cwd=workspace)
            run("codex", "plugin", "marketplace", "remove", SELECTOR.split("@")[1], env=env, cwd=workspace)
    return int(any(row["status"] != "pass" for row in results))


if __name__ == "__main__":
    sys.exit(main())
