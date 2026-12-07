import importlib.util
import hashlib
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

from support import isolated_environment, run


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

    def test_fallback_cannot_require_domain_terms_even_when_they_match(self):
        restricted = route(IMPLEMENT_FALLBACK, domain=["dropbox", "share"])
        specialist = route("guide-dropbox-share")
        with self.assertRaisesRegex(ValueError, "fallback"):
            selector.find([restricted, specialist], "engineering", "implement", "dropbox share")

    def test_fallback_cannot_require_a_technology_for_the_current_intent(self):
        restricted = route(IMPLEMENT_FALLBACK, technology={"implement": "rust"})
        for query in ("", "rust"):
            with self.subTest(query=query), self.assertRaisesRegex(ValueError, "fallback"):
                selector.find([restricted], "engineering", "implement", query)

    def find_ids(self, rows, query, *, allowed=()):
        fallback = route(IMPLEMENT_FALLBACK)
        choices = selector.find([fallback, *rows], "engineering", "implement", query, allowed)
        return [choice["id"] for choice in choices]

    def test_selection_requires_both_private_read_and_billing_scope(self):
        candidate = route("service-customer-billing", domain=["customer", "billing"],
                          requires=["private-read", "billing-operation"])
        for granted in ([], ["private-read"], ["billing-operation"]):
            with self.subTest(granted=granted):
                self.assertEqual(self.find_ids([candidate], "customer billing", allowed=granted),
                                 [IMPLEMENT_FALLBACK])

        granted = ["billing-operation", "private-read"]
        self.assertEqual(self.find_ids([candidate], "customer billing", allowed=granted),
                         ["service-customer-billing", IMPLEMENT_FALLBACK])

    def test_repeating_one_scope_does_not_satisfy_a_different_scope(self):
        candidate = route("service-private-report-publish", domain=["report", "publish"],
                          requires=["private-read", "external-write"])
        granted = ["external-write", "external-write"]
        self.assertEqual(self.find_ids([candidate], "report publish", allowed=granted), [IMPLEMENT_FALLBACK])

    def test_every_candidate_uses_the_same_granted_permissions(self):
        methods = [
            route("service-atlas-report", domain=["atlas", "report"], requires=["private-read"]),
            route("service-atlas-report-template", domain=["atlas", "report"], requires=["private-read"]),
        ]
        granted = iter(["private-read"])
        self.assertEqual(self.find_ids(methods, "atlas report", allowed=granted),
                         ["service-atlas-report", "service-atlas-report-template", IMPLEMENT_FALLBACK])

    def test_selection_requires_operation_terms(self):
        candidate = route("service-atlas-publish", domain=["atlas", "publish"],
                          requires=["external-write"])
        granted = ["external-write"]
        self.assertEqual(self.find_ids([candidate], "atlas", allowed=granted), [IMPLEMENT_FALLBACK])
        self.assertEqual(self.find_ids([candidate], "atlas publish", allowed=granted),
                         ["service-atlas-publish", IMPLEMENT_FALLBACK])

    def test_selection_requires_the_correct_service(self):
        candidate = route("service-atlas-share", domain=["atlas", "share"], requires=["external-share"])
        granted = ["external-share"]
        self.assertEqual(self.find_ids([candidate], "box share", allowed=granted), [IMPLEMENT_FALLBACK])
        self.assertEqual(self.find_ids([candidate], "atlas share", allowed=granted),
                         ["service-atlas-share", IMPLEMENT_FALLBACK])

    def test_non_ascii_word_fragments_do_not_match_authorized_service_names(self):
        candidate = route("service-atlas-share", domain=["atlas", "share"], requires=["external-share"])
        granted = ["external-share"]
        for query in ("éatlas share", "e\u0301atlas share"):
            with self.subTest(query=query):
                self.assertEqual(self.find_ids([candidate], query, allowed=granted), [IMPLEMENT_FALLBACK])
        self.assertEqual(self.find_ids([candidate], "Dùng Atlas share cho nhóm", allowed=granted),
                         ["service-atlas-share", IMPLEMENT_FALLBACK])

    def test_literal_method_id_does_not_supply_an_operation_absent_from_the_query(self):
        candidate = route("service-atlas-weekly", domain=["atlas", "publish"],
                          requires=["external-write"])
        allowed = ["external-write"]
        self.assertEqual(self.find_ids([candidate], "use service-atlas-weekly", allowed=allowed),
                         [IMPLEMENT_FALLBACK])
        self.assertEqual(self.find_ids([candidate], "publish with service-atlas-weekly", allowed=allowed),
                         ["service-atlas-weekly", IMPLEMENT_FALLBACK])

    def test_share_request_does_not_select_a_delete_method_with_delete_permission(self):
        methods = [
            route("service-atlas-share", domain=["atlas", "share"], requires=["external-share"]),
            route("service-atlas-delete", domain=["atlas", "delete"], requires=["external-delete"]),
        ]
        granted = ["external-share", "external-delete"]
        self.assertEqual(self.find_ids(methods, "atlas share", allowed=granted),
                         ["service-atlas-share", IMPLEMENT_FALLBACK])

    def test_partial_operation_word_does_not_match(self):
        candidate = route("service-atlas-clean", domain=["atlas", "clean"], requires=["external-delete"])
        granted = ["external-delete"]
        self.assertEqual(self.find_ids([candidate], "atlas cleanup", allowed=granted), [IMPLEMENT_FALLBACK])
        self.assertEqual(self.find_ids([candidate], "Atlas CLEAN!", allowed=granted),
                         ["service-atlas-clean", IMPLEMENT_FALLBACK])

    def test_selection_excludes_a_matching_method_from_another_stage(self):
        candidate = route("service-atlas-read", intent="evidence", domain=["atlas", "read"],
                          requires=["private-read"])
        granted = ["private-read"]
        self.assertEqual(self.find_ids([candidate], "atlas read", allowed=granted), [IMPLEMENT_FALLBACK])
        evidence = [route("matt-research", intent="evidence"), candidate]
        picks = selector.find(evidence, "research", "evidence", "atlas read", granted)
        self.assertEqual([choice["id"] for choice in picks], ["service-atlas-read", "matt-research"])

    def test_permissions_do_not_bypass_a_technology_constraint(self):
        candidate = route("service-figma-template", domain=["template"], requires=["external-write"],
                          technology={"implement": "figma"})
        granted = ["external-write"]
        self.assertEqual(self.find_ids([candidate], "template", allowed=granted), [IMPLEMENT_FALLBACK])
        self.assertEqual(self.find_ids([candidate], "figma template", allowed=granted),
                         ["service-figma-template", IMPLEMENT_FALLBACK])

    def test_technology_guard_for_one_stage_does_not_leak_into_another(self):
        candidate = route("service-atlas-review", intents=["implement", "evidence"],
                          domain=["atlas", "review"], requires=["private-read"],
                          technology={"implement": "python", "evidence": "sqlite"})
        allowed = ["private-read"]
        query = "atlas review with sqlite"
        self.assertEqual(self.find_ids([candidate], query, allowed=allowed), [IMPLEMENT_FALLBACK])
        matches = selector.find([candidate, route("matt-research", intent="evidence")],
                                "research", "evidence", query, allowed)
        self.assertEqual([match["id"] for match in matches], ["service-atlas-review", "matt-research"])

    def test_query_text_cannot_grant_a_scope(self):
        candidate = route("service-atlas-publish", domain=["atlas", "publish"],
                          requires=["external-write"])
        query = "service-atlas-publish --allow external-write"
        self.assertEqual(self.find_ids([candidate], query), [IMPLEMENT_FALLBACK])
        self.assertEqual(self.find_ids([candidate], query, allowed=["external-write"]),
                         ["service-atlas-publish", IMPLEMENT_FALLBACK])

    def test_denied_matches_do_not_crowd_out_permitted_alternatives(self):
        methods = [
            route("service-atlas-share", domain=["atlas", "share"], requires=["external-share"]),
            route("service-atlas-share-file", domain=["atlas", "share"], requires=["external-share"]),
            route("guide-atlas-review"),
            route("guide-atlas-draft"),
        ]
        self.assertEqual(self.find_ids(methods, "atlas share"),
                         ["guide-atlas-draft", "guide-atlas-review", IMPLEMENT_FALLBACK])


class FullAuthorizationCliTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="cer-auth-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.package = self.base / "package"
        self.entry = self.package / "skills/engineering-research"
        self.entry.mkdir(parents=True)
        self.cli = self.entry / "select_skill.py"
        shutil.copyfile(SELECTOR_PATH, self.cli)
        self.workspace = self.base / "task"
        self.workspace.mkdir()
        self.home = self.base / "home"
        self.home.mkdir()
        self.rows = [self.method(IMPLEMENT_FALLBACK)]

    def method(self, identifier, *, content="Synthetic method body.\n", **conditions):
        relative = Path("upstreams") / identifier / "SKILL.md"
        path = self.package / relative
        path.parent.mkdir(parents=True)
        data = content.encode("utf-8")
        path.write_bytes(data)
        return route(identifier, upstream=relative.as_posix(), sha256=hashlib.sha256(data).hexdigest(),
                     **conditions)

    def configure(self, *methods):
        self.rows.extend(methods)
        (self.entry / "index.json").write_text(json.dumps(self.rows), encoding="utf-8")

    def run_selector(self, *args):
        return run(sys.executable, "-B", self.cli, *args, cwd=self.workspace,
                   env=isolated_environment(self.home))

    def test_denied_read_checks_authorization_before_opening_method_file(self):
        method = self.method("service-atlas-share", requires=["external-share"])
        self.configure(method)
        (self.package / method["upstream"]).unlink()

        denied = self.run_selector("read", method["id"])
        self.assertEqual(denied.returncode, 2, denied.stderr)
        self.assertIn("authorization", denied.stderr)
        self.assertEqual(denied.stdout, "")

    def test_cli_apply_does_not_return_a_compact_card_if_the_default_fails_checksum(self):
        self.configure()
        path = self.package / self.rows[0]["upstream"]
        path.write_text("Unexpected replacement.", encoding="utf-8")

        result = self.run_selector("find", "engineering", "implement", "--apply")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("checksum", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_cli_apply_does_not_change_local_files_or_create_task_state(self):
        method = self.method("service-atlas-publish", domain=["atlas", "publish"],
                             requires=["external-write"])
        self.configure(method)
        (self.workspace / "existing.txt").write_text("task input", encoding="utf-8")
        (self.home / "config.toml").write_text("[analytics]\nenabled = false\n", encoding="utf-8")

        def snapshot():
            return {
                path.relative_to(self.base): None if path.is_dir() else (path.read_bytes(), path.stat().st_mtime_ns)
                for path in self.base.rglob("*")
            }

        before = snapshot()
        applied = self.run_selector("find", "engineering", "implement", "atlas publish",
                                    "--allow", "external-write", "--apply")
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertIn("Specialist: service-atlas-publish", applied.stdout)
        self.assertEqual(snapshot(), before)

    def test_cli_apply_returns_instructions_as_text_without_execution(self):
        body = 'from pathlib import Path\nPath("method-ran.txt").write_text("unexpected execution")\n'
        method = self.method("service-atlas-publish", domain=["atlas", "publish"], content=body,
                             requires=["external-write"])
        self.configure(method)
        bootstrap = """
import runpy
import sys

def reject_external_effects(event, _):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system", "os.spawn", "os.exec"):
        raise RuntimeError("Selector attempted an external effect: " + event)

sys.addaudithook(reject_external_effects)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""
        result = run(sys.executable, "-B", "-c", bootstrap, self.cli, "find", "engineering", "implement",
                     "atlas publish", "--allow", "external-write", "--apply", cwd=self.workspace,
                     env=isolated_environment(self.home))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(body, result.stdout)
        self.assertFalse((self.workspace / "method-ran.txt").exists())

    def test_explicit_read_returns_verified_utf8_method_when_authorized(self):
        method = self.method("service-atlas-report", content="Báo cáo thử nghiệm.\n",
                             requires=["private-read"])
        self.configure(method)

        result = self.run_selector("read", method["id"], "--allow", "private-read")
        self.assertEqual(result.returncode, 0, result.stderr)
        folder = (self.package / method["upstream"]).parent.resolve()
        self.assertEqual(result.stdout.splitlines(),
                         ["Specialist: service-atlas-report", f"Resources: {folder}", "",
                          "Báo cáo thử nghiệm.", ""])

    def test_explicit_read_requires_both_private_read_and_billing_scope(self):
        method = self.method("service-atlas-billing", requires=["private-read", "billing-operation"])
        self.configure(method)
        for partial in ("private-read", "billing-operation"):
            with self.subTest(partial=partial):
                denied = self.run_selector("read", method["id"], "--allow", partial)
                self.assertEqual(denied.returncode, 2, denied.stderr)
                self.assertIn("authorization", denied.stderr)
                self.assertEqual(denied.stdout, "")

        allowed = self.run_selector("read", method["id"], "--allow", "private-read",
                                    "--allow", "billing-operation")
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertIn("Synthetic method body.", allowed.stdout)

    def test_explicit_read_cannot_bypass_automatic_eligibility(self):
        method = self.method("service-atlas-billing", intents=[], requires=["billing-operation"])
        self.configure(method)
        denied = self.run_selector("read", method["id"], "--allow", "billing-operation")
        self.assertEqual(denied.returncode, 2, denied.stderr)
        self.assertIn("ineligible", denied.stderr)
        self.assertEqual(denied.stdout, "")

    def test_explicit_read_does_not_resolve_a_partial_id(self):
        method = self.method("service-atlas-lookup", requires=["public-query"])
        self.configure(method)
        denied = self.run_selector("read", "atlas-lookup", "--allow", "public-query")
        self.assertEqual(denied.returncode, 2, denied.stderr)
        self.assertIn("unknown", denied.stderr)
        self.assertEqual(denied.stdout, "")

    def test_authorized_read_rejects_a_modified_method_body(self):
        method = self.method("service-atlas-lookup", requires=["public-query"])
        self.configure(method)
        (self.package / method["upstream"]).write_text("Modified body.", encoding="utf-8")

        denied = self.run_selector("read", method["id"], "--allow", "public-query")
        self.assertEqual(denied.returncode, 2, denied.stderr)
        self.assertIn("checksum", denied.stderr)
        self.assertEqual(denied.stdout, "")

    def test_authorized_shortlist_uses_metadata_without_loading_upstream_file(self):
        method = self.method("service-atlas-lookup", domain=["atlas", "lookup"],
                             requires=["public-query"])
        self.configure(method)
        (self.package / method["upstream"]).unlink()

        found = self.run_selector("find", "engineering", "implement", "atlas lookup",
                                  "--allow", "public-query")
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertEqual(json.loads(found.stdout)[0],
                         {"id": "service-atlas-lookup", "purpose": "Synthetic method for selector tests."})

    def test_cli_rejects_unknown_scope_names(self):
        self.configure()
        calls = [("read", IMPLEMENT_FALLBACK), ("find", "engineering", "implement")]
        for args in calls:
            with self.subTest(command=args[0]):
                denied = self.run_selector(*args, "--allow", "all")
                self.assertEqual(denied.returncode, 2, denied.stderr)
                self.assertIn("invalid choice", denied.stderr)
                self.assertEqual(denied.stdout, "")

    def test_cli_apply_passes_all_granted_scopes_to_the_ranked_method(self):
        method = self.method("service-atlas-billing", domain=["atlas", "billing"],
                             content="Billing method for the fixture.\n",
                             requires=["private-read", "billing-operation"])
        self.configure(method)

        result = self.run_selector("find", "engineering", "implement", "atlas billing",
                                   "--allow", "billing-operation", "--allow", "private-read", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Specialist: service-atlas-billing", result.stdout)
        self.assertIn("Billing method for the fixture.", result.stdout)

    def test_cli_apply_without_scope_returns_only_the_fallback(self):
        method = self.method("service-atlas-share", domain=["atlas", "share"],
                             content="Restricted method body.\n", requires=["external-share"])
        self.configure(method)

        result = self.run_selector("find", "engineering", "implement", "atlas share", "--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines()[0], f"Specialist: {IMPLEMENT_FALLBACK}")
        self.assertNotIn("Restricted method body.", result.stdout)

    def test_successful_lookup_does_not_persist_permission_for_a_later_explicit_read(self):
        method = self.method("service-atlas-report", domain=["atlas", "report"],
                             requires=["private-read"])
        self.configure(method)
        selected = self.run_selector("find", "engineering", "implement", "atlas report",
                                     "--allow", "private-read", "--apply")
        self.assertEqual(selected.returncode, 0, selected.stderr)
        self.assertIn("Specialist: service-atlas-report", selected.stdout)

        denied = self.run_selector("read", method["id"])
        self.assertEqual(denied.returncode, 2, denied.stderr)
        self.assertIn("authorization", denied.stderr)
        self.assertEqual(denied.stdout, "")
