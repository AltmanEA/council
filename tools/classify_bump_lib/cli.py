"""CLI behind the ``classify-bump`` facade (exact pre-split flags, help
strings, messages, exit codes; every function ≤30 code lines)."""
from __future__ import annotations

import argparse
import json
import os
import sys

from classify_bump_lib.classifier import classify
from classify_bump_lib.constants import HELP, LOG_REL
from classify_bump_lib.decisions import _append_log
from classify_bump_lib.errors import ClassifyError
from classify_bump_lib.reporting import report
from classify_bump_lib.textio import _read_text, _repo_root


def _print_human(result: dict) -> None:
    """Deterministic human-readable classification output."""
    kind_or_verdict = result.get("kind") or result["verdict"]
    print(f"id: {result['id']}")
    print(f"verdict: {kind_or_verdict}"
          + (" (ambiguous)" if result["ambiguous"] else ""))
    print("rules_triggered: " + (", ".join(result["rules_triggered"]) or "none"))
    for w in result["warnings"]:
        print(f"warning: {w}")
    if result["escalation"] is not None:
        print("ESCALATION (documentation-rules §6 format):")
        for option in result["escalation"]["options"]:
            print(f"  {option}")
        print(f"  recommendation: {result['escalation']['recommendation']}")


def _build_parser() -> argparse.ArgumentParser:
    """Argument parser with the exact pre-split flags/help/defaults/prog."""
    parser = argparse.ArgumentParser(prog="classify_bump.py", description=HELP)
    parser.add_argument("--id", help="manifest document id (resolved via "
                                     "gen_manifest.build_entries)")
    parser.add_argument("--candidate",
                        help="path to the FULL candidate document text, or - "
                             "for stdin (required unless --report)")
    parser.add_argument("--root", default=_repo_root(),
                        help="repository root (default: parent of tools/)")
    parser.add_argument("--json", action="store_true", dest="json_mode",
                        help="emit exactly one JSON object on stdout "
                             "(fixed keys; no timestamp)")
    parser.add_argument("--log", default=None,
                        help="JSONL decision log path (default: "
                             "<root>/tools/state/classify_log.jsonl)")
    parser.add_argument("--no-log", action="store_true", dest="no_log",
                        help="suppress the JSONL decision log entry")
    parser.add_argument("--report", action="store_true",
                        help="gate mode: summarize the log, exit 3 when the "
                             "escalation rate exceeds the HCD threshold")
    return parser


def _log_path(args) -> str:
    """--log path, else <root>/tools/state/classify_log.jsonl (LOG_REL)."""
    return args.log or os.path.join(args.root, *LOG_REL.split(os.sep))


def _read_candidate(args):
    """Candidate text: stdin for ``-``, newline-preserving file read
    otherwise; (None, 2) + stderr message on a read error."""
    if args.candidate == "-":
        return sys.stdin.read(), None
    try:
        return _read_text(args.candidate), None
    except OSError as exc:
        print(f"ERROR: cannot read candidate {args.candidate!r}: {exc}",
              file=sys.stderr)
        return None, 2


def _classify_or_refuse(args, candidate_text: str):
    """classify() with ClassifyError mapped to stderr ``ERROR: <msg>`` + 2."""
    try:
        return classify(args.root, args.id, candidate_text), None
    except ClassifyError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return None, 2


def _emit(result, json_mode: bool) -> None:
    """One JSON object (sorted keys) or the human-readable form on stdout."""
    if json_mode:
        print(json.dumps(result, sort_keys=True, ensure_ascii=False))
    else:
        _print_human(result)


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)
    log_path = _log_path(args)

    if args.report:
        return report(log_path, json_mode=args.json_mode)

    if not args.id or not args.candidate:
        print("ERROR: --id and --candidate are required (except --report mode)",
              file=sys.stderr)
        return 2
    candidate_text, rc = _read_candidate(args)
    if rc is not None:
        return rc

    result, rc = _classify_or_refuse(args, candidate_text)
    if rc is not None:
        return rc

    # Write decision log only for non-skipped classifications that changed.
    # Log-write OSError propagates fail-loud (parked observation, preserved).
    if result["verdict"] not in ("none", "skipped-guide") and not args.no_log:
        _append_log(log_path, result)

    _emit(result, args.json_mode)
    return 0