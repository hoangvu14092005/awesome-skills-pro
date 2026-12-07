"""Build the private Codex collection from the eleven pinned Git trees."""
import argparse
import hashlib
from fnmatch import fnmatchcase
import json
import posixpath
import re
import stat
import subprocess
import tempfile
import zipfile
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

import full_catalog

ROOT = Path(__file__).resolve().parents[1]
FULL_REVISION = 10
SOURCES = {
    "DietrichGebert/ponytail": "ponytail",
    "openai/plugins": "openai",
    "mattpocock/skills": "matt",
    "obra/superpowers": "superpowers",
    "addyosmani/agent-skills": "addy",
    "mvanhorn/last30days-skill": "last30days",
    "Imbad0202/academic-research-skills-codex": "ars",
    "Orchestra-Research/AI-Research-SKILLs": "orchestra",
    "Graphify-Labs/graphify": "graphify",
    "OthmanAdi/planning-with-files": "planning",
    "affaan-m/ECC": "ecc",
}
FIXED_SKILLS = {
    "graphify": "skills/graphify/SKILL.md",
    "last30days": "skills/last30days/SKILL.md",
    "ars": "plugins/ars-codex/skills/academic-research-suite/SKILL.md",
    "planning": ".codex/skills/planning-with-files/SKILL.md",
}
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
RESERVED = re.compile(r"(?i)(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)")


def checked(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def git(*args, cwd=None):
    return subprocess.check_output(["git", *args], cwd=cwd, timeout=180)


def safe_path(name):
    parts = name.split("/")
    checked(all(part and part not in (".", "..") and part[-1] not in ". "
                and not RESERVED.match(part)
                and not any(c in '<>:"\\|?*' or ord(c) < 32 for c in part)
                for part in parts), f"unsafe archive path: {name!r}")


def skill_target(source, path):
    parts = PurePosixPath(path).parts
    if parts[-1] != "SKILL.md":
        return None
    if source == "ponytail" and len(parts) == 3 and parts[0] == "skills":
        return parts[1].removeprefix("ponytail-"), 1
    if source in FIXED_SKILLS:
        return (parts[-2], 1) if path == FIXED_SKILLS[source] else None
    if source == "openai":
        if path == ".agents/skills/plugin-creator/SKILL.md":
            return "plugin-creator", 1
        if len(parts) >= 5 and parts[0] == "plugins" and parts[2] == "skills":
            return "-".join((parts[1], *parts[3:-1])), 1
    if source == "matt" and len(parts) == 4 and parts[0] == "skills":
        return parts[-2], 1
    if source in ("addy", "superpowers") and len(parts) == 3 and parts[0] == "skills":
        return parts[-2], 1
    if source == "orchestra" and len(parts) == 3 and re.fullmatch(r"\d{1,2}-.+", parts[0]):
        return parts[-2], 1
    if source == "orchestra" and path == "0-autoresearch-skill/SKILL.md":
        return "autoresearch", 1
    if source == "ecc":
        if len(parts) == 4 and parts[:2] == (".agents", "skills"):
            return parts[-2], 2
        if len(parts) == 3 and parts[0] == "skills":
            return parts[-2], 1
    return None


def skill_name(source, slug):
    cleaned = re.sub(r"[^a-z0-9]+", "-", f"{source}-{slug}".lower()).strip("-")
    if len(cleaned) > 64:
        cleaned = f"{cleaned[:54].rstrip('-')}-{sha(cleaned.encode())[:9]}"
    return cleaned


def split_skill(raw):
    text = raw.decode("utf-8-sig")
    parts = re.split(r"(?m)^---[ \t]*\r?$", text, maxsplit=2)
    checked(len(parts) == 3 and not parts[0].strip(), "missing skill frontmatter")
    block, body = parts[1:]
    import yaml
    metadata = yaml.safe_load(block)
    checked(isinstance(metadata, dict) and isinstance(metadata.get("description"), str),
            "skill description must be a YAML string")
    description = " ".join(metadata["description"].split())
    checked(bool(description), "empty skill description")
    return description, body.strip("\r\n") + "\n"


def direct_skill(name, description, source_path, body):
    header = json.dumps(description[:650], ensure_ascii=False)
    resource_root = str(PurePosixPath(source_path).parent)
    intro = (
        "This skill contains the upstream workflow body below. Find the plugin root "
        "by looking for its manifest and upstream-provenance.json. Resolve upstream "
        f"skill-relative references, assets and scripts under `{resource_root}` at that root. "
        "The upstream repository root is the corresponding folder under `upstreams/`. "
        "When starting a task, keep outputs in the task workspace. Use the available Codex tools "
        "and the permissions of this session. Host-specific slash commands may refer to the "
        "corresponding direct skill in this plugin's skill selector. Automatic hooks and service "
        "connectors need their own setup. Run only the requested scope and keep recurring or autonomous "
        "jobs subject to explicit authorization. For local tool paths, see `runtimes.local.json` "
        "in the source marketplace when present. Verify any upstream command before running it.\n\n"
    )
    if name.startswith("ponytail-"):
        intro += ("Codex integration: apply this method to the current deliverable. Session modes, hooks, "
                  "config changes and installers are outside this method. See upstreams/ponytail/LICENSE.\n\n")
    return f"---\nname: {name}\ndescription: {header}\n---\n\n{intro}{body}".encode("utf-8")


@contextmanager
def repository(url, revision, cache):
    checked(url.startswith("https://github.com/") and url.removeprefix("https://github.com/") in SOURCES,
            f"unexpected repository URL: {url}")
    checked(re.fullmatch(r"[a-f0-9]{40}", revision), "invalid pinned revision")
    if cache is not None:
        path = cache / url.removeprefix("https://github.com/").replace("/", "-")
        checked(git("rev-parse", f"{revision}^{{commit}}", cwd=path).decode().strip() == revision,
                f"cache is missing the pinned commit for {url}")
        yield path
        return
    with tempfile.TemporaryDirectory(prefix="cer-git-") as temporary:
        git("init", "-q", cwd=temporary)
        git("fetch", "-q", "--depth=1", url + ".git", revision, cwd=temporary)
        yield Path(temporary)


def entries(path, revision):
    seen = set()
    for record in git("ls-tree", "-r", "-l", "-z", revision, cwd=path).split(b"\0"):
        if not record:
            continue
        info, path_bytes = record.split(b"\t", 1)
        mode, kind, blob, size = info.decode("ascii").split()
        name = path_bytes.decode("utf-8")
        safe_path(name)
        checked(name.casefold() not in seen, f"case collision: {name}")
        seen.add(name.casefold())
        checked(kind == "blob" and mode in ("100644", "100755", "120000"), f"unsupported Git entry: {name}")
        yield mode, blob, int(size), name


def snapshot(archive, path, entry):
    url, revision = entry["repository"], entry["revision"]
    source = SOURCES[url.removeprefix("https://github.com/")]
    count = 0
    links = []
    selected = {}
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=path, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as process:
        for mode, blob, size, name in entries(path, revision):
            if source == "ponytail" and name not in entry["files"]:
                continue
            process.stdin.write((blob + "\n").encode("ascii"))
            process.stdin.flush()
            head = process.stdout.readline().decode("ascii").split()
            checked(head == [blob, "blob", str(size)], f"unexpected blob header for {source}/{name}")
            data = process.stdout.read(size)
            if source == "ponytail":
                checked(sha(data) == entry["files"][name], f"Ponytail checksum mismatch: {name}")
            checked(len(data) == size and process.stdout.read(1) == b"\n", "truncated Git blob")
            checked(hashlib.sha1(f"blob {size}\0".encode() + data).hexdigest() == blob,
                    f"Git blob integrity failed: {source}/{name}")
            if mode == "120000":
                links.append({"path": name, "target": data.decode("utf-8"), "git_blob": blob})
                continue
            locator = f"upstreams/{source}/{name}"
            write_entry(archive, locator, data, mode == "100755")
            count += 1
            match = skill_target(source, name)
            if match:
                slug, priority = match
                existing = selected.get(slug)
                if existing is None or priority > existing[0]:
                    selected[slug] = (priority, locator, data)
        process.stdin.close()
        checked(process.wait(timeout=30) == 0, "git cat-file failed")
    public = []
    skipped = []
    used = set()
    for slug, (_, locator, data) in sorted(selected.items()):
        name = skill_name(source, slug)
        if name in used:
            name = f"{name[:54].rstrip('-')}-{sha(locator.encode())[:9]}"
        try:
            description, body = split_skill(data)
        except (UnicodeError, ValueError) as exc:
            skipped.append({"upstream": locator, "reason": str(exc)})
            continue
        checked(name not in used, f"duplicate skill: {name}")
        used.add(name)
        group = full_catalog.group_for(source, name)
        folder = f"skills/{name}"
        skill = f"{folder}/SKILL.md"
        adapted = direct_skill(name, description, locator, body)
        write_entry(archive, skill, adapted)
        write_entry(archive, f"{folder}/agents/openai.yaml",
                    b"policy:\n  allow_implicit_invocation: false\n")
        public.append({"name": name, "group": group, "description": description[:650],
                       "path": skill, "upstream": locator,
                       "upstream_sha256": sha(data), "skill_sha256": sha(adapted)})
    checked(bool(public), f"no selectable skills from {source}")
    if source == "ponytail":
        checked(count == len(entry["files"]), "missing locked Ponytail inputs")
    return {"id": source, "repository": url, "revision": revision, "license": entry["license"],
            "regular_files": count, "symlinks_recorded": links, "skills": public, "skipped": skipped}


def write_entry(archive, name, data, executable=False):
    safe_path(name)
    info = zipfile.ZipInfo(name, FIXED_TIME)
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | (0o755 if executable else 0o644)) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    archive.writestr(info, data)


def file_sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_selector(archive, reports):
    source = ROOT / "full"
    entry = "skills/engineering-research"
    policy = json.loads((source / "eligibility.json").read_text(encoding="utf-8"))
    technologies = json.loads((source / "technologies.json").read_text(encoding="utf-8"))
    rows = []
    extended = json.loads((source / "extended-routes.json").read_text(encoding="utf-8"))
    for report in reports:
        for skill in report["skills"]:
            name = skill["name"]
            intents = [k for k, patterns in policy.items() if any(fnmatchcase(name, p) for p in patterns)]
            guarded = {}
            if report["id"] in ("openai", "orchestra"):
                family = "service" if report["id"] == "openai" else "framework"
                technology = (skill["upstream"].split("/")[3] if family == "service"
                              else name.removeprefix("orchestra-"))
                for intent, allowed in technologies[family].items():
                    if technology in allowed and intent not in intents:
                        intents.append(intent)
                        guarded[intent] = technology
            if not intents:
                decision = extended[name]
                if "intent" in decision:
                    intents.append(decision["intent"])
                    guarded[decision["intent"]] = decision["keywords"]
            conditions = {k: extended[name][k] for k in ("domain", "requires") if k in extended.get(name, {})}
            rows.append({"id": name, "description": skill["description"], "intents": intents, **conditions,
                         "technology": guarded, "upstream": skill["upstream"], "sha256": skill["upstream_sha256"]})
        checked(any(r["intents"] and r["id"].startswith(report["id"] + "-") for r in rows),
                f"no automatic specialist in {report['id']}")
    for name in ("SKILL.md", "select_skill.py", "agents/openai.yaml"):
        write_entry(archive, f"{entry}/{name}", (source / entry / name).read_bytes())
    write_entry(archive, f"{entry}/index.json", json_bytes(rows))
    return sum(bool(r["intents"]) for r in rows)


def write_supplements(archive, reports):
    skills = {s["name"]: s for report in reports for s in report["skills"]}
    records = json.loads((ROOT / "full/reference-supplements.json").read_text(encoding="utf-8"))
    for item in records:
        original = skills[item["skill"]]["upstream"]
        ref = item["reference"]
        checked(f"]({ref})" in archive.read(original).decode("utf-8-sig"), f"stale supplement: {ref}")
        location = posixpath.normpath(posixpath.join(posixpath.dirname(original), ref))
        checked(location.startswith("/".join(original.split("/")[:2]) + "/")
                and location not in archive.NameToInfo, f"supplement collision: {location}")
        title = PurePosixPath(ref).stem.replace("-", " ").title()
        content = f"# {title}\n\n{item['guide']}\n\nOriginal CER companion note. [Primary reference]({item['source']}).\n"
        write_entry(archive, location, content.encode("utf-8"))
        item.update(path=location, sha256=sha(content.encode("utf-8")), classification="original supplement")
    write_entry(archive, "reference-supplements.json", json_bytes(records))


def build(output, cache):
    portable = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    identity = portable["name"]
    version = f"{portable['version']}-full.{FULL_REVISION}"
    portable.update(version=version, description="Automatically select engineering and research methods from eleven pinned sources.")
    portable.pop("license", None)
    portable["extensions"]["com.openai"]["interface"]["displayName"] = "Codex Engineering Research Full"
    marketplace = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))
    marketplace["name"] = "codex-engineering-research-full"
    marketplace["interface"]["displayName"] = "Codex Engineering Research Full"
    lock = json.loads((ROOT / "upstream.lock.json").read_text(encoding="utf-8"))
    lock["sources"].append(json.loads((ROOT / "full/ponytail.lock.json").read_text(encoding="utf-8")))
    checked({row["repository"].removeprefix("https://github.com/") for row in lock["sources"]} == SOURCES.keys()
            and len(lock["sources"]) == len(SOURCES), "upstream lock must pin the eleven expected sources")
    target = output / f"{identity}-{version}.zip"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cer-full-", dir=output) as temporary:
        pending = Path(temporary) / target.name
        reports = []
        with zipfile.ZipFile(pending, "w") as archive:
            write_entry(archive, "plugin.json", json_bytes(portable))
            write_entry(archive, ".agents/plugins/marketplace.json", json_bytes(marketplace))
            write_entry(archive, "README.md", (ROOT / "docs/full-plugin.md").read_bytes())
            write_entry(archive, "LICENSE", (ROOT / "LICENSE").read_bytes())
            for entry in lock["sources"]:
                with repository(entry["repository"], entry["revision"], cache) as source:
                    report = snapshot(archive, source, entry)
                reports.append(report)
                print(f"{report['id']}: {report['regular_files']} files, {len(report['skills'])} direct skills", flush=True)
            registry = {"schema_version": 1, "plugin": identity, "version": version,
                        "distribution": "private local use; see per-source license information", "sources": reports}
            eligible = write_selector(archive, reports)
            write_supplements(archive, reports)
            write_entry(archive, "upstream-provenance.json", json_bytes(registry))
            catalog = full_catalog.render(identity, version, reports)
            write_entry(archive, "skill-catalog.html", catalog)
        digest = file_sha256(pending)
        pending.replace(target)
    target.with_suffix(".zip.sha256").write_text(f"{digest}  {target.name}\n", encoding="ascii")
    catalog_path = target.with_suffix(".skill-catalog.html")
    catalog_path.write_bytes(catalog)
    result = {"archive": str(target), "sha256": digest, "version": version, "sources": len(reports),
              "catalog": str(catalog_path), "auto_eligible": eligible, "automatic_entry": "engineering-research",
              "original_files": sum(r["regular_files"] for r in reports),
              "direct_skills": sum(len(r["skills"]) for r in reports),
              "skipped": sum(len(r["skipped"]) for r in reports)}
    target.with_suffix(".provenance.json").write_bytes(json_bytes(result | {"source_inventory": reports}))
    print(json.dumps(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--audit-dir", type=Path, help="existing cache of pinned Git object databases")
    opt = parser.parse_args()
    try:
        build(opt.output.resolve(), opt.audit_dir.resolve() if opt.audit_dir else None)
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"full bundle: {exc}\n")


if __name__ == "__main__":
    main()
