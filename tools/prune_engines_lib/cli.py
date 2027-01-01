"""CLI entry: arg parsing and the prune flow (collect → keep rules → apply/dry-run)."""
from __future__ import annotations

import argparse
import os
import shutil
import sys

from prune_engines_lib.candidates import collect_candidates, select_to_prune
from prune_engines_lib.journal import write_journal
from prune_engines_lib.sources import utc_now_iso


def parse_args():
    parser = argparse.ArgumentParser(
        description="Prune stale engine dirs under ROOT/.engine/ "
                    "(dry-run by default).")
    parser.add_argument("--root", required=True, help="Repository root.")
    parser.add_argument("--apply", action="store_true",
                        help="Actually delete (default: dry-run).")
    parser.add_argument("--keep", type=int, default=1,
                        help="Number of newest engines to keep (floor: 1).")
    parser.add_argument("--keep-name", action="append", default=[],
                        metavar="NAME",
                        help="Engine dir name to always keep (repeatable).")
    return parser.parse_args()


def _apply_prunes(engine_root, to_prune, effective_keep):
    """Journal once (append-only file under .engine/, consensus D6), then delete."""
    timestamp = utc_now_iso()
    write_journal(engine_root, to_prune, effective_keep, timestamp)
    for name, _ in to_prune:
        shutil.rmtree(os.path.join(engine_root, name))


def main():
    args = parse_args()
    root = args.root
    engine_root = os.path.join(root, ".engine")

    # Silent exit if .engine/ absent
    if not os.path.isdir(engine_root):
        sys.exit(0)

    # Collect candidates: dirs with DIST-SOURCE
    candidates = collect_candidates(engine_root)

    # Determine kept set
    keep_names = set(args.keep_name)
    newest_keep = max(1, args.keep)  # floor: at least 1 survives
    to_prune = select_to_prune(candidates, root, newest_keep, keep_names)

    # Execute
    if args.apply and to_prune:
        _apply_prunes(engine_root, to_prune, newest_keep)
    elif not args.apply:
        # Dry-run: print each deletion, write nothing
        for name, _ in to_prune:
            print(f"would prune: {name}", flush=True)

    sys.exit(0)