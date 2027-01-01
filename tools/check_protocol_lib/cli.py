"""Command-line entry of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  EPILOG and main keep the argparse definitions, defaults, messages,
stderr prefixes and exit codes of the pre-split monolith (the document
corpus options --core-root and --strict-links belong to the separate
document audit engine).
"""
import argparse
import json
import os
import sys
import traceback

import tests_helpers

from .dispatch import scan

EPILOG = """\
Protocol compliance rule suite (Council-workspace groups):
  implemented (deterministic advisory/never-gating unless noted):
  backlog-schema (advisory validation of backlog/project-backlog.md),
  engine-links (advisory warning: forbidden ../docs/ and draft/ link forms in
  draft/ + draft-pinned .engine/ sources; frozen v1 engine exempt),
  tools-inventory (advisory medium: tools/README.md canonical table vs disk
  listing — ghost rows, unlisted executables),
  ca3-skipguard (advisory medium: a task brief declaring
  `enable_clarification_pass: true` with no ca3 trace and no ca3_skipped/
  ca3_skip_reason line), wal-vs-guard (advisory medium: session-active brief
  without a complete starter-ritual pair in wal.jsonl; closure balance; hash
  anchor; kickoff-hash presence), guarantee-marker (advisory presence-only
  scanner for the council-workspace §Guarantee Enforceability Marking class
  token), brief-header (advisory medium: Provenance-header sanity check of
  sessions/<id>/task-brief*.md), review-language-compliance (advisory low:
  presence-only regex scan of sessions/*/review-*.md), knowledge-parity
  (advisory medium/low: knowledge facet↔manifest parity + web trail/queue),
  host-boundary (advisory host/container boundary audit over <root>/.council/),
  backlog-evidence-exists (advisory low: evidence carriers of
  backlog/project-backlog.md exist).
  The documentation-domain groups (line-count, changelog, cross-ref,
  manifest-parity, naming, schema, link-integrity, guide-stale,
  manifest-source-drift, controlled-file-deletion, audit-invariants) are
  owned by the separate document audit engine (boundary:document-audit-engine,
  council-docs tools/check_docs.py).

Exit codes (computed over REPORTED findings after severity filter):
  0  clean — no reported findings.
  1  findings reported, none high.
  2  at least one high finding reported (critical) — OR — internal error
     (crash) / bad --rule token (distinguished on output).

--json emits one JSON object per line (EventSink-shaped: flat, no document
text): {"rule", "severity", "file", "description"}.

The DEFAULT human-readable format obeys the token contract with the
pre-commit hook: one finding per line as
`rule=<rule-id> severity=<sev> file=<path> <description>`
(the hook greps the literal `severity=high` in block mode); no document
text appears on the line.
"""

# Repository root = parent of tools/. From tools/check_protocol_lib/cli.py this
# is three dirnames up.
DEFAULT_ROOT = os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))))

DESCRIPTION = ("Deterministic Council-workspace/protocol compliance rule suite "
               "(advisory, never gating). Document-domain rules live in the "
               "separate document audit engine (check_docs.py).")


def _build_parser():
    """argparse parser with the exact original prog/description/epilog
    and every option/default/help string (split helper for main)."""
    parser = argparse.ArgumentParser(
        prog="check_protocol.py",
        description=DESCRIPTION,
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--root", default=None,
                        help="repository root (default: parent of tools/)")
    parser.add_argument("--json", action="store_true",
                        help="emit one JSON object per line: "
                             "{rule, severity, file, description} (EventSink-shaped)")
    parser.add_argument("--severity", choices=["low", "medium", "high", "warning"],
                        default="low", metavar="SEV",
                        help="minimum severity that is REPORTED (default: low; "
                             "medium/high reported, warnings hidden unless "
                             "asked via --strict or --severity warning)")
    parser.add_argument("--rule", action="append", dest="rules", metavar="ID",
                        help="restrict to a rule group (repeatable); default: all")
    parser.add_argument("--strict", action="store_true",
                        help="report every finding regardless of severity "
                             "(equivalent to --severity warning)")
    return parser


def _run_scan(root, args):
    """(findings, rc) after running the scan with the exact exception
    handlers of the original main (ValueError / fail-loud)."""
    try:
        return scan(root, rules=args.rules), None
    except ValueError as exc:  # bad --rule token: usage error
        print(f"ERROR: {exc}", file=sys.stderr)
        return None, 2
    except Exception:
        print("check_protocol: INTERNAL ERROR (fail-loud per contract). Corpus at "
              f"{root!r}. Remediation: fix the reported path (permissions, "
              "encoding, file-vs-directory) or file a validator bug report "
              "with the traceback below.", file=sys.stderr)
        traceback.print_exc()
        return None, 2


def _filter_reported(findings, args):
    """--severity means minimum REPORTED severity; --strict is equivalent
    to --severity warning (report all)."""
    min_reported = "warning" if args.strict else args.severity
    min_rank = tests_helpers.severity_rank(min_reported)
    return [f for f in findings
            if tests_helpers.severity_rank(f["severity"]) >= min_rank]


def _exit_code(reported):
    """Exit code computed over REPORTED findings only."""
    has_high = any(f["severity"] == "high" for f in reported)
    if has_high:
        return 2
    if reported:
        return 1
    return 0


def _print_json(reported):
    """One JSON object per line (EventSink-shaped: flat, no document text)."""
    for f in reported:
        print(json.dumps({"rule": f["rule"], "severity": f["severity"],
                          "file": f["file"], "description": f["description"]},
                         ensure_ascii=False))


def _print_human(reported):
    """Human rendering per frozen audit contract §4: header line(s) based
    on high severity, then hint lines with the stable token contract.
    Clean: no output at all (silent when clean)."""
    if not reported:
        return
    n_high = sum(1 for f in reported if f["severity"] == "high")
    if n_high:
        print(f"\U0001f6a8 critical: {n_high}")
    print(f"\u26a0 findings: {len(reported)}")
    for f in reported:
        print(f"rule={f['rule']} severity={f['severity']} "
              f"file={f['file']} {f['description']}")


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)
    root = args.root or DEFAULT_ROOT
    findings, rc = _run_scan(root, args)
    if rc is not None:
        return rc
    reported = _filter_reported(findings, args)
    rc = _exit_code(reported)
    if args.json:
        _print_json(reported)
    else:
        _print_human(reported)
    return rc
