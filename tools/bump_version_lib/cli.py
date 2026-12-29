"""CLI behind the ``bump-version`` facade.

Flags, defaults, help texts, refusal wording, and exit codes are preserved
verbatim from the pre-change ``tools/bump_version.py``. ``--root`` defaults to
the repository root = parent of ``tools/``, computed from this module's file
location (independent of the internal package depth).
"""
from __future__ import annotations

import argparse
import os
import sys

from bump_version_lib.errors import BumpError
from bump_version_lib.execute import execute, report
from bump_version_lib.plan import build_plan

HELP = ("Record a version bump for one document across frontmatter, changelog, "
        "and manifest (Stage D). Exit codes: 0 = success or --dry-run; "
        "2 = usage/validation/precondition failure or rolled-back write.")


def repo_root() -> str:
    """Repository root = parent of ``tools/``; derived from this module's
    location (``tools/bump_version_lib/cli.py`` -> three dirnames up) so it is
    independent of the internal module depth."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bump_version.py", description=HELP)
    parser.add_argument("--id", required=True,
                        help="manifest document id (resolved via gen_manifest.build_entries)")
    parser.add_argument("--kind", required=True, choices=("patch", "minor", "major"),
                        help="bump kind, chosen by the caller (AI proposes, algorithm records)")
    parser.add_argument("--note", required=True,
                        help="verbatim operator wording, written verbatim into the changelog entry")
    parser.add_argument("--root", default=repo_root(),
                        help="repository root (default: parent of tools/)")
    parser.add_argument("--dry-run", action="store_true", dest="dry_run",
                        help="print the plan (versions, paths, changelog line); zero filesystem changes")
    return parser


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)
    if not args.note.strip():
        print("ERROR: --note must be non-empty", file=sys.stderr)
        return 2
    try:
        plan = build_plan(args.root, args.id, args.kind, args.note)
    except BumpError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.dry_run:
        report(plan, dry=True)
        return 0
    return execute(plan)