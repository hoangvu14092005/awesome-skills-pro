"""Command-line surface for the Codex skill and release maintainers."""
import argparse
import os
import subprocess
import sys
from pathlib import Path
from zipfile import BadZipFile

from . import evaluation, experiment, graph, package, research, runtime, screening, state
from .core import ROOT, CerError, contract, dump, fail_if, load
from .registry import route


def command(sub, name, execute, **parser_options):
    parser = sub.add_parser(name, **parser_options)
    parser.set_defaults(execute=execute)
    return parser


def selector(parser, coordinator=True):
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--task", required=True)
    if coordinator:
        parser.add_argument("--session", default=os.environ.get("CODEX_SESSION_ID"))


def state_args(sub):
    create = command(sub, "init", lambda a: state.create(a.workspace, a.task, a.mode, a.goal,
                     a.constraint, load(a.criteria), a.session, a.next_action))
    selector(create)
    create.add_argument("--mode", required=True)
    create.add_argument("--goal", required=True)
    create.add_argument("--criteria", required=True, type=Path, help="JSON requirement array")
    create.add_argument("--constraint", action="append", default=[])
    create.add_argument("--next-action", required=True)
    show = command(sub, "show", lambda a: state.read(a.workspace, a.task))
    selector(show, coordinator=False)
    resume = command(sub, "resume", lambda a: state.read(a.workspace, a.task, True, require_session(a)))
    selector(resume)
    context = command(sub, "context", lambda a: state.context(a.workspace, a.task, require_session(a)))
    selector(context)
    migrate = command(sub, "migrate", lambda a: state.migrate(a.workspace, a.task, require_session(a)))
    selector(migrate)
    update = command(sub, "update", update_state)
    selector(update)
    update.add_argument("--generation", type=int, required=True)
    update.add_argument("--input", dest="inputs", nargs=2, action="append", default=[], metavar=("KIND", "PATH"))
    update.add_argument("--output", dest="outputs", nargs=2, action="append", default=[], metavar=("KIND", "PATH"))
    update.add_argument("--evidence", action="append", default=[], type=Path, help="one JSON evidence object")
    update.add_argument("--criteria", type=Path)
    blocker = update.add_mutually_exclusive_group()
    blocker.add_argument("--blocker", dest="blockers", action="append")
    blocker.add_argument("--clear-blockers", dest="blockers", action="store_const", const=[])
    update.add_argument("--next-action")
    update.add_argument("--advance", action="store_true")
    update.add_argument("--refresh-revision", action="store_true")
    update.add_argument("--transfer", metavar="NEW_SESSION")


def require_session(opts):
    fail_if(not opts.session, "provide the coordinator session as --session or CODEX_SESSION_ID")
    return opts.session


def update_state(opts):
    if opts.criteria is not None:
        opts.criteria = load(opts.criteria)
        fail_if(not isinstance(opts.criteria, list), "acceptance criteria must be a JSON array")
    opts.evidence = [load(path) for path in opts.evidence]
    return state.mutate(opts.workspace, opts.task, require_session(opts), opts.generation, opts)


def depth(operand):
    count = int(operand)
    if not 0 <= count <= 20:
        raise argparse.ArgumentTypeError("depth must be between 0 and 20")
    return count


def check_contract(opts):
    value = contract(opts.name, load(opts.path))
    if opts.name in ("claims", "research-handoff"):
        state.validate_claims(value["claims"])
    return {"status": "pass", "contract": opts.name}


def parser_for_cli():
    parser = argparse.ArgumentParser(prog="cer", description="Codex Engineering Research utilities")
    sub = parser.add_subparsers(required=True)
    command(sub, "setup", lambda _: runtime.setup())
    doctor = command(sub, "doctor", lambda a: runtime.doctor(a.probe_network, a.check_auth),
                     allow_abbrev=False)
    doctor.add_argument("--probe-network", action="store_true")
    doctor.add_argument("--check-auth", action="store_true")
    routing = command(sub, "route", lambda a: route(a.mode, a.stage, a.use, a.short))
    routing.add_argument("--mode")
    routing.add_argument("--stage")
    routing.add_argument("--use", action="append", default=[])
    routing.add_argument("--short", action="store_true")
    state_args(sub.add_parser("state").add_subparsers(required=True))
    contract_cmd = command(sub, "contract", check_contract)
    contract_cmd.add_argument("name", choices=package.CONTRACTS)
    contract_cmd.add_argument("path", type=Path)
    indexing = sub.add_parser("graph").add_subparsers(required=True)
    build_index = command(indexing, "build", lambda a: graph.build(a.workspace, a.task, a.output,
                          tuple(a.source_root or ["src"])))
    selector(build_index, coordinator=False)
    build_index.add_argument("--output", required=True)
    build_index.add_argument("--source-root", action="append")
    query = command(indexing, "query", lambda a: graph.query(a.workspace, a.task, a.index,
                    a.target, a.direction, a.depth))
    selector(query, coordinator=False)
    query.add_argument("--index", required=True)
    query.add_argument("--target", required=True)
    query.add_argument("--direction", choices=("impact", "dependencies"), default="impact")
    query.add_argument("--depth", type=depth, default=2)
    discovery = command(sub, "discover", lambda a: research.discover(a.topic, a.start, a.end,
                        a.provider or list(research.PROVIDERS), a.limit))
    discovery.add_argument("topic")
    discovery.add_argument("--start", required=True)
    discovery.add_argument("--end", required=True)
    discovery.add_argument("--provider", action="append", choices=research.PROVIDERS)
    discovery.add_argument("--limit", type=int, default=5)
    screen = command(sub, "screen", lambda a: screening.screen(
        screening.load_rows(a.corpus), screening.load_rows(a.decisions), a.reviews))
    screen.add_argument("corpus", type=Path)
    screen.add_argument("decisions", type=Path)
    screen.add_argument("--reviews", type=int, choices=(1, 2), default=2)
    compare = command(sub, "evaluate", lambda a: evaluation.evaluate(
        a.baseline, a.candidate, a.direction, a.min_effect, a.seed, a.resamples))
    compare.add_argument("baseline", type=Path)
    compare.add_argument("candidate", type=Path)
    compare.add_argument("--direction", choices=("higher", "lower"), default="higher")
    compare.add_argument("--min-effect", type=float, default=0.0)
    compare.add_argument("--seed", type=int, default=42)
    compare.add_argument("--resamples", type=int, default=1000)
    trial = command(sub, "experiment-smoke", lambda a: experiment.smoke(a.seed))
    trial.add_argument("--seed", type=int, default=42)
    validate = command(sub, "validate", lambda a: {"version": package.validate_root(ROOT, not a.artifact, a.manifest_schema)[0],
                       "status": "pass"})
    validate.add_argument("--artifact", action="store_true")
    validate.add_argument("--manifest-schema", type=Path, help="validate against a local copy of the official schema")
    build = command(sub, "build", lambda a: package.build(output=a.output))
    build.add_argument("--output", type=Path)
    verify = command(sub, "verify-archive", lambda a: package.verify_archive(a.archive, a.extract_to))
    verify.add_argument("archive", type=Path)
    verify.add_argument("--extract-to", required=True, type=Path)
    upstreams = sub.add_parser("upstreams").add_subparsers(required=True)
    check = command(upstreams, "check", lambda a: package.check_upstreams(ROOT, a.remote, a.audit_dir))
    choice = check.add_mutually_exclusive_group()
    choice.add_argument("--remote", action="store_true")
    choice.add_argument("--audit-dir", type=Path, help="explicit reference-only Git object cache")
    update = command(upstreams, "sync", lambda a: package.sync(ROOT, a.repository, a.revision,
                     a.license_note, a.apply))
    update.add_argument("repository")
    update.add_argument("--revision", required=True)
    update.add_argument("--license-note")
    update.add_argument("--apply", action="store_true")
    return parser


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = parser_for_cli().parse_args(argv)
    try:
        sys.stdout.write(dump(args.execute(args)))
        return 0
    except (CerError, ValueError, LookupError, OSError, BadZipFile, subprocess.SubprocessError) as exc:
        print(f"cer: {exc}", file=sys.stderr)
        return 2
