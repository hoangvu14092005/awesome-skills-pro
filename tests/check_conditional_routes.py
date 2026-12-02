"""Exercise domain, scope and rank against an independently extracted Full package."""
import argparse
from importlib import util
import json
from pathlib import Path


def check(package):
    directory = package / "skills/engineering-research"
    spec = util.spec_from_file_location("installed_selector", directory / "select_skill.py")
    selector = util.module_from_spec(spec)
    spec.loader.exec_module(selector)
    rows = json.loads((directory / "index.json").read_bytes())
    records = []
    for row in rows:
        if "domain" not in row:
            continue
        intent = row["intents"][0]
        query = " ".join(row["domain"])
        def shortlist(text, scopes):
            return [r["id"] for r in selector.find(rows, "hybrid", intent, text, scopes)]
        ranked = shortlist(query, row["requires"])
        missing = [scope for scope in row["requires"] if row["id"] in
                   shortlist(query, [p for p in row["requires"] if p != scope])]
        assert not missing and row["id"] not in shortlist("", row["requires"]), row["id"]
        records.append({"id": row["id"], "rank": ranked.index(row["id"])+1 if row["id"] in ranked else None,
                        "required": row["requires"]})
    kotlin = selector.find(rows, "engineering", "implement", "Kotlin patterns")[0]["id"]
    assert kotlin == "ecc-kotlin-patterns"
    return {"kotlin": kotlin, "records": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.package), indent=2))
