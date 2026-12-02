"""Keyless, bounded discovery leads from three public scholarly/community APIs."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timezone, datetime

from .core import CerError, fail_if

TIMEOUT = 7
LIMIT = 2 * 1024 * 1024
ATOM = "{http://www.w3.org/2005/Atom}"
PROVIDERS = {
    "github": "https://api.github.com/search/issues",
    "crossref": "https://api.crossref.org/works",
    "arxiv": "https://export.arxiv.org/api/query",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(provider, params):
    target = PROVIDERS[provider] + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(target, headers={"User-Agent": "codex-engineering-research",
                                                      "Accept": "application/atom+xml, application/json"})
    with urllib.request.build_opener(NoRedirect).open(request, timeout=TIMEOUT) as response:
        body = response.read(LIMIT + 1)
    fail_if(len(body) > LIMIT, "provider exceeded response size limit")
    return body


def item(provider, url, title, published, detail):
    return {"provider": provider, "url": url, "title": " ".join(title.split())[:350],
            "published_on": published, "discovered_on": datetime.now(timezone.utc).date().isoformat(),
            "role": "community-signal" if provider == "github" else "metadata-lead",
            "detail": detail}


def github(topic, start, end, limit):
    raw = fetch("github", {"q": f"{topic} created:{start}..{end}", "per_page": limit,
                           "sort": "created", "order": "desc"})
    payload = json.loads(raw)
    return [item("github", row["html_url"], row["title"], row["created_at"][:10],
                 {"comments": row["comments"], "is_pull_request": "pull_request" in row})
            for row in payload["items"]], bool(payload.get("incomplete_results"))


def crossref(topic, start, end, limit):
    raw = fetch("crossref", {"query.bibliographic": topic, "rows": limit,
                             "filter": f"from-pub-date:{start},until-pub-date:{end}"})
    rows = []
    for row in json.loads(raw)["message"]["items"]:
        parts = row.get("published", row.get("issued", {})).get("date-parts", [[]])[0]
        day = "-".join([f"{parts[0]:04}", *[f"{v:02}" for v in parts[1:3]]]) if parts else None
        titles = row.get("title", [])
        if titles and row.get("DOI"):
            rows.append(item("crossref", "https://doi.org/" + row["DOI"], titles[0], day,
                             {"type": row.get("type"), "doi": row["DOI"], "date_precision": len(parts)}))
    return rows, False


def arxiv(topic, start, end, limit):
    window = f"[{start:%Y%m%d}0000 TO {end:%Y%m%d}2359]"
    raw = fetch("arxiv", {"search_query": f'all:"{topic}" AND submittedDate:{window}',
                          "max_results": limit, "sortBy": "submittedDate", "sortOrder": "descending"})
    fail_if(bool(re.search(rb"<!\s*(DOCTYPE|ENTITY)", raw, re.IGNORECASE)), "XML declarations not accepted")
    root = ET.fromstring(raw)
    rows = []
    for row in root.findall(f"{ATOM}entry"):
        url = row.findtext(f"{ATOM}id", "")
        if "/api/errors" in url:
            raise CerError("arXiv rejected the discovery query")
        rows.append(item("arxiv", url, row.findtext(f"{ATOM}title", ""),
                         row.findtext(f"{ATOM}published", "")[:10], {"type": "preprint"}))
    return rows, False


def discover(topic, start_text, end_text, providers, limit):
    start = date.fromisoformat(start_text)
    end = date.fromisoformat(end_text)
    fail_if(start > end, "invalid date window")
    fail_if(not topic.strip() or len(topic) > 250 or '"' in topic or any(ord(c) < 32 for c in topic),
            "supply a plain query of 1–250 characters without quotation marks")
    providers = tuple(dict.fromkeys(providers))
    fail_if(not providers or set(providers) - PROVIDERS.keys() or not 1 <= limit <= 20,
            "choose supported providers and a limit from 1 to 20")
    adapters = {"github": github, "crossref": crossref, "arxiv": arxiv}
    rows = []
    coverage = []
    seen = set()
    for provider in providers:
        try:
            found, incomplete = adapters[provider](topic, start, end, limit)
            added = 0
            for row in found:
                url = urllib.parse.urlsplit(row["url"])
                if url.scheme != "https" or not url.hostname or url.username or row["url"] in seen:
                    continue
                stamp = row["published_on"]
                if stamp and len(stamp) == 10 and not start <= date.fromisoformat(stamp) <= end:
                    continue
                seen.add(row["url"])
                rows.append(row)
                added += 1
            coverage.append({"provider": provider, "status": "degraded" if incomplete else "pass",
                             "leads": added, "detail": "one capped page; subject to indexing and date precision"})
        except urllib.error.HTTPError as exc:
            coverage.append({"provider": provider, "status": "blocked",
                             "detail": f"HTTP {exc.code}; retry within provider limits"})
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, TypeError, AttributeError, KeyError,
                IndexError, ET.ParseError) as exc:
            coverage.append({"provider": provider, "status": "blocked", "detail": type(exc).__name__})
    return {"question_query": topic, "inclusive_window": [start.isoformat(), end.isoformat()],
            "provider_coverage": coverage, "leads": rows,
            "limits": "Bounded metadata search. Open source pages before citing technical claims."}
