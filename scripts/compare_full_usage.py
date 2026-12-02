"""Compare matched Codex trials using model usage and successful/failed shell events."""
import argparse
import json
from pathlib import Path


def measure(directory, case):
    result = json.loads((directory / f"{case}.json").read_bytes())
    if result["status"] != "pass" or not result["usage"]:
        raise ValueError(f"{directory}/{case}: incomplete trial")
    events = (directory / f"{case}.jsonl").read_text(encoding="utf-8").splitlines()
    commands = []
    for line in events:
        event = json.loads(line)
        item = event.get("item", {})
        if event["type"] == "item.completed" and item.get("type") == "command_execution":
            commands.append(item)
    usage = result["usage"]
    return result, {
        "input": usage["input_tokens"], "uncached_input": usage["input_tokens"] - usage["cached_input_tokens"],
        "output": usage["output_tokens"], "shell_calls": len(commands),
        "shell_output_chars": sum(len(item.get("aggregated_output", "")) for item in commands),
        "seconds": result["elapsed_seconds"],
    }


def compare(before, after):
    comparisons = {}
    for case in ("engineering", "research", "hybrid"):
        old, a = measure(before, case)
        new, b = measure(after, case)
        if any(old[key] != new[key] for key in ("prompt", "version", "source")):
            raise ValueError(f"{case}: different prompt, CLI or source")
        comparisons[case] = {"before": a, "after": b, "delta": {k: round(b[k]-a[k], 2) for k in a}}
    return comparisons


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.before, args.after), indent=2))
