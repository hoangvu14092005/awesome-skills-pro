import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("CER_ACCEPTANCE_ROOT") or Path(__file__).resolve().parents[1])
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))
CER = ROOT / "scripts" / "cer.py"


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value,
                    encoding="utf-8")
    return path


def run(*args, cwd=None, env=None, timeout=45):
    return subprocess.run(list(map(str, args)), cwd=cwd, env=env, text=True, encoding="utf-8",
                          errors="replace", capture_output=True, timeout=timeout, check=False)


class Harness:
    def __init__(self, base, task="scenario", mode="ENGINEERING", cer=CER):
        self.base = base
        self.root = base / "workspace"
        self.root.mkdir()
        self.task = task
        self.session = "session-1"
        self.prefix = f".cer/tasks/{task}/outputs"
        self.cer = cer
        self.criteria = [{"id": "R1", "text": "The observable outcome passes the agreed check."}]
        self.generation = 0
        self.mode = mode

    def cli(self, *args, ok=True):
        result = run(sys.executable, self.cer, *args, cwd=self.root)
        if not ok:
            assert result.returncode == 2, result
            return result.stderr
        assert result.returncode == 0, result
        return json.loads(result.stdout)

    def init(self):
        criteria = put(self.base / "criteria.json", self.criteria)
        return self.cli("state", "init", *self.selector, "--mode", self.mode, "--goal", "Prove the scenario",
                        "--criteria", criteria, "--next-action", "Inspect the inputs")

    @property
    def selector(self):
        return "--workspace", self.root, "--task", self.task, "--session", self.session

    def attach(self, kind, body, *, ev_kind="inspection", status="pass", advance=True, extra=()):
        path = f"{self.prefix}/{kind}.{'json' if isinstance(body, dict) else 'md'}"
        put(self.root / path, body)
        evidence = {"id": f"E{self.generation}", "kind": ev_kind, "status": status,
                    "detail": f"{kind} inspected or executed", "locator": path}
        self.attach_receipt(kind, path, evidence, advance=advance, extra=extra)
        return path, evidence

    def attach_receipt(self, kind, path, evidence, *, advance=True, extra=()):
        receipt = put(self.base / "evidence.json", evidence)
        args = ["state", "update", *self.selector, "--generation", self.generation,
                "--output", kind, path, "--evidence", receipt, "--next-action", "Check next output", *extra]
        if advance:
            args.append("--advance")
        result = self.cli(*args)
        self.generation = result["generation"]
        return result


def isolated_environment(home):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CODEX_", "OPENAI_"))}
    env["CODEX_HOME"] = str(home)
    env["NO_COLOR"] = "1"
    return env
