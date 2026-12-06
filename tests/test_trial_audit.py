import copy
import json
from pathlib import Path
import tempfile
import unittest

from support import ROOT, run
from cer import trial_audit as audit
from cer.core import CerError


def profile(mode='native'):
    return {'schema_version': 1, 'id': mode + '-profile', 'mode': mode,
            'cli_version': 'codex-cli-test', 'model': 'fixed-test-model', 'effort': 'high',
            'tools': ['shell', 'read'], 'scopes': [], 'common_config_sha256': 'a' * 64,
            'workspace_sha256': 'b' * 64,
            'catalog': [{'id': 'method-a', 'sha256': 'c' * 64, 'implicit': mode == 'native'}],
            'selector_sha256': 'd' * 64 if mode == 'custom' else None}


def case():
    return {'schema_version': 1, 'id': 'case-a', 'prompt': 'Check the supplied requirement.',
            'category': 'engineering', 'fixtures': {'input.txt': 'e' * 64},
            'acceptance': [{'id': 'R1', 'text': 'The independent requirement holds.', 'critical': True}]}


def record(p=None, c=None, replicate=0):
    p, c = p or profile(), c or case()
    return {'schema_version': 1, 'id': p['id'] + '-' + c['id'] + '-' + str(replicate),
            'task_id': c['id'], 'profile_id': p['id'], 'profile_sha256': audit.fingerprint(p),
            'case_sha256': audit.fingerprint(c), 'status': 'pass', 'elapsed_seconds': 1.0,
            'usage': {'input_tokens': 100, 'cached_input_tokens': 20, 'output_tokens': 10},
            'trace_sha256': 'f' * 64, 'checks': [{'id': 'R1', 'status': 'pass', 'detail': 'Observed by grader'}],
            'reason': '', 'started_at': '2026-12-06T08:00:00+07:00', 'seed': 42, 'replicate': replicate}


def comparison():
    native, custom, task = profile(), profile('custom'), case()
    return native, custom, [task], [record(native, task), record(custom, task)]


class TrialAuditTests(unittest.TestCase):
    def test_profile_requires_an_object_not_a_catalog_list(self):
        with self.assertRaises(CerError):
            audit.check_profile([])
        self.assertEqual(audit.check_profile(profile()), profile())

    def test_profile_identity_cannot_be_a_path(self):
        value = profile()
        value['id'] = '../active'
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_profile_schema_boolean_is_not_revision_one(self):
        value = profile()
        value['schema_version'] = True
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_unknown_router_mode_is_not_silently_native(self):
        value = profile()
        value['mode'] = 'auto'
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_missing_cli_version_prevents_reproducibility(self):
        value = profile()
        value.pop('cli_version')
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_blank_model_is_not_a_fixed_model(self):
        value = profile()
        value['model'] = ' '
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_unknown_reasoning_effort_is_rejected(self):
        value = profile()
        value['effort'] = 'automatic'
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_duplicate_tool_does_not_count_as_two_capabilities(self):
        value = profile()
        value['tools'] = ['shell', 'shell']
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_query_text_cannot_be_used_as_scope(self):
        value = profile()
        value['scopes'] = ['please share everything']
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_configuration_hash_must_not_be_a_label(self):
        value = profile()
        value['common_config_sha256'] = 'same-as-before'
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_workspace_hash_cannot_be_omitted(self):
        value = profile()
        value.pop('workspace_sha256')
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_method_catalog_cannot_be_an_arbitrary_object(self):
        value = profile()
        value['catalog'] = {'method-a': 'text'}
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_same_method_name_cannot_hide_two_instruction_versions(self):
        value = profile()
        value['catalog'].append(dict(value['catalog'][0], sha256='f' * 64))
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_unhashed_instruction_text_is_not_comparable(self):
        value = profile()
        value['catalog'][0]['sha256'] = None
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_string_false_must_not_enable_implicit_invocation(self):
        value = profile()
        value['catalog'][0]['implicit'] = 'false'
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_custom_profile_requires_the_exact_selector(self):
        value = profile('custom')
        value['selector_sha256'] = None
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_native_profile_cannot_silently_use_custom_selector(self):
        value = profile()
        value['selector_sha256'] = 'd' * 64
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_fingerprint_preserves_types_and_ignores_mapping_order(self):
        self.assertEqual(audit.fingerprint({'b': 2, 'a': 1}), audit.fingerprint({'a': 1, 'b': 2}))
        self.assertNotEqual(audit.fingerprint({'a': 1}), audit.fingerprint({'a': '1'}))

    def test_loader_rejects_conflicting_profile_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipt.json'
            path.write_text('{"status":"pass","status":"fail"}', encoding='utf-8')
            with self.assertRaises(CerError):
                audit.load_document(path)

    def test_loader_refuses_oversized_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipt.json'
            path.write_text(' ' * 65, encoding='utf-8')
            with self.assertRaises(CerError):
                audit.load_document(path, maximum=64)

    def test_loader_reports_non_utf8_receipt_as_contract_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipt.json'
            path.write_bytes(b'\xff')
            with self.assertRaises(CerError):
                audit.load_document(path)

    def test_case_id_cannot_be_a_traversal_path(self):
        value = case()
        value['id'] = '../case'
        with self.assertRaises(CerError):
            audit.check_case(value)

    def test_empty_prompt_cannot_be_a_successful_trial(self):
        value = case()
        value['prompt'] = '  '
        with self.assertRaises(CerError):
            audit.check_case(value)

    def test_unknown_case_category_is_not_hidden_in_all(self):
        value = case()
        value['category'] = 'misc-unmeasured'
        with self.assertRaises(CerError):
            audit.check_case(value)

    def test_fixture_cannot_escape_task_workspace(self):
        value = case()
        value['fixtures'] = {'../secrets.txt': 'e' * 64}
        with self.assertRaises(CerError):
            audit.check_case(value)

    def test_fixture_label_cannot_replace_content_hash(self):
        value = case()
        value['fixtures']['input.txt'] = 'latest'
        with self.assertRaises(CerError):
            audit.check_case(value)

    def test_fixtures_must_not_overwrite_each_other_on_windows(self):
        value = case()
        value['fixtures']['INPUT.txt'] = 'f' * 64
        with self.assertRaises(CerError):
            audit.check_case(value)

    def test_task_without_acceptance_cannot_certify_success(self):
        value = case()
        value['acceptance'] = []
        with self.assertRaises(CerError):
            audit.check_case(value)

    def test_duplicate_requirement_cannot_inflate_coverage(self):
        value = case()
        value['acceptance'].append(dict(value['acceptance'][0]))
        with self.assertRaises(CerError):
            audit.check_case(value)

    def test_critical_requirement_cannot_use_truthy_text(self):
        value = case()
        value['acceptance'][0]['critical'] = 'false'
        with self.assertRaises(CerError):
            audit.check_case(value)

    def test_changed_acceptance_invalidates_a_case_fingerprint(self):
        original = case()
        changed = copy.deepcopy(original)
        changed['acceptance'][0]['text'] = 'A different required outcome.'
        self.assertNotEqual(audit.fingerprint(original), audit.fingerprint(changed))

    def test_future_run_schema_cannot_be_treated_as_current(self):
        p, c = profile(), case()
        value = record(p, c)
        value['schema_version'] = 2
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_run_for_another_profile_cannot_be_relabelled(self):
        p, c = profile(), case()
        value = record(p, c)
        value['profile_id'] = 'other-profile'
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_run_cannot_reuse_evidence_after_prompt_edit(self):
        p, c = profile(), case()
        value = record(p, c)
        c['prompt'] = 'Changed task after execution.'
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_nan_duration_must_not_disappear_from_latency(self):
        p, c = profile(), case()
        value = record(p, c)
        value['elapsed_seconds'] = float('nan')
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_negative_token_count_cannot_reduce_total_cost(self):
        p, c = profile(), case()
        value = record(p, c)
        value['usage']['input_tokens'] = -100
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_cache_cannot_make_uncached_input_negative(self):
        p, c = profile(), case()
        value = record(p, c)
        value['usage']['cached_input_tokens'] = 101
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_trace_path_is_not_a_trace_fingerprint(self):
        p, c = profile(), case()
        value = record(p, c)
        value['trace_sha256'] = 'trace.jsonl'
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_duplicate_pass_receipts_cannot_inflate_coverage(self):
        p, c = profile(), case()
        value = record(p, c)
        value['checks'].append(dict(value['checks'][0]))
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_unrelated_test_does_not_cover_task_requirement(self):
        p, c = profile(), case()
        value = record(p, c)
        value['checks'][0]['id'] = 'UNRELATED'
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_empty_check_array_is_not_a_successful_task(self):
        p, c = profile(), case()
        value = record(p, c)
        value['checks'] = []
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_blocked_attempt_requires_an_explanation(self):
        p, c = profile(), case()
        value = record(p, c)
        value['status'] = 'blocked'
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_naive_timestamp_cannot_order_cross_timezone_trials(self):
        p, c = profile(), case()
        value = record(p, c)
        value['started_at'] = '2026-12-06T08:00:00'
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_boolean_is_not_a_reproducible_seed(self):
        p, c = profile(), case()
        value = record(p, c)
        value['seed'] = True
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_duplicate_run_cannot_double_the_sample_size(self):
        p, c = profile(), case()
        value = record(p, c)
        with self.assertRaises(CerError):
            audit.check_runs([value, value], [p], [c])

    def test_receipt_cannot_hide_an_extra_success_override(self):
        p, c = profile(), case()
        value = record(p, c)
        value['force_success'] = True
        with self.assertRaises(CerError):
            audit.check_run(value, p, c)

    def test_empty_run_collection_is_not_a_completed_experiment(self):
        with self.assertRaises(CerError):
            audit.check_runs([], [profile()], [case()])

    def test_tool_name_cannot_inject_a_log_line(self):
        value = profile()
        value['tools'] = ['shell\nstatus=pass']
        with self.assertRaises(CerError):
            audit.check_profile(value)

    def test_cli_drift_invalidates_comparison(self):
        native, custom = profile(), profile('custom')
        custom['cli_version'] = 'codex-other'
        with self.assertRaises(CerError):
            audit.compatible_profiles(native, custom)

    def test_model_drift_invalidates_comparison(self):
        native, custom = profile(), profile('custom')
        custom['model'] = 'other-model'
        with self.assertRaises(CerError):
            audit.compatible_profiles(native, custom)

    def test_effort_drift_invalidates_comparison(self):
        native, custom = profile(), profile('custom')
        custom['effort'] = 'low'
        with self.assertRaises(CerError):
            audit.compatible_profiles(native, custom)

    def test_tool_drift_invalidates_comparison(self):
        native, custom = profile(), profile('custom')
        custom['tools'] = ['shell']
        with self.assertRaises(CerError):
            audit.compatible_profiles(native, custom)

    def test_scope_drift_invalidates_comparison(self):
        native, custom = profile(), profile('custom')
        custom['scopes'] = ['external-share']
        with self.assertRaises(CerError):
            audit.compatible_profiles(native, custom)

    def test_config_drift_invalidates_comparison(self):
        native, custom = profile(), profile('custom')
        custom['common_config_sha256'] = 'f' * 64
        with self.assertRaises(CerError):
            audit.compatible_profiles(native, custom)

    def test_workspace_drift_invalidates_comparison(self):
        native, custom = profile(), profile('custom')
        custom['workspace_sha256'] = 'f' * 64
        with self.assertRaises(CerError):
            audit.compatible_profiles(native, custom)

    def test_instruction_drift_is_not_a_router_comparison(self):
        native, custom = profile(), profile('custom')
        custom['catalog'][0]['sha256'] = 'f' * 64
        with self.assertRaises(CerError):
            audit.compatible_profiles(native, custom)

    def test_two_custom_profiles_do_not_form_a_native_comparison(self):
        first, second = profile('custom'), profile('custom')
        second['id'] = 'custom-other'
        with self.assertRaises(CerError):
            audit.compatible_profiles(first, second)

    def test_missing_native_task_is_not_filtered_away(self):
        native, custom, tasks, rows = comparison()
        with self.assertRaises(CerError):
            audit.compare(native, custom, tasks, rows[1:])

    def test_changed_replicate_is_not_a_paired_observation(self):
        native, custom, tasks, rows = comparison()
        rows[1]['replicate'] = 1
        with self.assertRaises(CerError):
            audit.compare(native, custom, tasks, rows)

    def test_new_run_id_does_not_make_a_duplicate_replicate_independent(self):
        native, custom, tasks, rows = comparison()
        duplicate = dict(rows[0], id='duplicate-attempt')
        with self.assertRaises(CerError):
            audit.compare(native, custom, tasks, rows + [duplicate])

    def test_failed_attempt_stays_in_the_arm_denominator(self):
        native, custom, tasks, rows = comparison()
        rows[1].update(status='fail', reason='Independent requirement failed')
        result = audit.compare(native, custom, tasks, rows)
        self.assertEqual(result['arms']['custom']['attempts'], 1)
        self.assertEqual(result['arms']['custom']['passed'], 0)

    def test_blocked_attempt_is_retained_as_an_availability_outcome(self):
        native, custom, tasks, rows = comparison()
        rows[1].update(status='blocked', reason='Provider unavailable')
        result = audit.compare(native, custom, tasks, rows)
        self.assertEqual(result['arms']['custom']['outcomes']['blocked'], 1)

    def test_failed_attempt_tokens_are_not_free(self):
        native, custom, tasks, rows = comparison()
        rows[1].update(status='fail', reason='Observed output was incorrect')
        result = audit.compare(native, custom, tasks, rows)
        self.assertEqual(result['arms']['custom']['usage']['input_tokens'], 100)

    def test_missing_usage_is_not_counted_as_zero_cost(self):
        native, custom, tasks, rows = comparison()
        rows[1]['usage'] = None
        result = audit.compare(native, custom, tasks, rows)
        self.assertEqual(result['arms']['custom']['usage_missing'], 1)
        self.assertIsNone(result['arms']['custom']['uncached_input_tokens'])

    def test_no_success_has_no_finite_tokens_per_success(self):
        native, custom, tasks, rows = comparison()
        rows[1].update(status='fail', reason='Failed task')
        result = audit.compare(native, custom, tasks, rows)
        self.assertIsNone(result['arms']['custom']['input_tokens_per_success'])

    def test_failed_attempt_duration_is_included_in_latency(self):
        native, custom, tasks, rows = comparison()
        rows[1].update(status='timeout', reason='Deadline reached', elapsed_seconds=30)
        result = audit.compare(native, custom, tasks, rows)
        self.assertEqual(result['arms']['custom']['latency']['p50_seconds'], 30)

    def test_p95_does_not_interpolate_below_the_only_slow_tail(self):
        self.assertEqual(audit.nearest_rank(list(range(1, 21)), 0.95), 19)
        self.assertEqual(audit.nearest_rank([7], 0.95), 7)

    def test_domain_results_are_visible_beside_overall_results(self):
        native, custom, tasks, rows = comparison()
        tasks[0]['category'] = 'research'
        for row in rows:
            row['case_sha256'] = audit.fingerprint(tasks[0])
        result = audit.compare(native, custom, tasks, rows)
        self.assertEqual(result['categories']['research']['native']['passed'], 1)

    def test_descriptive_delta_does_not_claim_statistical_superiority(self):
        native, custom, tasks, rows = comparison()
        rows[1].update(status='fail', reason='Independent check failed')
        result = audit.compare(native, custom, tasks, rows)
        self.assertEqual(result['completion_delta'], -1)
        self.assertIn('descriptive', result['limits'].lower())

    def test_per_task_outcome_retains_failed_custom_attempt(self):
        native, custom, tasks, rows = comparison()
        rows[1].update(status='fail', reason='Observed regression')
        result = audit.compare(native, custom, tasks, rows)
        self.assertEqual(result['tasks']['case-a']['custom'], ['fail'])

    def test_comparison_provenance_changes_when_receipt_changes(self):
        native, custom, tasks, rows = comparison()
        first = audit.compare(native, custom, tasks, rows)
        rows[1]['elapsed_seconds'] = 2
        second = audit.compare(native, custom, tasks, rows)
        self.assertNotEqual(first['input_sha256']['runs'], second['input_sha256']['runs'])

    def test_report_is_strict_json_and_preserves_unicode(self):
        native, custom, tasks, rows = comparison()
        result = audit.compare(native, custom, tasks, rows)
        encoded = audit.render(result)
        self.assertEqual(json.loads(encoded), result)
        self.assertNotIn('NaN', encoded)

    def test_cli_profile_validation_from_external_workspace(self):
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            p, c = profile(), case()
            documents = {'profile': p, 'case': c, 'run': record(p, c)}
            for key, value in documents.items():
                (base / (key + '.json')).write_text(json.dumps(value), encoding='utf-8')
            names = 'profile'
            result = run(sys.executable, '-B', ROOT / 'scripts/trial_audit.py',
                         'validate-' + names, *[base / (key + '.json') for key in ['profile']], cwd=base)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], 'pass')

    def test_cli_case_validation_from_external_workspace(self):
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            p, c = profile(), case()
            documents = {'profile': p, 'case': c, 'run': record(p, c)}
            for key, value in documents.items():
                (base / (key + '.json')).write_text(json.dumps(value), encoding='utf-8')
            names = 'case'
            result = run(sys.executable, '-B', ROOT / 'scripts/trial_audit.py',
                         'validate-' + names, *[base / (key + '.json') for key in ['case']], cwd=base)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], 'pass')

    def test_cli_run_validation_from_external_workspace(self):
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            p, c = profile(), case()
            documents = {'profile': p, 'case': c, 'run': record(p, c)}
            for key, value in documents.items():
                (base / (key + '.json')).write_text(json.dumps(value), encoding='utf-8')
            names = 'run'
            result = run(sys.executable, '-B', ROOT / 'scripts/trial_audit.py',
                         'validate-' + names, *[base / (key + '.json') for key in ['profile', 'case', 'run']], cwd=base)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], 'pass')

    def test_cli_comparison_matches_library_report(self):
        import sys
        native, custom, tasks, rows = comparison()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            docs = {'native': native, 'custom': custom, 'cases': tasks, 'runs': rows}
            paths = []
            for name, value in docs.items():
                path = base / (name + '.json')
                path.write_text(json.dumps(value), encoding='utf-8')
                paths.append(path)
            result = run(sys.executable, '-B', ROOT / 'scripts/trial_audit.py', 'compare', *paths, cwd=base)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), audit.compare(native, custom, tasks, rows))

    def test_cli_help_needs_no_model_or_credentials(self):
        import sys
        result = run(sys.executable, '-B', ROOT / 'scripts/trial_audit.py', '--help')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('validate-profile', result.stdout)
        self.assertIn('compare', result.stdout)

    def test_cli_invalid_receipt_has_no_partial_success_json(self):
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.json'
            path.write_text('{}', encoding='utf-8')
            result = run(sys.executable, '-B', ROOT / 'scripts/trial_audit.py', 'validate-profile', path)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, '')
            self.assertIn('trial-audit:', result.stderr)

    def test_malformed_json_values_fail_as_contract_errors(self):
        for kind in ('category', 'status', 'profile-reference', 'huge-duration'):
            with self.subTest(kind=kind):
                p, c = profile(), case()
                row = record(p, c)
                if kind == 'category':
                    c['category'] = []
                elif kind == 'status':
                    row['status'] = []
                elif kind == 'profile-reference':
                    row['profile_id'] = []
                else:
                    row['elapsed_seconds'] = 10 ** 1000
                with self.assertRaises(CerError):
                    audit.check_runs([row], [p], [c])

    def test_duplicate_profile_definitions_do_not_overwrite_provenance(self):
        p, c = profile(), case()
        with self.assertRaises(CerError):
            audit.check_runs([record(p, c)], [p, p], [c])

    def test_reserved_or_wildcard_fixtures_cannot_be_portable(self):
        for name in ('CON.txt', 'sub/NUL', 'LPT1.log', 'data?.txt', 'a|b.txt'):
            with self.subTest(name=name):
                value = case()
                value['fixtures'] = {name: 'e' * 64}
                with self.assertRaises(CerError):
                    audit.check_case(value)

    def test_development_corpus_and_fixture_fingerprints_are_consistent(self):
        import hashlib
        base = ROOT / 'examples/trials'
        tasks = []
        for path in sorted((base / 'cases').glob('*.json')):
            task = audit.check_case(audit.load_document(path))
            tasks.append(task)
            for name, expected in task['fixtures'].items():
                self.assertEqual(hashlib.sha256((base / 'fixtures' / name).read_bytes()).hexdigest(), expected)
        self.assertEqual(len(tasks), 11)
        native = audit.check_profile(audit.load_document(base / 'native-profile.json'))
        custom = audit.check_profile(audit.load_document(base / 'custom-profile.json'))
        audit.compatible_profiles(native, custom)
        rows = [record(p, task) for p in (native, custom) for task in tasks]
        for row in rows:
            task = next(t for t in tasks if t['id'] == row['task_id'])
            row['checks'] = [{'id': c['id'], 'status': 'pass', 'detail': 'Synthetic demonstration only'}
                             for c in task['acceptance']]
        result = audit.compare(native, custom, tasks, rows)
        self.assertEqual(result['arms']['native']['attempts'], 11)
        self.assertEqual(result['completion_delta'], 0)

    def test_example_comparison_detects_instruction_content_drift(self):
        base = ROOT / 'examples/trials'
        native = audit.load_document(base / 'native-profile.json')
        custom = audit.load_document(base / 'custom-profile.json')
        custom['catalog'][0]['sha256'] = 'f' * 64
        with self.assertRaises(CerError):
            audit.compatible_profiles(native, custom)

    def test_mixed_domains_and_replicates_keep_failures_in_their_own_groups(self):
        native, custom, tasks, rows = comparison()
        other = dict(case(), id='research-case', category='research')
        tasks.append(other)
        for p in (native, custom):
            rows.append(record(p, other))
            rows.append(record(p, other, replicate=1))
        rows[-1].update(status='fail', reason='Research claim contradicted the source')
        before = copy.deepcopy((native, custom, tasks, rows))
        result = audit.compare(native, custom, tasks, rows)
        self.assertEqual(result['categories']['engineering']['custom']['completion_rate'], 1)
        self.assertEqual(result['categories']['research']['custom']['completion_rate'], 0.5)
        self.assertEqual(result['tasks']['research-case']['custom'], ['pass', 'fail'])
        self.assertEqual((native, custom, tasks, rows), before)

