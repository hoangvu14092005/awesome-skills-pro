"""Resolve registry declarations after Codex chooses the semantic route."""
from .core import ROOT, CerError, fail_if, indexed, load


def registry():
    return load(ROOT / "capabilities.json")


def stage_for(mode, stage=None, data=None):
    stages = (data or registry())["stages"]
    fail_if(mode not in stages, f"unknown mode: {mode}")
    entries = stages[mode]
    if stage is None:
        return entries[0]
    for entry in entries:
        if entry["id"] == stage:
            return entry
    raise CerError(f"unknown stage {stage!r} for {mode}")


def next_stage(mode, stage):
    data = registry()
    current = stage_for(mode, stage, data)
    entries = data["stages"][mode]
    index = entries.index(current) + 1
    fail_if(index >= len(entries), "task already complete")
    return entries[index]["id"]


def route(mode=None, stage=None, selected=(), short=False):
    selected = tuple(selected)
    data = registry()
    caps = indexed(data["capabilities"])
    fail_if(short and (mode is not None or stage is not None), "short route cannot carry a durable stage")
    gate = data["short"] if short else stage_for(mode, stage, data)
    required = gate["required"]
    allowed = set(required) | set(gate["optional"])
    rejected = set(selected) - allowed
    fail_if(rejected, f"capability is not allowed for this stage: {sorted(rejected)}")
    choice = set(gate.get("choose_any", []))
    fail_if(choice and not choice.intersection(selected), f"select at least one of {sorted(choice)}")
    exit_field = "exit_outputs_all" if gate.get("all_outputs") else "exit_outputs_any_of"
    names = list(dict.fromkeys([*required, *selected]))
    return {"stage": gate["id"], "owner": gate["owner"], exit_field: gate["outputs"],
            "modules": [caps[name] for name in names]}
