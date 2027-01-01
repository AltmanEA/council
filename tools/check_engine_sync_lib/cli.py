"""CLI surface (argparse + entry point) for the check-engine-sync module.

Behaviour-preserving split of the pre-split monolith's ``parse_args`` and
``main`` into cohesive helpers (each ≤30 code lines): exact parser
description/help/defaults, the two output lines, message wording, decision
order (including the duplicate ``engine_dir_v1_exempt`` call — parked
observation, behaviour identical) and the final ``sys.exit(exit_code)`` are
unchanged. Argparse usage errors exit 2 via argparse itself (not caught).
"""
from __future__ import annotations

import argparse
import os
import sys

from check_engine_sync_lib.dist_source import engine_dir_v1_exempt
from check_engine_sync_lib.links import check_engine_links
from check_engine_sync_lib.sync import check_engine_sync


def parse_args():
    parser = argparse.ArgumentParser(
        description="Advisory engine-pin consistency check.",
    )
    parser.add_argument(
        "--engine-dir", default=None,
        help="Engine directory containing DIST-SOURCE.",
    )
    parser.add_argument(
        "--ref", default="v1-latest",
        help="Git ref to resolve against (default: v1-latest).",
    )
    parser.add_argument(
        "--root", default=None,
        help="Git repository root (default: cwd).",
    )
    return parser.parse_args()


def _links_line(args, root):
    """Advisory engine-links line (never-gating), mirroring the monolith.

    Pass-1 the materialized engine tree, pass-2 the draft/ working copy
    (consensus sess-fix-engine-links C-4). A v1/anchor-pinned engine is
    exempt (REC-1, consensus sess-fix-gate-preflight-links): frozen
    operational history legitimately carries ../docs refs, so reporting
    them is false-positive noise — surface SKIPPED instead. Exit code is
    never affected by this line. In auto-pick mode (no --engine-dir) the
    SKIPPED branches are guarded off and the else branch scans
    check_engine_links(None, root) — draft/ only."""
    if args.engine_dir and not os.path.isdir(args.engine_dir):
        return (f"engine-links: SKIPPED | engine dir absent: "
                f"{args.engine_dir}")
    if args.engine_dir and engine_dir_v1_exempt(args.engine_dir)[0]:
        tag = engine_dir_v1_exempt(args.engine_dir)[1]
        return f"engine-links: SKIPPED | v1 exempt (tag={tag})"
    broken = check_engine_links(args.engine_dir, root or os.getcwd())
    if broken:
        return (f"engine-links: BROKEN {len(broken)} | " +
                "; ".join(broken[:5]))
    return "engine-links: OK"


def _links_lines(args, root):
    """The two output lines: engine-sync verdict plus advisory links line.

    The second line is ALWAYS printed (monolith parity): with no explicit
    --engine-dir the links line still runs, scanning <root>/draft only."""
    engine_dir = args.engine_dir
    ref = args.ref

    verdict, details, exit_code = check_engine_sync(engine_dir, ref, root)
    lines = [f"engine-sync: {verdict} | {details}"]
    lines.append(_links_line(args, root))
    return lines, exit_code


def main():
    args = parse_args()
    lines, exit_code = _links_lines(args, args.root)
    for line in lines:
        print(line, flush=True)
    sys.exit(exit_code)