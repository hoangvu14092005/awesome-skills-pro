"""Coordinator-owned Markdown state, evidence gates and recovery."""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import time
import uuid
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from .core import (ID, ROOT, CerError, contained, contract, digest, dump, fail_if,
                   indexed, load, parse_json, write_atomic)
from .registry import next_stage, stage_for

PLAN = "task_plan.md"
ARTIFACTS = (PLAN, "findings.md", "progress.md")
CURRENT = 2


def workspace_path(workspace):
    root = Path(workspace).resolve(strict=True)
    fail_if(not root.is_dir() or root.is_relative_to(ROOT), "use a target workspace outside the plugin")
    return root


def workspace_id(root):
    return digest(os.path.normcase(str(root)).encode())


def task_dir(root, task_id):
    fail_if(not ID.fullmatch(task_id), "invalid task ID")
    return contained(root, f".cer/tasks/{task_id}")


def revision(root):
    if not shutil.which("git"):
        return None
    result = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "HEAD"],
                            capture_output=True, text=True, timeout=10, check=False)
    return result.stdout.strip() if result.returncode == 0 else None


@contextmanager
def task_lock(directory):
    path = contained(directory, ".lock")
    with path.open("a+b", buffering=0) as file:
        if not file.tell():
            file.write(b"\0")
        deadline = time.monotonic() + 5
        while True:
            file.seek(0)
            try:
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as exc:
                if time.monotonic() >= deadline:
                    raise CerError("task lock busy; retry after the coordinator finishes") from exc
                time.sleep(0.05)
        try:
            yield
        finally:
            file.seek(0)
            if os.name == "nt":
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(file.fileno(), fcntl.LOCK_UN)


def serialize(plan, markdown):
    return f"---\n{dump(plan)}---\n{markdown}"


def parse(path):
    raw = path.read_text(encoding="utf-8")
    fail_if(not raw.startswith("---\n"), "expected JSON frontmatter in task_plan.md")
    front, sep, markdown = raw[4:].partition("\n---\n")
    fail_if(not sep, "task plan is missing closing frontmatter delimiter")
    plan = parse_json(front)
    fail_if(not isinstance(plan, dict), "task frontmatter must be a JSON object")
    version = plan.get("schema_version")
    fail_if(type(version) is not int or version not in (1, CURRENT), f"unsupported task schema {version!r}")
    contract(f"task-v{version}", plan)
    return plan, markdown


def checked_task(root, task_id, directory, legacy=False):
    plan, markdown = parse(contained(directory, PLAN))
    fail_if(plan["schema_version"] != CURRENT and not legacy, "run 'state migrate' before modifying this task")
    fail_if(plan["task_id"] != task_id or plan["workspace_id"] != workspace_id(root),
            "task is bound to another workspace or task ID")
    stage_for(plan["mode"], plan["stage"])
    indexed(plan["acceptance_criteria"])
    indexed(plan["evidence"])
    for name in ARTIFACTS[1:]:
        fail_if(not contained(directory, name).is_file(), f"missing task artifact {name}")
    return plan, markdown


def authorize(plan, session, generation=None):
    fail_if(plan["session_id"] != session, "coordinator session mismatch; explicitly transfer the task")
    if generation is not None:
        fail_if(plan["generation"] != generation, "stale task generation; reload the plan")


def create(workspace, task_id, mode, goal, constraints, criteria, session, next_action):
    root = workspace_path(workspace)
    directory = task_dir(root, task_id)
    directory.mkdir(parents=True, exist_ok=True)
    with task_lock(directory):
        path = contained(directory, PLAN)
        fail_if(path.exists(), "task already exists; resume it with the same task ID")
        plan = {
            "schema_version": CURRENT, "task_id": task_id, "mode": mode, "goal": goal,
            "constraints": constraints, "acceptance_criteria": criteria,
            "stage": stage_for(mode)["id"], "owner": "coordinator", "inputs": [],
            "outputs": [], "evidence": [], "blockers": [], "next_action": next_action,
            "workspace_id": workspace_id(root), "session_id": session or uuid.uuid4().hex,
            "generation": 0, "revision": revision(root),
        }
        contract("task-v2", plan)
        indexed(plan["acceptance_criteria"])
        for name in ARTIFACTS[1:]:
            note = contained(directory, name)
            if not note.exists():
                write_atomic(note, (ROOT / "templates" / name).read_text(encoding="utf-8"))
            fail_if(not note.is_file(), f"invalid task artifact {name}")
        write_atomic(path, serialize(plan, (ROOT / "templates" / PLAN).read_text(encoding="utf-8")))
        return plan


def relative_artifact(root, task_id, name):
    path = contained(root, name)
    own = task_dir(root, task_id)
    data_root = root / ".cer"
    fail_if(path.is_relative_to(data_root) and not path.is_relative_to(own),
            "task cannot refer to another task's private state")
    fail_if(path.is_relative_to(own) and (path.name in (*ARTIFACTS, ".lock")
            or path.name.startswith("task_plan.v")), "use a separate output file for evidence")
    return path


def file_digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def drift(root, plan):
    changed = []
    for artifact in [*plan["inputs"], *plan["outputs"]]:
        path = relative_artifact(root, plan["task_id"], artifact["path"])
        if not path.is_file() or file_digest(path) != artifact["sha256"]:
            changed.append(artifact["path"])
    return {"revision_changed": plan["revision"] != revision(root),
            "artifact_changes": sorted(set(changed))}


def validate_claims(rows):
    claims = indexed(rows)
    for claim in claims.values():
        accessed = date.fromisoformat(claim["accessed_on"])
        if claim["published_on"] is not None:
            fail_if(date.fromisoformat(claim["published_on"]) > accessed,
                    f"{claim['id']}: publication date follows access date")
        if claim["kind"] == "fact" and claim["confidence"] == "high":
            fail_if(not claim["primary"], f"{claim['id']}: high-confidence facts require a primary source")
    return claims


def verify_output(root, plan, kind, path):
    if kind == "claim_ledger":
        validate_claims(contract("claims", load(path))["claims"])
    elif kind == "research_handoff":
        handoff = contract("research-handoff", load(path))
        claims = validate_claims(handoff["claims"])
        selected = set(handoff["decision_claim_ids"])
        fail_if(selected - claims.keys(), "handoff refers to missing claim IDs")
        ledgers = [entry for entry in plan["outputs"] if entry["kind"] == "claim_ledger"]
        fail_if(len(ledgers) != 1, "research handoff requires one canonical claim ledger")
        ledger_path = relative_artifact(root, plan["task_id"], ledgers[0]["path"])
        canonical = validate_claims(contract("claims", load(ledger_path))["claims"])
        fail_if(any(claim != canonical.get(key) for key, claim in claims.items()),
                "handoff claims must match the canonical claim ledger")
        fail_if(not any(claims[key]["primary"] and claims[key]["kind"] != "hypothesis" for key in selected),
                "design decision needs primary evidence")
        fail_if(indexed(handoff["acceptance_criteria"]) != indexed(plan["acceptance_criteria"]),
                "record selected acceptance criteria in the task plan before handoff")
        fail_if(handoff["task_id"] != plan["task_id"], "handoff task mismatch")
    elif kind == "engineering_handoff":
        handoff = contract("engineering-handoff", load(path))
        tests = indexed(handoff["tests"])
        state_evidence = indexed(plan["evidence"])
        required = set(indexed(plan["acceptance_criteria"]))
        known_paths = {entry["path"] for entry in plan["outputs"]
                       if entry["kind"] in ("diff", "experiment_report")}
        fail_if(handoff["task_id"] != plan["task_id"], "handoff task mismatch")
        fail_if(any(row != state_evidence.get(key) or row["kind"] not in ("command", "experiment")
                    for key, row in tests.items()), "test receipt does not match recorded execution evidence")
        fail_if({change["requirement_id"] for change in handoff["changes"]} - required,
                "handoff contains an unknown requirement")
        covered = set()
        for change in handoff["changes"]:
            fail_if(change["artifact"] not in known_paths or set(change["test_evidence_ids"]) - tests.keys(),
                    "change needs a recorded diff or experiment report and test IDs")
            if any(tests[key]["status"] == "pass" for key in change["test_evidence_ids"]):
                covered.add(change["requirement_id"])
        missing = required - covered
        unverified = set(handoff["unverified"])
        unknown = unverified - required
        fail_if(unknown, f"handoff contains unknown unverified requirements: {sorted(unknown)}")
        uncovered = missing - unverified
        fail_if(uncovered, f"missing passing test or explicit gap for {sorted(uncovered)}")


def read(workspace, task_id, check=False, session=None):
    root = workspace_path(workspace)
    directory = task_dir(root, task_id)
    plan, _ = checked_task(root, task_id, directory)
    if session:
        authorize(plan, session)
    if check:
        changes = drift(root, plan)
        fail_if(any(changes.values()), f"checkpoint drift: {changes}")
    return plan


def mutate(workspace, task_id, session, generation, opts):
    root = workspace_path(workspace)
    directory = task_dir(root, task_id)
    with task_lock(directory):
        plan, markdown = checked_task(root, task_id, directory)
        authorize(plan, session, generation)
        fail_if(plan["stage"] == "complete" and not opts.transfer, "task already complete")
        if opts.criteria is not None:
            fail_if(plan["stage"] not in ("requirements", "question", "decision"),
                    "acceptance criteria can change only while scoping or deciding")
            plan["acceptance_criteria"] = opts.criteria
        if opts.blockers is not None:
            plan["blockers"] = opts.blockers
        for evidence in opts.evidence:
            plan["evidence"].append(evidence)
        if opts.criteria is not None or opts.evidence:
            contract("task-v2", plan)
        if opts.criteria is not None:
            indexed(plan["acceptance_criteria"])
        indexed(plan["evidence"])
        for collection in ("inputs", "outputs"):
            for kind, name in getattr(opts, collection):
                path = relative_artifact(root, task_id, name)
                fail_if(not path.is_file() or path.stat().st_size == 0, f"missing or empty artifact: {name}")
                if collection == "outputs":
                    verify_output(root, plan, kind, path)
                artifact = {"kind": kind, "path": name, "sha256": file_digest(path)}
                plan[collection] = [row for row in plan[collection]
                                    if (row["kind"], row["path"]) != (kind, name)] + [artifact]
        if opts.next_action is not None:
            plan["next_action"] = opts.next_action
        if opts.refresh_revision:
            fail_if(drift(root, plan)["artifact_changes"], "revalidate changed artifacts before checkpointing")
            plan["revision"] = revision(root)
        if opts.advance or opts.transfer:
            changes = drift(root, plan)
            fail_if(any(changes.values()), f"checkpoint drift: {changes}")
        if opts.advance:
            gate = stage_for(plan["mode"], plan["stage"])
            expected = set(gate["outputs"])
            present = {row["kind"] for row in plan["outputs"]}
            if gate.get("all_outputs"):
                fail_if(expected - present, f"stage requires all exit artifacts: {sorted(expected)}")
            else:
                fail_if(not (expected & present), f"stage requires an exit artifact of kind {sorted(expected)}")
            for row in plan["outputs"]:
                path = relative_artifact(root, task_id, row["path"])
                verify_output(root, plan, row["kind"], path)
            acceptable = {"command", "experiment"} if plan["stage"] == "verification" else {
                "command", "experiment", "inspection", "source"}
            fail_if(not any(row["kind"] in acceptable and row["status"] == "pass" for row in opts.evidence),
                    "stage requires new passing evidence of an applicable kind")
            fail_if(plan["blockers"], "resolve recorded blockers before advancing a stage")
            plan["stage"] = next_stage(plan["mode"], plan["stage"])
        if opts.transfer:
            plan["session_id"] = opts.transfer
        plan["generation"] += 1
        contract("task-v2", plan)
        write_atomic(contained(directory, PLAN), serialize(plan, markdown))
        return plan


def migrate(workspace, task_id, session):
    root = workspace_path(workspace)
    directory = task_dir(root, task_id)
    with task_lock(directory):
        plan, markdown = checked_task(root, task_id, directory, legacy=True)
        authorize(plan, session)
        if plan["schema_version"] == CURRENT:
            return plan
        path = contained(directory, PLAN)
        backup = contained(directory, "task_plan.v1.md.bak")
        original = path.read_text(encoding="utf-8")
        if backup.exists():
            fail_if(backup.read_text(encoding="utf-8") != original, "existing backup does not match the legacy plan")
        else:
            write_atomic(backup, original)
        updated = dict(plan, schema_version=CURRENT, generation=0)
        contract("task-v2", updated)
        write_atomic(path, serialize(updated, markdown))
        return updated


def context(workspace, task_id, session):
    plan = read(workspace, task_id, check=True, session=session)
    keys = ("task_id", "mode", "goal", "stage", "acceptance_criteria", "blockers",
            "next_action", "generation", "revision")
    handoff_kind = None
    if plan["mode"] == "RESEARCH-TO-ENGINEERING" and plan["stage"] in ("implementation", "verification"):
        handoff_kind = "research_handoff"
    elif plan["mode"] != "RESEARCH" and plan["stage"] == "review":
        handoff_kind = "engineering_handoff"
    handoff = next(({"kind": row["kind"], "path": row["path"]} for row in reversed(plan["outputs"])
                    if row["kind"] == handoff_kind), None)
    return {**{key: plan[key] for key in keys}, "recent_evidence": plan["evidence"][-5:],
            "handoff_artifact": handoff,
            "task_documents": [f".cer/tasks/{task_id}/{name}" for name in ARTIFACTS]}
