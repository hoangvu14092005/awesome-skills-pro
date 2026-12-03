import json
import unittest
from io import BytesIO
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit
from unittest import mock

from support import ROOT
from cer.research import discover


class ProviderDiscoveryTests(unittest.TestCase):
    def discover(self, providers, limit=4, start="2025-01-01", end="2025-01-31"):
        return discover("citation retrieval + evaluation", start, end, providers, limit)

    def test_arxiv_promotes_documented_http_abstract_ids(self):
        feed = b"""<feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>http://arxiv.org/abs/2501.00001v2</id>
            <title>A study about   citation retrieval</title>
            <published>2025-01-11T00:00:00Z</published>
          </entry>
          <entry>
            <id>http://other.example/abs/2501.00002</id>
            <title>Unexpected external URL</title>
            <published>2025-01-12T00:00:00Z</published>
          </entry>
        </feed>"""
        with mock.patch("cer.research.fetch", return_value=feed):
            report = self.discover(["arxiv"])

        self.assertEqual([lead["url"] for lead in report["leads"]],
                         ["https://arxiv.org/abs/2501.00001v2"])
        self.assertEqual(report["leads"][0]["title"], "A study about citation retrieval")
        self.assertEqual(report["provider_coverage"][0]["leads"], 1)

    def test_github_reports_incomplete_coverage(self):
        response = {"total_count": 28, "incomplete_results": True, "items": [
            {"html_url": "https://github.com/example/retrieval/issues/14",
             "title": "Benchmark results differ", "created_at": "2025-01-13T04:00:00Z",
             "comments": 7},
        ]}
        with mock.patch("cer.research.fetch", return_value=json.dumps(response).encode()):
            report = self.discover(["github"], limit=1)

        self.assertEqual(report["provider_coverage"][0]["status"], "degraded")
        self.assertEqual(report["provider_coverage"][0]["leads"], 1)
        self.assertEqual(report["leads"][0]["detail"]["comments"], 7)

    def test_github_distinguishes_issues_from_pull_requests(self):
        response = {"incomplete_results": False, "items": [
            {"html_url": "https://github.com/example/retrieval/issues/14", "title": "Issue",
             "created_at": "2025-01-13T04:00:00Z", "comments": 7},
            {"html_url": "https://github.com/example/retrieval/pull/15", "title": "Proposed fix",
             "created_at": "2025-01-14T07:00:00Z", "comments": 1, "pull_request": {}},
        ]}
        with mock.patch("cer.research.fetch", return_value=json.dumps(response).encode()):
            report = self.discover(["github"])

        self.assertEqual([lead["detail"]["is_pull_request"] for lead in report["leads"]],
                         [False, True])
        self.assertEqual({lead["role"] for lead in report["leads"]}, {"community-signal"})

    def test_repeated_provider_and_duplicate_url_do_not_inflate_coverage(self):
        shared_url = "https://doi.org/10.1234/retrieval"
        issue = {"html_url": shared_url, "title": "First reported lead",
                 "created_at": "2025-01-13T12:00:00Z", "comments": 1}
        responses = {
            "github": {"items": [issue, dict(issue, title="Repeated lead")]},
            "crossref": {"message": {"items": [
                {"DOI": "10.1234/retrieval", "title": ["Catalog entry"]},
            ]}},
        }
        with mock.patch("cer.research.fetch",
                        side_effect=lambda provider, params: json.dumps(responses[provider]).encode()):
            report = self.discover(["github", "crossref", "github"])

        self.assertEqual([(row["provider"], row["leads"]) for row in report["provider_coverage"]],
                         [("github", 1), ("crossref", 0)])
        self.assertEqual([row["title"] for row in report["leads"]], ["First reported lead"])

    def test_crossref_prefers_publication_date_and_keeps_year_precision(self):
        body = b"""{"message":{"items":[
          {"DOI":"10.1234/retrieval","title":["A study"],"type":"journal-article",
           "issued":{"date-parts":[[2024,12,31]]},"published":{"date-parts":[[2025]]}}
        ]}}"""
        with mock.patch("cer.research.fetch", return_value=body):
            report = self.discover(["crossref"])

        self.assertEqual(report["leads"][0]["published_on"], "2025")
        self.assertEqual(report["leads"][0]["detail"],
                         {"doi": "10.1234/retrieval", "type": "journal-article", "date_precision": 1})

    def test_arxiv_atom_api_error_does_not_stop_crossref(self):
        error_feed = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
          <id>http://arxiv.org/api/errors#incorrect_id_format</id>
          <title>Error</title><summary>Incorrect identifier format</summary>
        </entry></feed>"""
        crossref = b'{"message":{"items":[{"DOI":"10.1234/a","title":["Independent lead"]}]}}'
        responses = {"arxiv": error_feed, "crossref": crossref}
        with mock.patch("cer.research.fetch", side_effect=lambda provider, params: responses[provider]):
            report = self.discover(["arxiv", "crossref"])

        self.assertEqual([row["status"] for row in report["provider_coverage"]], ["blocked", "pass"])
        self.assertEqual([row["title"] for row in report["leads"]], ["Independent lead"])

    def test_oversize_response_is_bounded_and_other_providers_continue(self):
        body_limit = 2 * 1024 * 1024

        def open_provider(request, *, timeout):
            if urlsplit(request.full_url).hostname == "api.github.com":
                return BytesIO(b" " * (body_limit + 1) + b'{"items":[]}')
            return BytesIO(b'{"message":{"items":[{"DOI":"10.1234/a","title":["Still available"]}]}}')

        with mock.patch("cer.research.urllib.request.OpenerDirector.open", side_effect=open_provider):
            report = self.discover(["github", "crossref"])

        self.assertEqual([row["status"] for row in report["provider_coverage"]], ["blocked", "pass"])
        self.assertEqual([row["title"] for row in report["leads"]], ["Still available"])

    def test_github_request_encodes_query_parameters(self):
        def open_provider(request, *, timeout):
            url = urlsplit(request.full_url)
            self.assertEqual((url.scheme, url.hostname, url.path),
                             ("https", "api.github.com", "/search/issues"))
            self.assertEqual(parse_qs(url.query), {
                "q": ["citation retrieval + evaluation created:2025-01-01..2025-01-31"],
                "per_page": ["3"], "sort": ["created"], "order": ["desc"],
            })
            self.assertGreater(timeout, 0)
            return BytesIO(b'{"items":[]}')

        with mock.patch("cer.research.urllib.request.OpenerDirector.open", side_effect=open_provider):
            report = self.discover(["github"], limit=3)

        self.assertEqual(report["inclusive_window"], ["2025-01-01", "2025-01-31"])
        self.assertEqual(report["provider_coverage"][0]["leads"], 0)

    def test_date_window_keeps_both_inclusive_endpoints(self):
        dates = ["2024-12-31", "2025-01-01", "2025-01-31", "2025-02-01"]
        payload = {"items": [
            {"html_url": f"https://github.com/example/retrieval/issues/{number}",
             "title": f"Issue {number}", "created_at": f"{day}T00:00:00Z", "comments": 0}
            for number, day in enumerate(dates, start=1)
        ]}
        with mock.patch("cer.research.fetch", return_value=json.dumps(payload).encode()):
            report = self.discover(["github"])

        self.assertEqual([row["published_on"] for row in report["leads"]],
                         ["2025-01-01", "2025-01-31"])
        self.assertEqual(report["provider_coverage"][0]["leads"], 2)

    def test_network_failure_is_distinct_from_empty_search(self):
        with mock.patch("cer.research.fetch", side_effect=[
            URLError("network unavailable"), b'{"message":{"items":[]}}',
        ]):
            report = self.discover(["github", "crossref"])

        self.assertEqual(report["leads"], [])
        self.assertEqual([row["status"] for row in report["provider_coverage"]], ["blocked", "pass"])
        self.assertNotIn("leads", report["provider_coverage"][0])
        self.assertEqual(report["provider_coverage"][1]["leads"], 0)
