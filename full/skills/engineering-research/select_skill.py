"""Offline, bounded retrieval. Selection reads instructions and never executes them."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from unicodedata import normalize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODES = {
    "engineering": {"minimize", "change-review", "repo-audit", "debt", "design", "diagnose", "implement", "review", "map", "plan", "evaluate"},
    "research": {"evidence", "literature", "recent", "evaluate", "plan"},
}
MODES["hybrid"] = MODES["engineering"] | MODES["research"]
DEFAULT = {
    "minimize": "ponytail-ponytail", "change-review": "ponytail-review",
    "repo-audit": "ponytail-audit", "debt": "ponytail-debt",
    "design": "matt-domain-modeling", "diagnose": "superpowers-systematic-debugging",
    "implement": "superpowers-test-driven-development", "review": "addy-code-review-and-quality",
    "map": "graphify-graphify", "plan": "planning-planning-with-files",
    "evidence": "matt-research", "literature": "ars-academic-research-suite",
    "recent": "last30days-last30days", "evaluate": "ecc-eval-harness",
}


STOP_WORDS = {"the", "and", "for", "use", "with", "skill", "using", "when", "from", "this", "to", "of"}
LANGUAGE_NAMES = {"c++": "cpp", "c#": "csharp"}
LANGUAGE_TOKEN = re.compile(r"(?<!\w)c(?:\+\+|#)(?=$|[\W\d])")


def words(text):
    folded = normalize("NFC", text.casefold())
    normalized = LANGUAGE_TOKEN.sub(lambda match: LANGUAGE_NAMES[match[0]] + " ", folded)
    return [word for word in re.findall(r"[^\W_]+", normalized) if word not in STOP_WORDS]


def terms(text):
    return set(words(text))


def find(rows, mode, intent, query, allowed=()):
    if intent not in MODES[mode]:
        raise ValueError(f"{intent} is unavailable for {mode}")
    default = DEFAULT[intent]
    query_words = words(query)
    tokens = set(query_words)

    def restricted(row):
        return row.get("requires") or row.get("domain") or row.get("technology", {}).get(intent)

    if not tokens:
        fallback = next((row for row in rows if row["id"] == default and intent in row["intents"]
                         and not restricted(row)), None)
        if fallback is None:
            raise ValueError(f"missing unrestricted fallback for {intent}")
        return [{"id": default, "purpose": fallback["description"][:240]}]

    scopes = set(allowed)

    def in_scope(row):
        if row["id"] == default and restricted(row):
            return False
        if not set(row.get("domain", ())) <= tokens or not set(row.get("requires", ())) <= scopes:
            return False
        guard = row.get("technology", {}).get(intent)
        keywords = terms(guard or "") - {"build", "apps", "developer", "kit", "data", "and", "ai"}
        return intent in row["intents"] and (not guard or bool(keywords & tokens))

    eligible = [r for r in rows if in_scope(r)]
    documents = [(r, terms(r["id"]), terms(r["description"])) for r in eligible]
    frequency = Counter(t for _, name, desc in documents for t in name | desc)
    results = []
    for row, name, desc in documents:
        matches = tokens & (name | desc)
        score = sum((3 if t in name else 1) * math.log1p(len(eligible) / frequency[t])
                    for t in sorted(matches))
        if matches or row["id"] == default:
            results.append((score, row))
    query_phrase = " " + " ".join(query_words) + " "
    literal_ids = set(re.findall(r"(?<![\w-])[a-z0-9]+(?:-[a-z0-9]+)+(?![\w-])",
                                 normalize("NFC", query.casefold())))

    def rank(pair):
        score, row = pair
        slug = words(row["id"].split("-", 1)[-1])
        named = len(slug) > 1 and (" " + " ".join(slug) + " ") in query_phrase
        return (row["id"] not in literal_ids, set(slug) != tokens, not named, -score, row["id"])

    results.sort(key=rank)
    if not any(r["id"] == default for r in eligible):
        raise ValueError(f"missing fallback for {intent}")
    best = [r for _, r in results if r["id"] != default][:2]
    choices = [r for _, r in results if r in best or r["id"] == default]
    return [{"id": r["id"], "purpose": r["description"][:240]} for r in choices]


def read(rows, identifier, compact=False, allowed=()):
    row = next((r for r in rows if r["id"] == identifier and r["intents"]), None)
    if row is None:
        raise ValueError("unknown or ineligible automatic specialist")
    if not set(row.get("requires", ())) <= set(allowed):
        raise ValueError("missing task authorization for this method")
    path = (ROOT / row["upstream"]).resolve(strict=True)
    path.relative_to((ROOT / "upstreams").resolve())
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != row["sha256"]:
        raise ValueError("installed specialist checksum mismatch")
    cards = {
        "ponytail-ponytail": "Trace the affected caller and contract. Check for an existing feature, native primitive or library already in use. Choose the smallest complete change and test its risky branch. Preserve accessibility, validation and error handling.",
        "ponytail-review": "Read the changed code plus its callers. Trace one failure path; check data integrity, real load and test coverage. Rank concrete findings by impact with file, failure and fix. Report verified scope.",
        "ponytail-audit": "Map entry points, dependencies and critical data flows. Sample risky paths for correctness and operating cost. Rank reproducible findings with evidence and the smallest corrective change. Keep this inspection read-only.",
        "ponytail-debt": "Search tracked source for shortcut: and legacy ponytail: annotations. Inspect enclosing code, exclude generated or example matches, group real deferrals with location, consequence and removal condition. Report an empty ledger when no verified matches remain.",
        "superpowers-test-driven-development": "Write a regression test for the observable requirement. Run it and observe the intended failure. Make the smallest correct change, rerun, then refactor with tests green.",
        "matt-research": "Investigate the question against the primary source that owns each claim. Capture findings, citation, access date and limits in one Markdown artifact. For supplied sources read only the relevant section.",
        "addy-source-driven-development": "Verify the version-specific API contract against the official source. Cite the relevant section, document the design choice, and turn rejected alternatives or boundary cases into executable criteria.",
        "superpowers-systematic-debugging": "Reproduce the failure, localize its cause, test one hypothesis, then fix and verify against the original failure and nearby cases.",
    }
    if compact and identifier in cards:
        return f"Specialist: {identifier}\n{cards[identifier]}"
    return f"Specialist: {identifier}\nResources: {path.parent}\n\n{data.decode('utf-8-sig')}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("find")
    search.add_argument("mode", choices=MODES)
    search.add_argument("intent", choices=DEFAULT)
    search.add_argument("query", nargs="?", default="")
    search.add_argument("--apply", action="store_true", help="load the best ranked method in this call")
    reader = commands.add_parser("read")
    reader.add_argument("id")
    for cmd in (search, reader):
        cmd.add_argument("--allow", action="append", default=[], choices=("public-query", "private-read",
                         "external-write", "external-delete", "external-share", "billing-operation", "system-change"))
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        rows = json.loads((HERE / "index.json").read_text(encoding="utf-8"))
        if args.command == "read":
            print(read(rows, args.id, allowed=args.allow))
        else:
            choices = find(rows, args.mode, args.intent, args.query, args.allow)
            if args.apply:
                print(read(rows, choices[0]["id"], compact=True, allowed=args.allow))
            else:
                print(json.dumps(choices, ensure_ascii=False))
    except (OSError, KeyError, ValueError) as exc:
        parser.exit(2, f"specialist lookup: {exc}\n")


if __name__ == "__main__":
    main()
