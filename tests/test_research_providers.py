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
