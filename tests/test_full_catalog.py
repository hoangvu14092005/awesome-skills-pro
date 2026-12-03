"""Checks for the Full catalog generator with local provenance fixtures."""

import importlib.util
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "scripts/full_catalog.py"
SPEC = importlib.util.spec_from_file_location("full_catalog", MODULE)
catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog)


class FullCatalogTests(TestCase):
    def sources(self):
        sources = [
            {"id": "matt", "repository": "https://github.com/example/matt", "skills": []},
            {"id": "other", "repository": "https://github.com/example/other", "skills": []},
        ]
        for name, (group, _, _) in catalog.TASKS.items():
            source = sources[0 if name.startswith("matt-") else 1]
            source["skills"].append({"name": name, "group": group, "description": "Fixture skill"})
        return sources

    def render(self, sources=None):
        html = catalog.render("test-plugin", "1.2.3", self.sources() if sources is None else sources).decode("utf-8")
        payload = re.search(r'id="catalog-data">(.*?)</script>', html, flags=re.DOTALL)
        self.assertIsNotNone(payload)
        return html, json.loads(payload[1])

    def test_starter_mapping_takes_precedence_over_generic_source(self):
        self.assertEqual(catalog.group_for("orchestra", "orchestra-ml-paper-writing"), "research")

    def test_generic_orchestra_skill_is_categorized_as_ml(self):
        self.assertEqual(catalog.group_for("orchestra", "orchestra-training-logs"), "ml")

    def test_academic_and_recent_sources_default_to_research(self):
        for source in ("ars", "last30days"):
            with self.subTest(source=source):
                self.assertEqual(catalog.group_for(source, source + "-field-notes"), "research")

    def test_generic_openai_skill_is_categorized_as_tools(self):
        self.assertEqual(catalog.group_for("openai", "openai-project-setup"), "tools")

    def test_research_category_uses_complete_skill_name_tokens(self):
        for name, group in (("ecc-deep-research", "research"),
                            ("ecc-literature-review", "research"),
                            ("ecc-researchable-index", "engineering")):
            with self.subTest(name=name):
                self.assertEqual(catalog.group_for("ecc", name), group)

    def test_catalog_lists_missing_starter_skills(self):
        sources = self.sources()
        sources[0]["skills"] = [row for row in sources[0]["skills"] if row["name"] != "matt-domain-modeling"]
        with self.assertRaisesRegex(ValueError, "recommended skills absent.*matt-domain-modeling"):
            catalog.render("test-plugin", "1.2.3", sources)

    def test_catalog_rejects_ids_duplicated_across_sources(self):
        sources = self.sources()
        sources[1]["skills"].append(sources[0]["skills"][0])
        with self.assertRaisesRegex(ValueError, "duplicate skills in catalog"):
            catalog.render("test-plugin", "1.2.3", sources)

    def test_catalog_uses_the_supplied_plugin_and_version(self):
        _, payload = self.render()
        self.assertEqual((payload["plugin"], payload["version"]), ("test-plugin", "1.2.3"))

    def test_catalog_orders_skill_ids_independently_of_source_order(self):
        sources = self.sources()
        for source in sources:
            source["skills"].reverse()
        sources.reverse()
        _, payload = self.render(sources)
        ids = [row["id"] for row in payload["skills"]]
        self.assertEqual(ids, sorted(catalog.TASKS))

    def test_catalog_preserves_description_text_and_unicode(self):
        sources = self.sources()
        source = sources[0]["skills"][0]
        source["description"] = "Đo thời gian với giá trị < 2 giây."
        html, payload = self.render(sources)
        entry = next(row for row in payload["skills"] if row["id"] == source["name"])
        self.assertEqual(entry["description"], source["description"])
        self.assertIn(r"\u003c 2 giây", html)

    def test_catalog_requires_exactly_one_payload_marker(self):
        with TemporaryDirectory() as temporary:
            template = Path(temporary) / "catalog.html"
            for content in ("no marker", "__CER_CATALOG_DATA__ __CER_CATALOG_DATA__"):
                with self.subTest(content=content):
                    template.write_text(content, encoding="utf-8")
                    with patch.object(catalog, "TEMPLATE", template):
                        with self.assertRaisesRegex(ValueError, "marker missing or repeated"):
                            catalog.render("test-plugin", "1.2.3", self.sources())

    def test_source_names_come_from_bundle_provenance(self):
        _, payload = self.render()
        self.assertEqual(payload["sources"], {"matt": "example/matt", "other": "example/other"})
