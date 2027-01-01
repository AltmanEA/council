"""CLI surface (argparse + entry point) for the check-gate-preflight module.

Behaviour-preserving split of the pre-split monolith's ``parse_args`` and
``main``: exact parser description/help/defaults, the single verdict line
(exact wording incl. the ``→`` fix hint, ``flush=True``) and the final
``sys.exit(exit_code)`` are unchanged. Argparse usage errors exit 2 via
argparse itself (not caught).
"""
from __future__ import annotations

import argparse
import sys

from check_gate_preflight_lib.checks import check_gate_preflight


def parse_args():
    parser = argparse.ArgumentParser(
        description="Blocking gate-workflow pre-flight link check "
                    "(exit 0/1).",
    )
    parser.add_argument(
        "--engine-dir", default=None,
        help="Materialized engine directory containing DIST-SOURCE (the pin "
             "the arbiter consumes). Required for a real gate run; absent → "
             "MISSING.",
    )
    parser.add_argument(
        "--root", default=None,
        help="Git repository root for resolving docs/spec/ refs (default: "
             "cwd).",
    )
    return parser.parse_args()


def _verdict_line(verdict, detail):
    if verdict == "OK":
        return "preflight-links: OK"
    if verdict == "SKIPPED":
        return f"preflight-links: SKIPPED | {detail}"
    if verdict == "MISSING":
        return f"preflight-links: MISSING | {detail}"
    return ("preflight-links: BROKEN " + detail +
            " → fix: rewrite to sibling/spec form, regenerate via "
            "gen_engine.sh, re-run")


def main():
    args = parse_args()
    verdict, detail, code = check_gate_preflight(args.engine_dir, args.root)
    print(_verdict_line(verdict, detail), flush=True)
    sys.exit(code)