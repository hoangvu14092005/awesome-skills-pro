"""Actual isolated installation and discovery. No model login is used here."""
import json
import os
from pathlib import Path
from queue import Empty, Queue
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
import unittest

from support import Harness, isolated_environment, put, run
from cer.core import IDENTITY, digest, dump, load
from cer.package import MARKET, build, verify_archive

SELECTOR = f"{IDENTITY}@{MARKET}"


class AppServer:
    def __init__(self, env, cwd):
        self.process = subprocess.Popen(["codex", "app-server", "--listen", "stdio://"],
            env=env, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        self.lines = Queue()
        self.writer = Thread(target=self.collect, daemon=True)
        self.writer.start()
        self.serial = 0

    def collect(self):
        for line in self.process.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def send(self, payload):
        self.process.stdin.write(json.dumps(payload) + "\n")
        self.process.stdin.flush()

    def request(self, method, params):
        self.serial += 1
        self.send({"id": self.serial, "method": method, "params": params})
        while True:
            try:
                line = self.lines.get(timeout=20)
            except Empty as exc:
                raise AssertionError(f"Codex app-server timed out at {method}") from exc
            if line is None:
                raise AssertionError(f"Codex app-server closed at {method}")
            message = json.loads(line)
            if message.get("id") == self.serial:
                assert "result" in message, message
                return message["result"]

    def __enter__(self):
        return self

    def __exit__(self, *unused):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=5)
        self.writer.join(timeout=2)
        self.process.stdout.close()


def run_codex(env, workspace, *args, ok=True):
    result = run("codex", *args, cwd=workspace, env=env, timeout=60)
    if ok:
        assert result.returncode == 0, f"codex {' '.join(map(str, args))}\n{result.stdout}\n{result.stderr}"
    return result


def install(env, workspace, market):
    run_codex(env, workspace, "plugin", "marketplace", "add", market, "--json")
    run_codex(env, workspace, "plugin", "add", SELECTOR, "--json")


def remove(env, workspace):
    run_codex(env, workspace, "plugin", "remove", SELECTOR, "--json")
    run_codex(env, workspace, "plugin", "marketplace", "remove", MARKET, "--json")


def stored_plugin(home):
    manifests = sorted((home / "plugins").rglob("plugin.json"))
    candidates = [p for p in manifests if load(p).get("name") == IDENTITY]
    assert len(candidates) == 1, candidates
    return candidates[0].parent


def security_config(home):
    put(home / "config.toml", '[analytics]\nenabled = false\n\n[skills.bundled]\nenabled = false\n')


def inventory(root):
    return {path.relative_to(root).as_posix(): digest(path.read_bytes())
            for path in root.rglob("*") if path.is_file()}


@unittest.skipUnless(os.environ.get("CER_RUN_CODEX") == "1", "set CER_RUN_CODEX=1 for the real CLI gate")
class CodexTests(unittest.TestCase):
    def test_install_discovery_reinstall_upgrade_rollback_and_resume(self):
        self.assertTrue(shutil.which("codex"), "Codex CLI is required for the requested test")
        archive_override = os.environ.get("CER_TEST_ARCHIVE")
        with tempfile.TemporaryDirectory(prefix="cer-accept ") as temporary:
            base = Path(temporary)
            home = base / "codex-home"
            home.mkdir()
            env = isolated_environment(home)
            security_config(home)
            h = Harness(base)
            one = base / "release 1"
            first = Path(archive_override).resolve() if archive_override else Path(build(output=base / "a")["archive"])
            first_verified = verify_archive(first, one)
            one_inventory = inventory(one)
            preauth = run_codex(env, h.root, "login", "status", ok=False)
            self.assertNotEqual(preauth.returncode, 0)
            self.assertIn("not logged in", (preauth.stdout + preauth.stderr).casefold())
            install(env, h.root, one)
            initial = stored_plugin(home)
            h.cer = initial / "scripts/cer.py"
            self.assertEqual(h.cli("validate", "--artifact")["version"], first_verified["version"])
            self.assertEqual(inventory(initial), one_inventory)
            initial_inventory = inventory(initial)
            loc = one / ".agents/plugins/marketplace.json"
            with AppServer(env, h.root) as server:
                server.request("initialize", {"clientInfo": {"name": "cer-acceptance", "version": "1"},
                                                        "capabilities": {"experimentalApi": True}})
                server.send({"method": "initialized"})
                item = server.request("plugin/read", {"marketplacePath": str(loc), "pluginName": IDENTITY})["plugin"]
                self.assertTrue(item["summary"]["installed"], item["summary"])
                skills = item["skills"]
                self.assertEqual([(skill["name"], skill["enabled"]) for skill in skills], [(f"{IDENTITY}:cer-workflow", True)])
                self.assertEqual(item["hooks"], [])
                self.assertEqual(item["mcpServers"], [])
                global_skills = server.request("skills/list", {"cwds": [str(h.root)], "forceReload": True})
            discovery_names = [s['name'] for group in global_skills['data'] for s in group['skills']]
            self.assertIn(f"{IDENTITY}:cer-workflow", discovery_names)
            if os.environ.get("CER_STRICT_DISCOVERY") == "1":
                self.assertEqual(discovery_names, [f"{IDENTITY}:cer-workflow"])
            prompts = ("Implement an importer with validation and tests.",
                       "Review recent primary research and cite your findings.")
            for prompt in prompts:
                rendered = run_codex(env, h.root, "debug", "prompt-input", prompt).stdout
                self.assertIn("cer-workflow", rendered)
                self.assertIn(prompt, rendered)
            version = run_codex(env, h.root, "--version").stdout.strip()
            self.assertIn("codex-cli ", version)
            h.init()
            h.attach("requirements", "Acceptance criterion survives version changes")
            plan = h.cli("state", "resume", *h.selector)
            extra = ("--workspace", h.root, "--task", "independent", "--session", "two")
            h.cli("state", "init", *extra, "--mode", "RESEARCH", "--goal", "Keep another task",
                  "--criteria", base / "criteria.json", "--next-action", "Define scope")
            self.assertEqual(h.cli("state", "resume", *extra)["stage"], "question")
            self.assertIn("already exists", h.cli("state", "init", *extra, "--mode", "RESEARCH",
                          "--goal", "Duplicate", "--criteria", base / "criteria.json",
                          "--next-action", "Duplicate", ok=False))
            run_codex(env, h.root, "plugin", "add", SELECTOR, "--json")
            self.assertEqual(stored_plugin(home), initial)
            self.assertEqual(inventory(initial), initial_inventory)
            self.assertEqual(inventory(one), one_inventory)
            assets = []
            major, minor, patch = first_verified["version"].split("-")[0].split("+")[0].split(".")
            candidate = f"{major}.{minor}.{int(patch) + 1}"
            for name, value in (("candidate", candidate), ("rollback", first_verified["version"])):
                if name == "candidate":
                    fixture = base / "test upgrade files"
                    shutil.copytree(one, fixture)
                    manifest = load(fixture / "plugin.json")
                    manifest["version"] = value
                    put(fixture / "plugin.json", dump(manifest))
                    staged = Path(build(root=fixture, output=base / "candidate-artifact",
                                        source=False)["archive"])
                    src = base / "test candidate extracted"
                    verify_archive(staged, src)
                else:
                    src = one
                remove(env, h.root)
                install(env, h.root, src)
                cached = stored_plugin(home)
                h.cer = cached / "scripts/cer.py"
                self.assertEqual(h.cli("validate", "--artifact")["version"], value)
                self.assertEqual(h.cli("state", "resume", *h.selector), plan)
                self.assertEqual(h.cli("state", "resume", *extra)["stage"], "question")
                self.assertEqual(inventory(cached), inventory(src))
                assets.append({"operation": name, "version": value, "resume": "pass"})
            report = {"codex": version, "python": sys.version.split()[0],
                      "build": {"version": first_verified["version"], "sha256": first_verified["sha256"],
                                "files": first_verified["files"]}, "plugin_identity": SELECTOR,
                      "plugin_skill": [s["name"] for s in skills], "plugin_hooks": item["hooks"],
                      "plugin_mcp": item["mcpServers"], "local_install": "pass",
                      "app_server_discovery": "pass", "global_skill_names": [
                          s["name"] for group in global_skills["data"] for s in group["skills"]],
                      "separate_home_missing_auth": "pass", "repeat_install": "pass",
                      "natural_prompt_skill_metadata": "pass; no model turn",
                      "no_package_writes": "pass", "task_isolation": "pass",
                      "release_sequence": assets, "model_turn": "not-attempted",
                      "commands": ["codex login status", "codex plugin marketplace add PATH --json",
                          f"codex plugin add {SELECTOR} --json", "codex app-server --listen stdio://",
                          f"codex plugin remove {SELECTOR} --json", f"codex plugin marketplace remove {MARKET} --json"]}
            destination = os.environ.get("CER_CODEX_EVIDENCE")
            if destination:
                Path(destination).parent.mkdir(parents=True, exist_ok=True)
                Path(destination).write_text(dump(report), encoding="utf-8")
