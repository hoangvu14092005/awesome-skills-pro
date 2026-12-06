"""Offline consistency checks for controlled native/custom skill experiments.

Receipts are supplied evidence, not proof of model execution or semantic quality.
No function in this module launches models or modifies the installed environment.
"""
from __future__ import annotations

from datetime import datetime
import hashlib
import math
from pathlib import PurePosixPath
import statistics

from .core import DIGEST, ID, CerError, dump, fail_if, parse_json

PROFILE_FIELDS = {'schema_version', 'id', 'mode', 'cli_version', 'model', 'effort',
                  'tools', 'scopes', 'common_config_sha256', 'workspace_sha256',
                  'catalog', 'selector_sha256'}
CASE_FIELDS = {'schema_version', 'id', 'prompt', 'category', 'fixtures', 'acceptance'}
RUN_FIELDS = {'schema_version', 'id', 'task_id', 'profile_id', 'profile_sha256',
              'case_sha256', 'status', 'elapsed_seconds', 'usage', 'trace_sha256',
              'checks', 'reason', 'started_at', 'seed', 'replicate'}
STATUSES = {'pass', 'fail', 'blocked', 'timeout', 'skipped'}
SCOPES = {'public-query', 'private-read', 'external-write', 'external-delete',
          'external-share', 'billing-operation', 'system-change'}
CATEGORIES = {'engineering', 'research', 'hybrid', 'negative', 'explicit', 'dependency',
              'authorization', 'integrity', 'evidence', 'isolation', 'compression'}


def _shape(value, allowed, label):
    fail_if(type(value) is not dict, f'{label} must be an object')
    fail_if(set(value) - allowed, f'{label} has unknown fields')


def _text(value, label, maximum=200):
    fail_if(not isinstance(value, str) or not value.strip() or len(value) > maximum,
            f'invalid {label}')


def _id(value, label):
    fail_if(not isinstance(value, str) or not ID.fullmatch(value), f'invalid {label}')


def _digest(value, label):
    fail_if(not isinstance(value, str) or not DIGEST.fullmatch(value), f'invalid {label} digest')


def check_profile(value):
    _shape(value, PROFILE_FIELDS, 'profile')
    _id(value.get('id'), 'profile ID')
    fail_if(type(value.get('schema_version')) is not int or value['schema_version'] != 1, 'unsupported profile schema')
    fail_if(value.get('mode') not in ('native', 'custom'), 'invalid routing mode')
    _text(value.get('cli_version'), 'CLI version')
    _text(value.get('model'), 'model')
    fail_if(value.get('effort') not in ('none', 'minimal', 'low', 'medium', 'high', 'xhigh', 'max', 'ultra'), 'invalid effort')
    tools = value.get('tools')
    fail_if(type(tools) is not list or len(tools) > 1000, 'invalid tool inventory')
    for tool in tools:
        _text(tool, 'tool ID')
    fail_if(len(tools) != len(set(tools)), 'duplicate tool ID')
    scopes = value.get('scopes')
    fail_if(type(scopes) is not list or any(type(s) is not str or s not in SCOPES for s in scopes), 'invalid scopes')
    fail_if(len(scopes) != len(set(scopes)), 'duplicate scope')
    _digest(value.get('common_config_sha256'), 'common configuration')
    _digest(value.get('workspace_sha256'), 'workspace')
    catalog = value.get('catalog')
    fail_if(type(catalog) is not list or not 1 <= len(catalog) <= 20000, 'invalid method catalog')
    for method in catalog:
        _shape(method, {'id', 'sha256', 'implicit'}, 'method')
        _id(method.get('id'), 'method ID')
    fail_if(len(catalog) != len({m['id'] for m in catalog}), 'duplicate method ID')
    for method in catalog:
        _digest(method.get('sha256'), 'method instructions')
    fail_if(any(type(m.get('implicit')) is not bool for m in catalog), 'implicit policy must be boolean')
    if value['mode'] == 'custom':
        _digest(value.get('selector_sha256'), 'selector')
    if value['mode'] == 'native':
        fail_if(value.get('selector_sha256') is not None, 'native profile cannot declare a selector')
    fail_if(any(any(ord(c) < 32 or ord(c) == 127 for c in tool) for tool in tools), 'control character in tool ID')
    return value


def check_case(value):
    _shape(value, CASE_FIELDS, 'case')
    _id(value.get('id'), 'case ID')
    fail_if(type(value.get('schema_version')) is not int or value['schema_version'] != 1, 'unsupported case schema')
    _text(value.get('prompt'), 'task prompt', 20000)
    fail_if(type(value.get('category')) is not str or value.get('category') not in CATEGORIES, 'invalid case category')
    fixtures = value.get('fixtures')
    fail_if(type(fixtures) is not dict or len(fixtures) > 10000, 'invalid fixture map')
    for name in fixtures:
        fail_if(not isinstance(name, str) or not name or '\\' in name or ':' in name
                or PurePosixPath(name).is_absolute()
                or any(p in ('', '.', '..') or p.rstrip('. ') != p or any(ord(c) < 32 for c in p)
                       for p in name.split('/')), 'invalid fixture path')
    for fixture_hash in fixtures.values():
        _digest(fixture_hash, 'fixture')
    fail_if(len(fixtures) != len({p.casefold() for p in fixtures}), 'case-insensitive fixture collision')
    acceptance = value.get('acceptance')
    fail_if(type(acceptance) is not list or not 1 <= len(acceptance) <= 1000, 'acceptance criteria required')
    for criterion in acceptance:
        _shape(criterion, {'id', 'text', 'critical'}, 'criterion')
        _id(criterion.get('id'), 'criterion ID')
        _text(criterion.get('text'), 'criterion text', 5000)
    fail_if(len(acceptance) != len({c['id'] for c in acceptance}), 'duplicate criterion ID')
    fail_if(any(type(c.get('critical')) is not bool for c in acceptance), 'critical flag must be boolean')
    reserved = {'con', 'prn', 'aux', 'nul', *(f'com{i}' for i in range(1, 10)), *(f'lpt{i}' for i in range(1, 10))}
    for name in fixtures:
        fail_if(any(any(c in part for c in '<>"|?*') or part.split('.')[0].casefold() in reserved for part in name.split('/')), 'nonportable fixture filename')
    return value


def check_run(value, profile, task):
    check_profile(profile)
    check_case(task)
    return _check_run(value, profile, task, fingerprint(profile), fingerprint(task))


def _check_run(value, profile, task, profile_sha, task_sha):
    """Check a receipt against already validated, fingerprinted experiment inputs."""
    _shape(value, RUN_FIELDS, 'run')
    fail_if(type(value.get('schema_version')) is not int or value['schema_version'] != 1, 'unsupported run schema')
    _id(value.get('id'), 'run ID')
    fail_if(value.get('task_id') != task['id'] or value.get('profile_id') != profile['id'], 'run target mismatch')
    fail_if(value.get('profile_sha256') != profile_sha, 'profile fingerprint mismatch')
    fail_if(value.get('case_sha256') != task_sha, 'case fingerprint mismatch')
    elapsed = value.get('elapsed_seconds')
    fail_if(type(elapsed) not in (int, float) or abs(elapsed) > 1e100 or not math.isfinite(elapsed) or elapsed < 0, 'invalid elapsed seconds')
    usage = value.get('usage')
    if usage is not None:
        _shape(usage, {'input_tokens', 'cached_input_tokens', 'output_tokens'}, 'usage')
        fail_if(any(type(usage.get(k)) is not int or usage[k] < 0 for k in ('input_tokens', 'cached_input_tokens', 'output_tokens')), 'invalid token count')
    if usage is not None:
        fail_if(usage['cached_input_tokens'] > usage['input_tokens'], 'cached input exceeds input tokens')
    _digest(value.get('trace_sha256'), 'trace')
    checks = value.get('checks')
    fail_if(type(checks) is not list or len(checks) > 1000, 'invalid check receipts')
    for check in checks:
        _shape(check, {'id', 'status', 'detail'}, 'check')
        _id(check.get('id'), 'check ID')
        fail_if(check.get('status') not in ('pass', 'fail', 'blocked', 'skipped'), 'invalid check status')
        _text(check.get('detail'), 'check detail', 5000)
    fail_if(len(checks) != len({c['id'] for c in checks}), 'duplicate check ID')
    expected = {c['id'] for c in task['acceptance']}
    fail_if({c['id'] for c in checks} - expected, 'unknown check requirement')
    fail_if(type(value.get('status')) is not str or value.get('status') not in STATUSES, 'invalid run status')
    if value['status'] == 'pass':
        fail_if({c['id'] for c in checks} != expected or any(c['status'] != 'pass' for c in checks), 'pass requires all acceptance checks')
    if value['status'] != 'pass':
        _text(value.get('reason'), 'nonpassing run reason', 5000)
    try:
        timestamp = datetime.fromisoformat(value.get('started_at', ''))
    except (TypeError, ValueError) as exc:
        raise CerError('invalid execution timestamp') from exc
    fail_if(timestamp.utcoffset() is None, 'execution timestamp requires timezone')
    fail_if(type(value.get('seed')) is not int or not 0 <= value['seed'] < 2**63, 'invalid trial seed')
    fail_if(type(value.get('replicate')) is not int or not 0 <= value['replicate'] <= 1000, 'invalid replicate')
    return value


def fingerprint(value):
    """Identify a JSON value without depending on mapping insertion order."""
    return hashlib.sha256(dump(value).encode('utf-8')).hexdigest()


def load_document(path, maximum=8 * 1024 * 1024):
    with path.open('rb') as stream:
        raw = stream.read(maximum + 1)
    fail_if(len(raw) > maximum, 'trial evidence exceeds input size limit')
    try:
        return parse_json(raw.decode('utf-8'))
    except UnicodeError as error:
        raise CerError('trial evidence must use UTF-8') from error


def check_runs(rows, profiles, cases):
    fail_if(type(rows) is not list or not 1 <= len(rows) <= 10000, 'runs must contain 1 to 10000 records')
    fail_if(type(profiles) is not list or not profiles or type(cases) is not list or not cases, 'profile and case arrays required')
    for profile in profiles:
        check_profile(profile)
    for task in cases:
        check_case(task)
    fail_if(len(profiles) != len({p['id'] for p in profiles}), 'duplicate profile ID')
    fail_if(len(cases) != len({c['id'] for c in cases}), 'duplicate case ID')
    by_profile = {p['id']: p for p in profiles}
    by_case = {c['id']: c for c in cases}
    profile_hashes = {p['id']: fingerprint(p) for p in profiles}
    case_hashes = {c['id']: fingerprint(c) for c in cases}
    seen = set()
    for row in rows:
        _shape(row, RUN_FIELDS, 'run')
        _id(row.get('profile_id'), 'run profile ID')
        _id(row.get('task_id'), 'run case ID')
        fail_if(row.get('profile_id') not in by_profile or row.get('task_id') not in by_case,
                'run references unknown profile or case')
        _check_run(row, by_profile[row['profile_id']], by_case[row['task_id']],
                   profile_hashes[row['profile_id']], case_hashes[row['task_id']])
        fail_if(row['id'] in seen, 'duplicate run ID')
        seen.add(row['id'])
    return rows


def compatible_profiles(native, custom):
    check_profile(native)
    check_profile(custom)
    fail_if(native['cli_version'] != custom['cli_version'], 'comparison CLI version differs')
    fail_if(native['model'] != custom['model'], 'comparison model differs')
    fail_if(native['effort'] != custom['effort'], 'comparison effort differs')
    fail_if(set(native['tools']) != set(custom['tools']), 'comparison tools differs')
    fail_if(set(native['scopes']) != set(custom['scopes']), 'comparison scopes differs')
    fail_if(native['common_config_sha256'] != custom['common_config_sha256'], 'comparison common_config_sha256 differs')
    fail_if(native['workspace_sha256'] != custom['workspace_sha256'], 'comparison workspace_sha256 differs')
    first = {m['id']: m['sha256'] for m in native['catalog']}
    second = {m['id']: m['sha256'] for m in custom['catalog']}
    fail_if(first != second, 'canonical method instructions differ')
    fail_if(native['mode'] != 'native' or custom['mode'] != 'custom' or native['id'] == custom['id'], 'expected distinct native and custom profiles')
    return True


def compare(native, custom, cases, rows):
    compatible_profiles(native, custom)
    fail_if(type(cases) is not list or not cases, 'comparison cases required')
    for task in cases:
        check_case(task)
    fail_if(len(cases) != len({c['id'] for c in cases}), 'duplicate case ID')
    check_runs(rows, [native, custom], cases)
    expected = {c['id'] for c in cases}
    for profile in (native, custom):
        fail_if({r['task_id'] for r in rows if r['profile_id'] == profile['id']} != expected,
                'both arms must cover the same tasks')
    schedules = [{(r['task_id'], r['replicate'], r['seed']) for r in rows if r['profile_id'] == p['id']} for p in (native, custom)]
    fail_if(schedules[0] != schedules[1], 'replicate schedules differ')
    identities = [(r['profile_id'], r['task_id'], r['replicate']) for r in rows]
    fail_if(len(identities) != len(set(identities)), 'duplicate treatment replicate')
    result = {'schema_version': 1}
    mode_for = {p['id']: p['mode'] for p in (native, custom)}
    category_for = {task['id']: task['category'] for task in cases}
    arms = {mode: [] for mode in ('native', 'custom')}
    categories = {name: {mode: [] for mode in arms} for name in sorted(set(category_for.values()))}
    tasks = {task['id']: {mode: [] for mode in arms} for task in cases}
    for row in sorted(rows, key=lambda item: item['replicate']):
        mode = mode_for[row['profile_id']]
        arms[mode].append(row)
        categories[category_for[row['task_id']]][mode].append(row)
        tasks[row['task_id']][mode].append(row['status'])
    result['arms'] = {mode: summarize(values) for mode, values in arms.items()}
    result['categories'] = {
        category: {mode: summarize(values) for mode, values in groups.items()}
        for category, groups in categories.items()
    }
    result['completion_delta'] = result['arms']['custom']['completion_rate'] - result['arms']['native']['completion_rate']
    result['limits'] = 'Descriptive receipt consistency only; no semantic proof, significance test or causal superiority claim. Replicates are not independent tasks.'
    result['tasks'] = tasks
    result['input_sha256'] = {'native_profile': fingerprint(native), 'custom_profile': fingerprint(custom), 'cases': fingerprint(cases), 'runs': fingerprint(rows)}
    return result


def summarize(rows):
    passed = sum(r['status'] == 'pass' for r in rows)
    result = {'attempts': len(rows), 'passed': passed, 'completion_rate': passed / len(rows)}
    result['outcomes'] = {s: sum(r['status'] == s for r in rows) for s in sorted(STATUSES)}
    known = [r['usage'] for r in rows if r['usage'] is not None]
    result['usage'] = {k: sum(u[k] for u in known) for k in ('input_tokens', 'cached_input_tokens', 'output_tokens')}
    result['usage_missing'] = len(rows) - len(known)
    result['uncached_input_tokens'] = None if result['usage_missing'] else result['usage']['input_tokens'] - result['usage']['cached_input_tokens']
    result['input_tokens_per_success'] = result['usage']['input_tokens'] / passed if passed and not result['usage_missing'] else None
    result['latency'] = {'p50_seconds': statistics.median(r['elapsed_seconds'] for r in rows)}
    result['latency']['p95_seconds'] = nearest_rank([r['elapsed_seconds'] for r in rows], 0.95)
    result['latency']['quantile_method'] = 'nearest rank'
    return result


def nearest_rank(values, probability):
    fail_if(not values or not 0 < probability <= 1, 'invalid quantile input')
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * probability) - 1)]


def render(report):
    return dump(report)
