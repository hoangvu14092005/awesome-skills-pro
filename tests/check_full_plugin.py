"""Verify an extracted full plugin using a new Codex home and app-server."""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from full_lookup_cases import CASES
from test_codex import AppServer
from support import isolated_environment, run

MARKET = "codex-engineering-research-full"
PLUGIN = "codex-engineering-research"
SELECTOR = f"{PLUGIN}@{MARKET}"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def check_lookup_cases(entry, workdir):
    for case, mode, intent, expected, query in CASES:
        result = run(sys.executable, "-B", entry / "select_skill.py", "find", mode, intent, query, cwd=workdir)
        require(result.returncode == 0, f"{case}: {result.stderr}")
        ranked = [method["id"] for method in json.loads(result.stdout)]
        require(ranked and ranked[0] == expected, f"{case}: expected {expected} first, got {ranked}")


def bytes_sha(data):
    return hashlib.sha256(data).hexdigest()


def json_file(value):
    return json.loads(value.read_text(encoding="utf-8"))


def file_sha(path):
    out = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            out.update(block)
    return out.hexdigest()


def win_long(path):
    if os.name != "nt":
        return path
    power = chr(92)
    return Path(power * 2 + "?" + power + str(path))


def extract(archive, target):
    receipt_hash, receipt_name = archive.with_suffix(".zip.sha256").read_text(encoding="ascii").split()
    require(receipt_name == archive.name and file_sha(archive) == receipt_hash, "archive checksum mismatch")
    with ZipFile(archive) as files:
        inventory = set()
        require(len(files.infolist()) <= 25000, "too many files in full bundle")
        require(sum(info.file_size for info in files.infolist()) < 512 * 1024**2,
                "archive exceeds verification budget")
        for info in files.infolist():
            path = info.filename.split("/")
            require(not any(p in ("", ".", "..") or ":" in p or "\\" in p for p in path), "unsafe path")
            require(info.filename.casefold() not in inventory, "case collision")
            require(stat.S_ISREG(info.external_attr >> 16), "expected a regular archive file")
            inventory.add(info.filename.casefold())
            out = win_long(target.joinpath(*path))
            out.parent.mkdir(parents=True, exist_ok=True)
            with files.open(info) as src, out.open("xb") as dest:
                shutil.copyfileobj(src, dest)
    return receipt_hash


def check(archive, base, evidence=None):
    target = base / "pkg"
    checksum = extract(archive, target)
    plugin = json_file(target / "plugin.json")
    market_file = target / ".agents/plugins/marketplace.json"
    market = json_file(market_file)
    require(plugin["name"] == PLUGIN and market["name"] == MARKET and len(market["plugins"]) == 1,
            "expected one portable plugin and a single direct marketplace entry")
    require(not (target / "hooks").exists() and not (target / "mcp.json").exists(),
            "unexpected automatic integration")
    provenance = json_file(target / "upstream-provenance.json")
    require(len(provenance["sources"]) == 11, "expected eleven original source trees")
    public = set()
    for source in provenance["sources"]:
        directory = target / "upstreams" / source["id"]
        require((directory / "README.md").is_file(), f"missing original README for {source['id']}")
        require(bool(source["skills"]), f"no direct skills for {source['id']}")
        for skill in source["skills"]:
            public.add(f"{PLUGIN}:{skill['name']}")
            published = target / PurePosixPath(skill["path"])
            original = target / PurePosixPath(skill["upstream"])
            require(bytes_sha(win_long(published).read_bytes()) == skill["skill_sha256"], "public skill hash mismatch")
            require(bytes_sha(win_long(original).read_bytes()) == skill["upstream_sha256"], "original skill hash mismatch")
    require(sum(len(s["skills"]) for s in provenance["sources"]) == len(public), "duplicate skill names")
    entry = target / "skills/engineering-research"
    rows = json_file(entry / "index.json")
    notes = json_file(target / "reference-supplements.json")
    require(len({n["path"] for n in notes}) == len(notes) == 19, "supplement inventory differs")
    for note in notes:
        method = next(r for r in rows if r["id"] == note["skill"])
        referenced = (target / method["upstream"]).parent / note["reference"]
        installed_note = target / note["path"]
        require(referenced.samefile(installed_note) and file_sha(installed_note) == note["sha256"],
                "unresolved or altered supplemental note")
        if not note["source"].startswith("https://"):
            require((installed_note.parent / note["source"]).is_file(), "dangling local primary source")
    for intent, name in (("minimize","ponytail-ponytail"), ("change-review","ponytail-review"),
                         ("repo-audit","ponytail-audit"), ("debt","ponytail-debt")):
        selected = run(sys.executable, "-B", entry / "select_skill.py", "find", "engineering", intent,
                       "--apply", cwd=base)
        require(selected.returncode == 0 and "Specialist: " + name in selected.stdout, "Ponytail route failed")
    require({f"{PLUGIN}:{r['id']}" for r in rows} == public, "routing index differs from catalog")
    require(len(rows) == len(public), "duplicate routing entries")
    require("allow_implicit_invocation: true" in (entry / "agents/openai.yaml").read_text(), "entry disabled")
    for item in rows:
        policy = target / "skills" / item["id"] / "agents/openai.yaml"
        require("allow_implicit_invocation: false" in policy.read_text(), "specialist leaked into discovery prompt")
    for mode, intent in (("engineering", "diagnose"), ("research", "evidence"), ("hybrid", "implement")):
        command = [sys.executable, "-B", entry / "select_skill.py"]
        found = run(*command, "find", mode, intent, cwd=base)
        require(found.returncode == 0, found.stderr)
        choice = json.loads(found.stdout)[0]["id"]
        loaded = run(*command, "read", choice, cwd=base)
        require(loaded.returncode == 0 and choice in loaded.stdout and "---" in loaded.stdout, "specialist unavailable")
    check_lookup_cases(entry, base)
    catalog = (target / "skill-catalog.html").read_text(encoding="utf-8")
    match = re.search(r'id="catalog-data">(.*?)</script>', catalog, flags=re.DOTALL)
    require(match is not None, "missing offline catalog data")
    payload = json.loads(match[1])
    require(payload["plugin"] == PLUGIN and payload["version"] == plugin["version"]
            and {f"{PLUGIN}:{row['id']}" for row in payload["skills"]} == public,
            "offline catalog must match the installed skills")
    require({row["id"] for row in payload["tasks"]} <= {row["id"] for row in payload["skills"]},
            "starter tasks point to unavailable skills")
    sidecar = archive.with_suffix(".skill-catalog.html")
    if sidecar.is_file():
        require(sidecar.read_bytes() == (target / "skill-catalog.html").read_bytes(),
                "bundled and standalone catalogs differ")
    task = base / "task"
    task.mkdir()
    home = base / "home"
    home.mkdir()
    (home / "config.toml").write_text("[analytics]\nenabled = false\n", encoding="utf-8")
    env = isolated_environment(home)
    for args in (("plugin", "marketplace", "add", target, "--json"),
                 ("plugin", "add", SELECTOR, "--json")):
        result = run("codex", *args, env=env, cwd=task, timeout=120)
        require(result.returncode == 0, result.stderr + result.stdout)
    installation = json.loads(result.stdout)
    require(installation["version"] == plugin["version"], "installed version does not match package")
    with AppServer(env, task) as server:
        server.request("initialize", {"clientInfo": {"name": "cer-full-test", "version": "1"},
                                      "capabilities": {"experimentalApi": True}})
        server.send({"method": "initialized"})
        discovery = server.request("plugin/read", {"marketplacePath": str(market_file),
                                                    "pluginName": PLUGIN})["plugin"]
    names = {item["name"] for item in discovery["skills"] if item["enabled"]}
    public.add(f"{PLUGIN}:engineering-research")
    require(names == public, f"Codex expected {len(public)}, found {len(names)}; "
            f"missing sample: {sorted(public-names)[:12]}; unexpected sample: {sorted(names-public)[:12]}")
    require(not discovery["hooks"] and not discovery["mcpServers"] and not discovery["apps"],
            "upstream integrations leaked into the active plugin")
    installed_by_source = {source["id"]: len(source["skills"]) for source in provenance["sources"]}
    version = run("codex", "--version", env=env, cwd=task).stdout.strip()
    report = {"version": plugin["version"], "codex": version, "sha256": checksum,
              "regular_upstream_files": sum(source["regular_files"] for source in provenance["sources"]),
              "sources": installed_by_source, "discovered_and_enabled": len(names),
              "automatic_entry": "engineering-research", "auto_eligible": sum(bool(r["intents"]) for r in rows),
              "catalog_entries": len(payload["skills"]), "starter_tasks": len(payload["tasks"]),
              "lookup_cases": len(CASES),
              "hooks": 0, "mcp_servers": 0, "apps": 0}
    if evidence:
        evidence.parent.mkdir(parents=True, exist_ok=True)
        evidence.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--keep-base", type=Path, help="create a new trial directory for subsequent authenticated model tests")
    args = parser.parse_args()
    if args.keep_base:
        args.keep_base.mkdir(parents=True, exist_ok=False)
        check(args.archive.resolve(), args.keep_base.resolve(), args.evidence)
    else:
        with TemporaryDirectory(prefix="cerf-") as temporary:
            check(args.archive.resolve(), Path(temporary), args.evidence)
