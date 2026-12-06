"""Read-only maintainer CLI for validating supplied skill-trial evidence."""
import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from cer import trial_audit as audit
from cer.core import CerError, dump


def main(argv=None):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    profile = commands.add_parser('validate-profile', allow_abbrev=False)
    profile.add_argument('profile', type=Path)
    task = commands.add_parser('validate-case', allow_abbrev=False)
    task.add_argument('case', type=Path)
    receipt = commands.add_parser('validate-run', allow_abbrev=False)
    for name in ('profile', 'case', 'run'):
        receipt.add_argument(name, type=Path)
    compare = commands.add_parser('compare', allow_abbrev=False)
    for name in ('native', 'custom', 'cases', 'runs'):
        compare.add_argument(name, type=Path)
    # CLI_PARSERS
    args = parser.parse_args(argv)
    try:
        if args.command == 'validate-profile':
            audit.check_profile(audit.load_document(args.profile))
            result = {'status': 'pass', 'kind': 'profile'}
        elif args.command == 'validate-case':
            audit.check_case(audit.load_document(args.case))
            result = {'status': 'pass', 'kind': 'case'}
        elif args.command == 'validate-run':
            audit.check_run(audit.load_document(args.run), audit.load_document(args.profile), audit.load_document(args.case))
            result = {'status': 'pass', 'kind': 'run'}
        elif args.command == 'compare':
            result = audit.compare(*[audit.load_document(getattr(args, n)) for n in ('native', 'custom', 'cases', 'runs')])
        # CLI_HANDLERS
        sys.stdout.write(dump(result))
        return 0
    except (CerError, ValueError, OSError, LookupError) as error:
        print(f'trial-audit: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
