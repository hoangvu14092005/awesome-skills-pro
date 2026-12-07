"""Exercise domain, scope and rank against an independently extracted Full package."""
import argparse
from importlib import util
import json
from pathlib import Path


def check_route(selector, rows, row, intent):
    method = row["id"]
    domain = row["domain"]
    scopes = row["requires"]

    def shortlist(terms, allowed):
        return [item["id"] for item in selector.find(rows, "hybrid", intent, " ".join(terms), allowed)]

    ranked = shortlist(domain, scopes)
    if ranked[:1] != [method]:
        raise AssertionError(f"{method} ({intent}): expected first, got {ranked}")
    for term in domain:
        if method in shortlist([item for item in domain if item != term], scopes):
            raise AssertionError(f"{method} ({intent}): selected without domain term {term}")
    for scope in scopes:
        if method in shortlist(domain, [item for item in scopes if item != scope]):
            raise AssertionError(f"{method} ({intent}): selected without scope {scope}")
    return {"id": method, "intent": intent, "rank": 1, "required": scopes}


def check(package):
    directory = package / "skills/engineering-research"
    spec = util.spec_from_file_location("installed_selector", directory / "select_skill.py")
    selector = util.module_from_spec(spec)
    spec.loader.exec_module(selector)
    rows = json.loads((directory / "index.json").read_bytes())
    records = [check_route(selector, rows, row, intent)
               for row in rows if "domain" in row for intent in row["intents"]]
    kotlin = selector.find(rows, "engineering", "implement", "Kotlin patterns")[0]["id"]
    assert kotlin == "ecc-kotlin-patterns"
    return {"kotlin": kotlin, "records": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.package), indent=2))
