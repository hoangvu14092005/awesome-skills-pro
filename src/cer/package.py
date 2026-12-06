"""Source validation, deterministic release builder and pinned reference auditing."""
from __future__ import annotations

import hashlib
import os
import posixpath
import re
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path

from .core import (DIGEST, IDENTITY, ROOT, SCHEMA_URL, contained, digest, dump,
                   fail_if, indexed, is_link, load, validate, write_atomic)

MARKET = "codex-engineering-research-local"
REV = re.compile(r"[a-f0-9]{40}")
REPO = re.compile(r"https://github.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
SEMVER = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
                    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")
CONTRACTS = ("task-v1", "task-v2", "claims", "research-handoff", "engineering-handoff")
ARCHIVE_FILE_LIMIT = 300
ARCHIVE_SIZE_LIMIT = 20 * 1024 * 1024
REQUIRED = {"plugin.json", ".agents/plugins/marketplace.json", "capabilities.json", "README.md",
            "LICENSE", "LICENSES/README.md", "THIRD_PARTY_NOTICES.md", "upstream.lock.json",
            "package-files.json", "scripts/cer.py", "scripts/trial_audit.py", "pyproject.toml", "uv.lock",
            "skills/cer-workflow/SKILL.md", "skills/cer-workflow/agents/openai.yaml",
            *(f"contracts/{name}.schema.json" for name in CONTRACTS),
            *(f"src/cer/{name}.py" for name in ("__init__", "core", "registry", "state", "experiment",
                                               "research", "graph", "runtime", "package", "cli",
                                               "evaluation", "screening", "trial_audit")),
            *(f"templates/{name}.md" for name in ("task_plan", "findings", "progress",
                                                 "research-brief", "experiment-report"))}


def git_bytes(args):
    result = subprocess.run(["git", *args], capture_output=True, timeout=150, check=False)
    fail_if(result.returncode, f"git {args[0]} failed for the requested upstream input")
    return result.stdout


def lock_entries(root):
    lock = load(root / "upstream.lock.json")
    fail_if(lock["schema_version"] != 1 or len(lock["sources"]) != 10, "expected lock version 1 and ten upstreams")
    entries = indexed(lock["sources"], "repository")
    for url, entry in entries.items():
        fail_if(not REPO.fullmatch(url) or not REV.fullmatch(entry["revision"])
                or any(not isinstance(entry[key], str) or not entry[key].strip()
                       for key in ("default_branch", "license")), "invalid upstream provenance")
        fail_if(entry["classification"] != "reference" or entry["redistributed"] is not False,
                "this release policy permits reference-only upstreams")
        files = indexed(entry["files"], "path")
        fail_if("README.md" not in files, "upstream audit requires a README")
        for name, blob in files.items():
            fail_if(any(part in ("", ".", "..") for part in name.split("/")) or "\\" in name
                    or ":" in name or not DIGEST.fullmatch(blob["sha256"]), "invalid upstream blob")
    return lock


def validate_root(root, source=False, manifest_schema=None):
    manifest = load(root / "plugin.json")
    if manifest_schema:
        schema = load(manifest_schema)
        fail_if(schema.get("$id") != SCHEMA_URL, "requested schema is not Agent Plugins 1.0.0")
        validate(manifest, schema)
    version = manifest.get("version", "")
    match = SEMVER.fullmatch(version) if isinstance(version, str) else None
    fail_if(manifest.get("$schema") != SCHEMA_URL or manifest.get("name") != IDENTITY or not match,
            "invalid portable manifest identity, schema or SemVer")
    fail_if(match[4] and any(s.isdigit() and len(s) > 1 and s.startswith("0") for s in match[4].split(".")),
            "numeric prerelease identifiers cannot have leading zeroes")
    fail_if(set(manifest) != {"$schema", "name", "version", "description", "license", "extensions"}
            or not isinstance(manifest["description"], str) or not manifest["description"].strip()
            or manifest["license"] != "MIT", "manifest fields do not match the release contract")
    overlay = manifest["extensions"]
    fail_if(list(overlay) != ["com.openai"] or set(overlay["com.openai"]) != {"interface"},
            "unexpected OpenAI extension")
    interface = overlay["com.openai"]["interface"]
    fail_if(set(interface) != {"displayName", "shortDescription", "category"}
            or any(not isinstance(v, str) or not v.strip() for v in interface.values()), "invalid OpenAI interface")
    catalog = load(root / ".agents/plugins/marketplace.json")
    plugins = catalog["plugins"]
    fail_if(catalog["name"] != MARKET or len(plugins) != 1 or plugins[0] != {
        "name": IDENTITY, "source": {"source": "local", "path": "./"},
        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
        "category": interface["category"],
    }, "marketplace must register exactly the root plugin")
    fail_if(any((root / path).exists() for path in (".codex-plugin", "hooks", "mcp.json", ".mcp.json")),
            "unexpected compatibility manifest, hook or MCP registry")
    skills = [path.relative_to(root).as_posix() for path in (root / "skills").rglob("SKILL.md")]
    fail_if(skills != ["skills/cer-workflow/SKILL.md"], "expected exactly the CER public skill")
    skill_text = (root / skills[0]).read_text(encoding="utf-8")
    fail_if(not skill_text.startswith("---\nname: cer-workflow\ndescription:") or "capabilities.json" not in skill_text,
            "public skill must consume the registry")
    meta = root / "skills/cer-workflow/agents/openai.yaml"
    fail_if("allow_implicit_invocation: true" not in meta.read_text(encoding="utf-8"),
            "public skill must permit natural-language discovery")
    allowlist = load(root / "package-files.json")["files"]
    fail_if(not allowlist or len(set(allowlist)) != len(allowlist), "empty or duplicate allowlist entries")
    fail_if(len({name.casefold() for name in allowlist}) != len(allowlist), "case collision in allowlist")
    available = set(allowlist)
    for name in allowlist:
        parts = name.split("/")
        fail_if(any(part in {".git", ".cer", ".venv", "dist", "__pycache__", "vendor", "tests"}
                    or part.startswith(".env") or part.endswith(".egg-info") for part in parts)
                or any(name.endswith(ext) for ext in (".pem", ".key", ".pyc", ".zip")),
                f"forbidden release input: {name}")
        file = contained(root, name)
        fail_if(not file.is_file() or not file.stat().st_size, f"missing or empty allowlisted file: {name}")
        if file.suffix == ".png":
            fail_if(not file.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"),
                    f"invalid PNG release input: {name}")
            continue
        text = file.read_text(encoding="utf-8")
        forbidden = r"(?i)(?:[A-Z]:[\\/](?:Users|VuLapTrinh2)[\\/]|-----BEGIN [A-Z ]*PRIVATE KEY-----|sk-[a-zA-Z0-9_-]{32,})"
        fail_if(re.search(forbidden, text), f"possible private path or secret in release input: {name}")
        if name.endswith(".md"):
            for ref in re.findall(r"\]\(([^)\s]+)\)", text):
                if "://" in ref or ref.startswith(("#", "mailto:")):
                    continue
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), ref.split("#", 1)[0]))
                fail_if(target not in available, f"unpackaged Markdown link: {name} -> {ref}")
    registry = load(root / "capabilities.json")
    fail_if(registry["schema_version"] != 1, "unsupported registry version")
    caps = indexed(registry["capabilities"])
    lock = lock_entries(root)
    repos = {row["repository"].removeprefix("https://github.com/") for row in lock["sources"]}
    paths = set(REQUIRED)
    referenced = set()
    for cap in caps.values():
        fail_if(cap["status"] not in ("implemented", "merged", "blocked") or not cap["owner"]
                or not cap["input"] or not cap["output"] or not cap["tests"] or not cap["sources"],
                f"incomplete capability: {cap['id']}")
        fail_if(cap["classification"] != "original implementation", "unexpected import classification")
        paths.add(cap["module"])
        referenced.update(cap["sources"])
        if source:
            for test in cap["tests"]:
                fail_if(not contained(root, test).is_file(), f"missing capability test: {test}")
    for excluded in registry["excluded"]:
        fail_if(not excluded["reason"], "excluded capability requires a reason")
        referenced.update(excluded["sources"])
    fail_if(referenced != repos, "capability coverage does not match the pinned sources")
    fail_if(set(registry["stages"]) != {"ENGINEERING", "RESEARCH", "RESEARCH-TO-ENGINEERING"},
            "expected exactly three durable modes")
    short = registry["short"]
    fail_if(short["id"] != "short" or short["outputs"] or short["owner"] != "coordinator",
            "invalid short route")
    gates = [short]
    for stages in registry["stages"].values():
        indexed(stages)
        fail_if(stages[-1]["id"] != "complete" or stages[-1]["outputs"] or stages[:-1] == [],
                "invalid terminal stage")
        fail_if(any(not stage["outputs"] for stage in stages[:-1]), "durable stage lacks an output gate")
        gates.extend(stages)
    for gate in gates:
        required = gate["required"]
        optional = gate["optional"]
        choices = set(gate.get("choose_any", []))
        known = set(required) | set(optional)
        fail_if(gate["owner"] != "coordinator" or known - caps.keys() or choices - set(optional)
                or len(known) != len(required) + len(optional), "invalid routing gate")
    fail_if(paths - set(allowlist), f"package dependency closure missing {sorted(paths - set(allowlist))}")
    for name in CONTRACTS:
        schema = load(root / f"contracts/{name}.schema.json")
        fail_if(schema.get("type") != "object" or set(schema["required"]) != schema["properties"].keys(),
                f"invalid contract schema: {name}")
    if not source:
        actual = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
        # Installed Python helpers disable bytecode. Validation can therefore
        # compare the entire extracted file set with the release allowlist.
        fail_if(actual != set(allowlist), f"unexpected artifact files: {sorted(actual ^ set(allowlist))}")
    return version, sorted(allowlist), lock


def build(root=ROOT, output=None, source=True):
    version, names, lock = validate_root(root, source=source)
    fail_if(len(names) > ARCHIVE_FILE_LIMIT, "archive exceeds validation bounds")
    files = {}
    size = 0
    for name in names:
        path = contained(root, name)
        data = path.read_bytes() if path.suffix == ".png" else path.read_text(encoding="utf-8").encode("utf-8")
        size += len(data)
        fail_if(size > ARCHIVE_SIZE_LIMIT, "archive exceeds validation bounds")
        files[name] = data
    out = (output or root / "dist").resolve()
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{IDENTITY}-{version}"
    archive = out / f"{stem}.zip"
    with tempfile.NamedTemporaryFile(dir=out, prefix=".cer-build-", delete=False) as stream:
        staging = Path(stream.name)
    try:
        with zipfile.ZipFile(staging, "w", zipfile.ZIP_STORED) as zf:
            for name, data in files.items():
                info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | 0o644) << 16
                zf.writestr(info, data)
        sha256 = digest(staging.read_bytes())
        os.replace(staging, archive)
    finally:
        staging.unlink(missing_ok=True)
    write_atomic(out / f"{stem}.zip.sha256", f"{sha256}  {archive.name}\n")
    receipt = {"name": IDENTITY, "version": version, "archive": archive.name, "sha256": sha256,
               "license": "MIT", "third_party_files": [],
               "files": {name: {"sha256": digest(data), "classification": "original implementation"}
                         for name, data in files.items()}, "reference_provenance": lock["sources"]}
    write_atomic(out / f"{stem}.provenance.json", dump(receipt))
    return {"archive": str(archive), "sha256": sha256, "files": len(files),
            "provenance": str(out / f"{stem}.provenance.json")}


def verify_archive(archive, root):
    expected_checksum = archive.with_suffix(".zip.sha256").read_text(encoding="utf-8").split()
    checksum = digest(archive.read_bytes())
    fail_if(expected_checksum != [checksum, archive.name], "archive checksum mismatch")
    existed = root.exists()
    fail_if(is_link(root) or (existed and any(root.iterdir())), "extract only to an empty directory")
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root if existed else root.parent, prefix=".cer-verify-") as temporary:
        working = Path(temporary)
        staged = working / "plugin"
        staged.mkdir()
        version, count = verify_contents(archive, staged, checksum)
        if existed:
            fail_if(any(path.name != working.name for path in root.iterdir()), "extract only to an empty directory")
            move_verified_files(staged, root)
        else:
            fail_if(root.exists() or is_link(root), "extract only to an empty directory")
            staged.rename(root)
    return {"version": version, "sha256": checksum, "files": count, "root": str(root)}


def move_verified_files(staged, root):
    published = []
    try:
        for member in list(staged.iterdir()):
            published.append(member.rename(root / member.name))
    except OSError:
        for member in reversed(published):
            member.rename(staged / member.name)
        raise


def verify_contents(archive, root, checksum):
    with zipfile.ZipFile(archive) as zf:
        entries = zf.infolist()
        fail_if(len(entries) > ARCHIVE_FILE_LIMIT or sum(e.file_size for e in entries) > ARCHIVE_SIZE_LIMIT,
                "archive exceeds validation bounds")
        names = set()
        for entry in entries:
            name = entry.filename
            fail_if(name.casefold() in names or entry.create_system != 3
                    or not stat.S_ISREG(entry.external_attr >> 16) or entry.is_dir()
                    or entry.date_time != (1980, 1, 1, 0, 0, 0)
                    or entry.compress_type != zipfile.ZIP_STORED, f"invalid ZIP entry: {name}")
            names.add(name.casefold())
            path = contained(root, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(zf.read(entry))
    version, allowlist, lock = validate_root(root)
    receipt = load(archive.with_suffix(".provenance.json"))
    fail_if(receipt["sha256"] != checksum or receipt["reference_provenance"] != lock["sources"]
            or receipt["name"] != IDENTITY or receipt["version"] != version
            or receipt["license"] != "MIT" or receipt["third_party_files"]
            or receipt["archive"] != archive.name or set(receipt["files"]) != set(allowlist),
            "provenance receipt does not match archive")
    for name in allowlist:
        fail_if(receipt["files"][name] != {
            "sha256": digest((root / name).read_bytes()), "classification": "original implementation"
        }, f"provenance file hash mismatch: {name}")
    return version, len(allowlist)


def remote_head(url):
    raw = git_bytes(["ls-remote", "--symref", url + ".git", "HEAD"]).decode().splitlines()
    branch = next(line.split("\t")[0].removeprefix("ref: refs/heads/") for line in raw if line.startswith("ref: refs/heads/"))
    rev = next(line.split("\t")[0] for line in raw if REV.fullmatch(line.split("\t")[0]))
    return branch, rev


def fetched_blobs(entry, revision, checkout=None):
    def read(repo):
        return [{"path": row["path"], "sha256": hashlib.sha256(git_bytes(
            ["-C", str(repo), "show", f"{revision}:{row['path']}"])).hexdigest()}
                for row in entry["files"]]

    if checkout:
        return read(checkout / entry["repository"].removeprefix("https://github.com/").replace("/", "-"))
    with tempfile.TemporaryDirectory(prefix="cer-upstream-") as temporary:
        git_bytes(["init", "-q", temporary])
        git_bytes(["-C", temporary, "fetch", "-q", "--depth=1", entry["repository"] + ".git", revision])
        return read(temporary)


def check_upstreams(root, remote=False, checkout=None):
    entries = lock_entries(root)["sources"]
    for entry in entries:
        if remote or checkout:
            actual = fetched_blobs(entry, entry["revision"], checkout)
            fail_if(actual != entry["files"], f"upstream content drift: {entry['repository']}")
    return {"sources": len(entries), "blobs": sum(len(e["files"]) for e in entries),
            "verification": "git blob bytes" if remote or checkout else "lock metadata only"}


def sync(root, repository, expected, license_note=None, apply=False):
    lock = lock_entries(root)
    entries = indexed(lock["sources"], "repository")
    fail_if(repository not in entries, "repository is outside the locked inventory")
    entry = entries[repository]
    branch, revision = remote_head(repository)
    fail_if(expected != revision, f"review the new default revision before syncing: {revision}")
    blobs = fetched_blobs(entry, revision)
    changed = [after["path"] for before, after in zip(entry["files"], blobs) if before != after]
    note = license_note.strip() if isinstance(license_note, str) else ""
    fail_if(apply and any("license" in name.lower().split("/")[-1] for name in changed) and not note,
            "review the changed license and supply --license-note")
    result = {"repository": repository, "previous": entry["revision"], "revision": revision,
              "default_branch": branch, "changed_audited_paths": changed, "applied": apply}
    if apply:
        entry.update(default_branch=branch, revision=revision, files=blobs,
                     license=note or entry["license"])
        write_atomic(root / "upstream.lock.json", dump(lock))
    return result
