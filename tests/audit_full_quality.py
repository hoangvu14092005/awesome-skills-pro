"""Audit every packaged specialist without running third-party scripts or contacting providers."""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import re
from time import perf_counter_ns

import yaml


def audit(package, output):
    directory = package / "skills/engineering-research"
    spec = importlib.util.spec_from_file_location("installed_selector", directory / "select_skill.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows = json.loads((directory / "index.json").read_bytes())
    records = []
    for row in rows:
        name = row["id"]
        path = package / row["upstream"]
        raw = path.read_bytes()
        origin = re.split(r"(?m)^---[ \t]*\r?$", raw.decode("utf-8-sig"), maxsplit=2)
        adapted = (package / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        _, header, body = re.split(r"(?m)^---[ \t]*\r?$", adapted, maxsplit=2)
        meta = yaml.safe_load(header)
        desc = " ".join(yaml.safe_load(origin[1])["description"].split())[:650]
        assert meta["name"] == name and meta["description"] == row["description"] == desc, name
        assert hashlib.sha256(raw).hexdigest() == row["sha256"], name
        assert origin[2].strip().replace("\r\n", "\n") in body and origin[2].strip(), name
        ranks = []
        start = perf_counter_ns()
        for intent in row["intents"]:
            domain = row.get("technology", {}).get(intent, "")
            query = name.split("-", 1)[1].replace("-", " ") + " " + domain.replace("-", " ")
            result = module.find(rows, "hybrid", intent, query, row.get("requires", []))
            names = [item["id"] for item in result]
            ranks.append(str(names.index(name)+1) if name in names else "miss")
            if row.get("requires"):
                assert name not in [r["id"] for r in module.find(rows, "hybrid", intent, query)], name
        records.append(dict(skill=name, metadata="pass", integrity="pass", body="pass",
                            stages=" ".join(row["intents"]), ranks=" ".join(ranks) or "explicit",
                            lookup_ms=round((perf_counter_ns()-start)/1e6, 2) if ranks else "",
                            upstream_bytes=len(raw), answer_quality="not individually live-tested"))
    with output.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    print(json.dumps({"specialists": len(records), "stage_misses": sum(r["ranks"].count("miss") for r in records)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    audit(args.package, args.output)
