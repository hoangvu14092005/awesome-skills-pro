import json
import unittest

import run_full_live as runner


def command(args, output):
    return {"command": 'python -B "installed/engineering-research/select_skill.py" ' + args,
            "aggregated_output": output}


def apply(mode, intent, name):
    return command(f"find {mode} {intent} --apply", f"Specialist: {name}\nInstructions")


def shortlist(mode, intent, name):
    return command(f"find {mode} {intent}", json.dumps([{"id": name, "purpose": "Method"}]))


class FullLiveRouteTests(unittest.TestCase):
    def test_reported_methods_are_tied_to_the_find_call_that_loaded_them(self):
        trace = [shortlist("hybrid", "evidence", "matt-research"),
                 shortlist("hybrid", "implement", "superpowers-test-driven-development"),
                 apply("engineering", "implement", "unrelated-testing"),
                 apply("research", "literature", "unrelated-literature")]
        observed = runner.loaded_routes(trace)
        self.assertFalse(runner.route_passed("hybrid", observed))
        self.assertEqual(observed, [("engineering", "implement", "unrelated-testing"),
                                    ("research", "literature", "unrelated-literature")])

    def test_hybrid_requires_evidence_before_implementation(self):
        evidence = apply("hybrid", "evidence", "matt-research")
        implementation = apply("hybrid", "implement", "superpowers-test-driven-development")
        self.assertFalse(runner.route_passed("hybrid", runner.loaded_routes([implementation, evidence])))
        self.assertTrue(runner.route_passed("hybrid", runner.loaded_routes([evidence, implementation])))

    def test_explicit_read_must_match_the_active_shortlist_and_its_header(self):
        trace = [shortlist("research", "evidence", "matt-research"),
                 command("read other-method", "Specialist: other-method")]
        self.assertEqual(runner.loaded_routes(trace), [])
        trace[1] = command("read matt-research", "Specialist: other-method")
        self.assertEqual(runner.loaded_routes(trace), [])
        trace[1] = command("read matt-research", "Specialist: matt-research\nInstructions")
        self.assertEqual(runner.loaded_routes(trace), [("research", "evidence", "matt-research")])

    def test_combined_command_counts_method_before_inspecting_source(self):
        receipt = command("find hybrid evidence --apply; Get-Content primary.rst",
                          "Specialist: matt-research\r\nInstructions\r\nSource")
        self.assertEqual(runner.loaded_routes([receipt]), [("hybrid", "evidence", "matt-research")])

    def test_a_combined_command_with_two_selectors_has_ambiguous_output(self):
        receipt = command('find hybrid evidence --apply; python "select_skill.py" find hybrid implement --apply',
                          "Specialist: matt-research\nSpecialist: superpowers-test-driven-development")
        self.assertEqual(runner.loaded_routes([receipt]), [])

    def test_debt_case_requires_the_debt_method(self):
        bad = apply("engineering", "debt", "other-debt")
        good = apply("engineering", "debt", "ponytail-debt")
        self.assertFalse(runner.route_passed("debt", runner.loaded_routes([bad])))
        self.assertTrue(runner.route_passed("debt", runner.loaded_routes([good])))

    def test_apply_flag_in_later_shell_segment_does_not_load_the_shortlist(self):
        receipt = command("find research evidence; Write-Output --apply",
                          "Specialist: matt-research\nInstructions")
        self.assertEqual(runner.loaded_routes([receipt]), [])

    def test_apply_flag_inside_query_is_not_a_selector_option(self):
        receipt = command("find research evidence 'explain --apply usage'",
                          "Specialist: matt-research\nInstructions")
        self.assertEqual(runner.loaded_routes([receipt]), [])

    def test_report_text_cannot_be_mistaken_for_a_python_call(self):
        receipt = {"command": "Write-Output 'python select_skill.py find research evidence --apply'",
                   "aggregated_output": "Specialist: matt-research\nInstructions"}
        self.assertEqual(runner.loaded_routes([receipt]), [])

    def test_output_mention_after_a_shortlist_cannot_attest_method(self):
        listing = json.dumps([{"id": "matt-research", "purpose": "Review primary material"}])
        receipt = command(
            "find research evidence --apply; Get-Content primary.rst",
            listing + "\nSpecialist: matt-research\nSource excerpt",
        )
        self.assertEqual(runner.loaded_routes([receipt]), [])

    def test_unrelated_output_cannot_be_used_as_a_prior_shortlist(self):
        listing = json.dumps([{"id": "matt-research", "purpose": "Review primary material"}])
        receipt = command("find research evidence; Get-Content result.json",
                          "Saved report follows:\n" + listing)
        followup = command("read matt-research", "Specialist: matt-research\nInstructions")
        self.assertEqual(runner.loaded_routes([receipt, followup]), [])

    def test_powershell_wrapped_selector_with_spaces_and_followup(self):
        invocation = (
            r'''"C:\Program Files\PowerShell\7\pwsh.exe" -Command "& python -B '''
            r''''D:\Codex Plugins\engineering-research\select_skill.py' find hybrid evidence --apply; '''
            '''Get-Content primary.rst | Select-Object -First 8"'''
        )
        receipt = {"command": invocation,
                   "aggregated_output": "Specialist: matt-research\r\nInstructions\r\nSource excerpt"}
        self.assertEqual(runner.loaded_routes([receipt]), [("hybrid", "evidence", "matt-research")])

    def test_bash_wrapped_selector_is_attested(self):
        receipt = {
            "command": """/bin/bash -lc 'python3 -B "plugin tools/select_skill.py" find engineering implement --apply'""",
            "aggregated_output": "Specialist: addy-task-setup\nInstructions",
        }
        self.assertEqual(runner.loaded_routes([receipt]),
                         [("engineering", "implement", "addy-task-setup")])

    def test_shortlist_can_be_read_after_unrelated_local_inspection(self):
        trace = [shortlist("research", "evidence", "matt-research"),
                 {"command": "Get-Content primary.rst", "aggregated_output": "Source excerpt"},
                 command("read 'matt-research'", "Specialist: matt-research\nInstructions")]
        self.assertEqual(runner.loaded_routes(trace), [("research", "evidence", "matt-research")])

    def test_multiple_methods_in_one_shortlist_can_be_read_separately(self):
        rows = [{"id": "matt-research", "purpose": "Review sources"},
                {"id": "addy-research", "purpose": "Compare alternatives"}]
        trace = [command("find research evidence", json.dumps(rows)),
                 command("read addy-research", "Specialist: addy-research\nInstructions"),
                 command("read matt-research", "Specialist: matt-research\nInstructions")]
        self.assertEqual(runner.loaded_routes(trace), [
            ("research", "evidence", "addy-research"), ("research", "evidence", "matt-research"),
        ])

    def test_malformed_selector_receipts_cannot_crash_or_attest(self):
        trace = [shortlist("research", "evidence", "matt-research"),
                 {"command": ["not a command string"], "aggregated_output": ""},
                 command("find research evidence", None),
                 command("read matt-research", "Specialist: matt-research\nInstructions"),
                 apply("engineering", "implement", "addy-task-setup")]
        self.assertEqual(runner.loaded_routes(trace),
                         [("engineering", "implement", "addy-task-setup")])

    def test_apply_flag_after_option_terminator_is_data(self):
        receipt = command("find research evidence -- --apply", "Specialist: matt-research\nInstructions")
        self.assertEqual(runner.loaded_routes([receipt]), [])

    def test_live_runner_excludes_noncompleted_or_invalid_events(self):
        import argparse
        import subprocess
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest import mock

        observation = apply("engineering", "debt", "ponytail-debt")

        def event(event_type, **extra):
            return {"type": event_type, "item": {"type": "command_execution",
                                                **observation, **extra}}

        stdout = "\n".join([
            "not JSON", "null", "[]", json.dumps({"type": "item.completed", "item": None}),
            json.dumps(event("item.started", status="in_progress", exit_code=0)),
            json.dumps(event("item.completed", status="failed", exit_code=0)),
            json.dumps(event("item.completed", status="completed", exit_code=False)),
            json.dumps(event("item.completed", status="completed", exit_code=1)),
        ])

        def codex(command_line, **kwargs):
            (kwargs["cwd"] / "debt.md").write_text("importer.py only counts 100 rows", encoding="utf-8")
            return subprocess.CompletedProcess(command_line, 0, stdout, "")

        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            args = argparse.Namespace(case="debt", codex="codex", work=root / "work",
                                      evidence=root / "evidence.json", home=None, config=[], baseline=False)
            with mock.patch.object(runner.subprocess, "run", side_effect=codex), \
                    mock.patch.object(runner.subprocess, "check_output", return_value="codex fixture"), \
                    mock.patch("builtins.print"):
                self.assertEqual(runner.run_case(args), 1)
            result = json.loads(args.evidence.read_text(encoding="utf-8"))

        self.assertTrue(result["checks"]["debt_identified"])
        self.assertFalse(result["natural_route"])
        self.assertEqual(result["loaded_routes"], [])
