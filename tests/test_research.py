from unittest import mock, TestCase
from urllib.error import HTTPError
import json

from support import ROOT
from cer.core import CerError, contract
from cer.research import discover
from cer.state import validate_claims
from test_state import claim


class ResearchTests(TestCase):
    def test_hacker_news_returns_discussion_links_as_community_signals(self):
        data = {"hits": [
            {"objectID": "123", "title": "A tool", "created_at": "2026-05-01T00:00:00Z",
             "url": "https://example.org/tool", "points": 7, "num_comments": 2},
            {"objectID": "124", "title": "Too late", "created_at": "2026-05-31T00:00:00Z"},
            {"objectID": "../invalid", "title": "Invalid", "created_at": "2026-05-02T00:00:00Z"}]}
        with mock.patch("cer.research.fetch", return_value=json.dumps(data).encode()) as request:
            output = discover("tool", "2026-05-01", "2026-05-30", ["hackernews"], 3)
        self.assertEqual(request.call_args.args[0], "hackernews")
        self.assertEqual(request.call_args.args[1]["numericFilters"], "created_at_i>=1777593600,created_at_i<1780185600")
        self.assertEqual(len(output["leads"]), 1)
        lead = output["leads"][0]
        self.assertEqual(lead["url"], "https://news.ycombinator.com/item?id=123")
        self.assertEqual(lead["role"], "community-signal")
        self.assertEqual(lead["detail"]["linked_url"], "https://example.org/tool")

    def test_distinct_coverage_dedup_and_out_of_window(self):
        data = {"items": [
            {"html_url": "https://github.com/example/repo/issues/1", "title": "Discussion",
             "created_at": "2026-05-02T10:00:00Z", "comments": 2},
            {"html_url": "https://github.com/example/repo/issues/2", "title": "Old discussion",
             "created_at": "2026-04-02T10:00:00Z", "comments": 3}]}

        def provider(name, params):
            if name == "github":
                self.assertIn("created:2026-05-01..2026-05-30", params["q"])
                return json.dumps(data).encode()
            if name == "crossref":
                return b'{"message":{"items":[{"title":["Study"],"DOI":"10.1234/a1","published":{"date-parts":[[2026,5]]}}]}}'
            raise HTTPError(None, 429, "rate limit", None, None)

        with mock.patch("cer.research.fetch", side_effect=provider):
            output = discover("example", "2026-05-01", "2026-05-30", ["github", "arxiv", "crossref"], 3)
        self.assertEqual([p["status"] for p in output["provider_coverage"]], ["pass", "blocked", "pass"])
        self.assertEqual([x["role"] for x in output["leads"]], ["community-signal", "metadata-lead"])
        self.assertEqual(output["leads"][1]["detail"]["date_precision"], 2)

    def test_access_dates_primary_claims_and_unique_ledger(self):
        good = contract("claims", {"schema_version": 1, "claims": [claim()]})
        self.assertEqual(list(validate_claims(good["claims"])), ["C1"])
        for rows in ([claim(), claim()], [claim(primary=False)], [claim(published_on="2027-01-01")]):
            with self.assertRaises(CerError):
                validate_claims(rows)
        with self.assertRaises(CerError):
            contract("claims", {"schema_version": 1, "claims": []})

    def test_arxiv_metadata_not_primary_and_xml_declarations_rejected(self):
        xml = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>https://arxiv.org/abs/1706.03762</id><title>Attention Is All You Need</title><published>2017-06-12T00:00:00Z</published></entry></feed>'
        with mock.patch("cer.research.fetch", return_value=xml):
            result = discover("Attention", "2017-06-01", "2017-06-30", ["arxiv"], 1)
        self.assertEqual(result["leads"][0]["role"], "metadata-lead")
        with mock.patch("cer.research.fetch", return_value=b'<!DOCTYPE feed><feed/>'):
            result = discover("Attention", "2017-06-01", "2017-06-30", ["arxiv"], 1)
        self.assertEqual(result["provider_coverage"][0]["status"], "blocked")
