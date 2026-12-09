"""J's final fixed Sol exercise; G's runner remains unchanged."""
import argparse
import json
from pathlib import Path
from g_qualification import non_elevated
from pubharness.core import Hold
from pubharness import qualification_j as h

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--operator', required=True, choices=['Will'])
    p.add_argument('--directory', default=str(h.WORKSPACE))
    p.add_argument('--allow-live', action='store_true')
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('freeze'); sub.add_parser('execute'); sub.add_parser('inspect')
    r = sub.add_parser('report'); r.add_argument('--semantic-reviews')
    args = p.parse_args(); non_elevated(); directory = h.directory_only(Path(args.directory))
    if args.command == 'freeze': return h.freeze(directory)
    if args.command == 'execute':
        if not args.allow_live: raise Hold('H live execution flag required')
        return h.execute(directory)
    if args.command == 'inspect': return h.unseal(directory)
    return h.report(directory, args.semantic_reviews)

if __name__ == '__main__':
    try: print(json.dumps(main(), ensure_ascii=False, indent=2))
    except Hold as exc:
        print(json.dumps({'status': 'hold', 'reason': str(exc), 'production_enabled': False}))
        raise SystemExit(2)
