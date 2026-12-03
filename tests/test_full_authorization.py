import importlib.util
from pathlib import Path
import unittest


SELECTOR_PATH = Path(__file__).resolve().parents[1] / "full/skills/engineering-research/select_skill.py"
SPEC = importlib.util.spec_from_file_location("full_authorization_selector", SELECTOR_PATH)
selector = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(selector)

IMPLEMENT_FALLBACK = "superpowers-test-driven-development"


def route(identifier, *, intent="implement", **conditions):
    return {"id": identifier, "description": "Synthetic method for selector tests.",
            "intents": [intent], **conditions}


class FullAuthorizationTests(unittest.TestCase):
    def test_fallback_cannot_require_a_scope_even_when_granted(self):
        restricted = route(IMPLEMENT_FALLBACK, requires=["external-write"])
        with self.assertRaisesRegex(ValueError, "fallback"):
            selector.find([restricted], "engineering", "implement", "dropbox organize", ["external-write"])
