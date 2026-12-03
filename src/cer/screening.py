"""Reconcile explicit title/full-text reviews for a supplied bibliography."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from urllib.parse import unquote, urlsplit, urlunsplit

from .core import ID, fail_if, indexed, parse_json

DOI = re.compile(r"10\.\d{4,}/\S+", re.I)
ARXIV = re.compile(r"(?P<id>\d{4}\.\d{4,5}|[a-z][a-z.\-]+/\d{7})(?:v\d+)?", re.I)
STAGES = ("title", "full-text")
DECISIONS = ("include", "exclude")


def load_rows(path):
    maximum = 32 * 1024 * 1024
    with path.open("rb") as stream:
        raw = stream.read(maximum + 1)
    fail_if(len(raw) > maximum, "screening input exceeds the 32 MiB limit")
    return parse_json(raw.decode("utf-8"))


def validated_list(rows, name, limit):
    fail_if(not isinstance(rows, list) or len(rows) > limit or any(type(row) is not dict for row in rows),
            f"{name} must be a JSON object array with at most {limit} entries")


def doi_id(text):
    if text is None or text == "":
        return None
    fail_if(not isinstance(text, str), "invalid DOI")
    value = re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "", text.strip(), flags=re.I)
    value = unquote(value).casefold()
    fail_if(not DOI.fullmatch(value), "invalid DOI")
    return value


def source_keys(row):
    identifier, title, url = row.get("id"), row.get("title"), row.get("url")
    fail_if(not isinstance(identifier, str) or not ID.fullmatch(identifier), "invalid study ID")
    fail_if(not isinstance(title, str) or not title.strip() or len(title) > 1000, "invalid study title")
    fail_if(not isinstance(url, str) or len(url) > 2048 or any(c.isspace() for c in url), "invalid study URL")
    parts = urlsplit(url)
    fail_if(parts.scheme not in ("https", "http") or not parts.hostname
            or parts.username is not None or parts.password is not None,
            "study URL must be a public HTTP or HTTPS locator")
    key = urlunsplit((parts.scheme, parts.netloc.casefold(), parts.path or "/", parts.query, ""))
    keys = [("url", key)]
    doi = doi_id(row.get("doi"))
    if parts.hostname.lower() in ("doi.org", "dx.doi.org"):
        from_url = doi_id(parts.path.lstrip("/"))
        fail_if(doi and doi != from_url, f"conflicting DOI for {identifier}")
        doi = from_url
    if doi:
        keys.append(("doi", doi))
    if parts.hostname.lower() in ("arxiv.org", "www.arxiv.org", "export.arxiv.org"):
        match = re.fullmatch(r"/(?:pdf|abs)/(.+?)(?:\.pdf)?/?", parts.path)
        arxiv = ARXIV.fullmatch(match[1]) if match else None
        if arxiv:
            keys.append(("arxiv", arxiv["id"].casefold()))
    return keys


def deduplicate(rows):
    by_id = indexed(rows)
    order = {key: number for number, key in enumerate(by_id)}
    parent = {key: key for key in by_id}

    def first(key):
        trail = []
        while parent[key] != key:
            trail.append(key)
            key = parent[key]
        for member in trail:
            parent[member] = key
        return key

    seen = {}
    identifiers = {}
    for key, row in by_id.items():
        keys = source_keys(row)
        identifiers[key] = {value for kind, value in keys if kind == "doi"}
        for identity in keys:
            matched = seen.setdefault(identity, key)
            pair = sorted((first(key), first(matched)), key=order.__getitem__)
            parent[pair[1]] = pair[0]
    groups = defaultdict(set)
    for key, values in identifiers.items():
        groups[first(key)].update(values)
    fail_if(any(len(values) > 1 for values in groups.values()),
            "duplicate candidates carry conflicting DOIs; resolve metadata before screening")
    return by_id, {key: first(key) for key in by_id if first(key) != key}


def normalized_reviews(rows, sources, duplicate_map):
    picked = defaultdict(dict)
    for row in rows:
        key = row.get("study_id")
        reviewer = row.get("reviewer")
        stage = row.get("stage")
        choice = row.get("decision")
        adjudication = row.get("adjudication", False)
        reason = row.get("reason", "")
        fail_if(not isinstance(key, str) or key not in sources, "unknown study ID in review")
        fail_if(key in duplicate_map, f"record reviews against the canonical study {duplicate_map.get(key)}")
        fail_if(not isinstance(reviewer, str) or not ID.fullmatch(reviewer), "invalid reviewer ID")
        fail_if(stage not in STAGES or choice not in DECISIONS or not isinstance(adjudication, bool),
                "invalid stage, decision or adjudication flag")
        fail_if(not isinstance(reason, str) or len(reason) > 1000, "invalid screening reason")
        fail_if(choice == "exclude" and not reason.strip(), "exclusion reason is required")
        fail_if(adjudication and not reason.strip(), "adjudication reason is required")
        group = picked[key, stage]
        fail_if(reviewer in group, f"duplicate reviewer {reviewer} for {key} at {stage}")
        group[reviewer] = row
    return picked


def resolve(study, stage, group, reviews):
    ordinary = [row for row in group.values() if not row.get("adjudication")]
    adjudicated = [row for row in group.values() if row.get("adjudication")]
    conflict = len({row["decision"] for row in ordinary}) > 1
    ready = len(ordinary) >= reviews
    fail_if(len(adjudicated) > 1 or (adjudicated and not (conflict and ready)),
            f"adjudication for {study} at {stage} requires one adjudicator and complete conflicting reviews")
    if adjudicated:
        return adjudicated[0]["decision"], False, [adjudicated[0]["reason"]]
    if ready and not conflict:
        return ordinary[0]["decision"], False, sorted({row["reason"] for row in ordinary
                                                       if row.get("reason", "").strip()})
    return None, conflict and ready, []


def screen(studies, decisions, reviews):
    validated_list(studies, "corpus", 20000)
    validated_list(decisions, "decisions", 100000)
    fail_if(reviews not in (1, 2), "expected one or two independent reviews")
    fail_if(any("id" not in row or not isinstance(row["id"], str) for row in studies), "study IDs are required")
    ordered, duplicate_map = deduplicate(studies)
    reviews_by_case = normalized_reviews(decisions, ordered, duplicate_map)
    counts = {"identified": len(studies), "duplicates": len(duplicate_map),
              "screened_unique": len(studies) - len(duplicate_map), "title_excluded": 0,
              "title_pending": 0, "full_text_eligible": 0, "full_text_pending": 0,
              "full_text_excluded": 0, "included": 0}
    conflicts = []
    included = []
    dispositions = {}
    exclusions = {stage: Counter() for stage in STAGES}
    for key, study in ordered.items():
        if key in duplicate_map:
            continue
        for stage in STAGES:
            group = reviews_by_case.get((key, stage), {})
            decision, conflict, reasons = resolve(key, stage, group, reviews)
            if conflict:
                conflicts.append({"study_id": key, "stage": stage})
            if decision != "include":
                if stage == "title":
                    fail_if((key, "full-text") in reviews_by_case,
                            f"full-text review for {key} requires title inclusion")
                label = f"{stage.replace('-', '_')}_{'excluded' if decision == 'exclude' else 'pending'}"
                counts[label] += 1
                dispositions[key] = {"status": label, "reasons": reasons}
                if decision == "exclude":
                    reason_key = " | ".join(reasons)
                    exclusions[stage][reason_key] += 1
                break
            if stage == "title":
                counts["full_text_eligible"] += 1
        else:
            counts["included"] += 1
            dispositions[key] = {"status": "included", "reasons": []}
            included.append(study)
    return {"schema_version": 1, "reviews_required": reviews, "counts": counts, "duplicates": duplicate_map,
            "conflicts": conflicts, "dispositions": dispositions, "exclusion_reasons": exclusions,
            "included": included, "limits": "Decisions are supplied by reviewers. Identity matching is exact; "
            "study quality, source availability and completeness require independent assessment."}
