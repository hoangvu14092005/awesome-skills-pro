import unittest
from types import SimpleNamespace

from check_conditional_routes import check_route


class ConditionalCheckTests(unittest.TestCase):
    row = {"id": "service-atlas-report", "domain": ["atlas", "report"],
           "requires": ["private-read", "external-write"]}

    def selector(self, *, ignore_domain=None, ignore_scope=None, second=False):
        def find(rows, mode, intent, query, scopes):
            result = [{"id": "fallback"}]
            required_domain = set(self.row["domain"]) - {ignore_domain}
            required_scope = set(self.row["requires"]) - {ignore_scope}
            if required_domain <= set(query.split()) and required_scope <= set(scopes):
                result.insert(int(second), {"id": self.row["id"]})
            return result
        return SimpleNamespace(find=find)

    def test_checked_route_reports_a_verified_first_choice(self):
        self.assertEqual(check_route(self.selector(), [], self.row, "implement"), {
            "id": self.row["id"], "intent": "implement", "rank": 1, "required": self.row["requires"],
        })

    def test_gate_rejects_second_place_and_missing_conditions(self):
        for selector, expected in (
            (self.selector(second=True), "first"),
            (self.selector(ignore_domain="atlas"), "domain term atlas"),
            (self.selector(ignore_scope="private-read"), "scope private-read"),
        ):
            with self.subTest(expected=expected):
                with self.assertRaisesRegex(AssertionError, expected):
                    check_route(selector, [], self.row, "implement")
