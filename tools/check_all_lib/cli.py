"""Command-line entry of the check-all module.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  EPILOG and main keep the exact argparse definitions, defaults,
messages, stderr prefixes and exit codes of the pre-split monolith.  The
scan call goes through `.dispatch.scan`; the no-documentation-tree
exception is the one raised by `.corpus_base` (same object the corpus
walk raises).
"""
import argparse
import json
import os
import sys
import traceback

import tests_helpers

from .corpus_base import _NoDocumentationTreeError, _core_root_doc_bases
from .dispatch import scan

EPILOG = """\
Rule coverage (mvp-interfaces.md §Compliance rules scanned):
  implemented (deterministic): rule-1 line-count, rule-2 changelog-existence,
  rule-4 cross-ref-anchors, rule-6 manifest-parity, naming/schema,
  link-integrity (docs→manifest hard fail; code→docs warn-only, --strict-links
  promotes; consensus sess-operator-surface-split O-3), guide-stale and
  manifest-source-drift (advisory verify-and-signal: manifest entry vs source
  frontmatter/file, never high — never-gating; consensus
  sess-fix-silent-routing / BLG-sess-doc-6), and engine-links (advisory warning:
  forbidden ../docs/ and draft/ link forms in draft/ + draft-pinned .engine/
  sources; frozen v1 engine exempt; consensus sess-fix-engine-links /
  documentation-rules §7.9), and tools-inventory (advisory medium: tools/README.md
  canonical table vs disk listing — ghost rows, unlisted executables; never high
  — never-gating; consensus sess-fix-tool-inventories), and ca3-skipguard
  (advisory medium: a task brief declaring `enable_clarification_pass: true`
  with no `ca3-clarify.jsonl` trace and no `ca3_skipped`/`ca3_skip_reason`
  line is a silently-skipped CA-3 pass — verify-and-signal, presence of
  documentation only, never high — never-gating; consensus
  sess-fix-ca3-skipguard / BLG-sess-doc-1), and wal-vs-guard
  (advisory medium: a session-active brief whose wal.jsonl lacks a complete
  pre/post starter-ritual pair is a silently-skipped Starter Ritual guard trace;
  verify-and-signal, never high — never-gating; consensus
  sess-v3-r3-guard-rails), and guarantee-marker (advisory PRESENCE-ONLY scanner for
  documentation-rules §7.10 Guarantee Enforceability Marking, ACTIVATED at
  consensus sess-v3-sel-2-markers (operator approve of packet B; consumer-event
  = first live-marker dogfood per operator Q2=C): verifies the §7.10 class
  token is present on the PRE-FLIGHT / WAL-actionability format lines and on
  Selector audit artifacts under sessions/, and warns on an (ME) token in a
  fallback-session Selector audit (no code executor — BLG-sess-sel-1 class,
  operator Q2=A). Does NOT validate class correctness (gated on the
  BLG-sess-sel-2 deterministic code consumer; presence-only precedent
  ca3-skipguard); never high — never-gating; consensus sess-v3-sel-1-closure
  / sess-v3-sel-2-markers / BLG-sess-sel-1), and controlled-file-deletion
   (advisory medium: manifest-tracked documents deleted on disk but still
   registered in docs-manifest.yaml — restore or regenerate; never high —
   never-gating; DOC-A-16), and audit-invariants (composite advisory medium:
   four sub-predicates under one group — sole audit engine (DOC-A-01), advisory
   pre-commit hook must exist + reference check_all.py + exit 0 (DOC-A-17,
   DOC-C-04), classify_bump.py read-only discipline (DOC-C-03), Documentation
   Worker skill never invokes git via subprocess (DOC-M-02); never high —
   never-gating), and host-boundary (advisory host/container boundary audit —
   five predicates: engine marker↔path, council generator marker outside
   .council/ (informational), council.yaml index↔disk, pins.log↔version.lock
   journal, managed-block minimum; silent without <root>/.council/, addressate
   is the local host operator; never high — never-gating; consensus
   sess-v4-docsep D7), and backlog-evidence-exists (advisory low: every
   - annotation:/- closed: line of backlog/project-backlog.md must cite real
   evidence carriers — git shas via `git cat-file -e` (sha256-prefix `<tok>..`
   exempt) and session paths/bare ids resolving on disk; silent without the
   backlog file or a non-git root; never high — never-gating; consensus
   sess-v5-d5-backlog-archaeology D5).
   NOT implemented: rule 3 (glossary terms) and rule 5 (abstraction
  consistency) are skill/AI-reserved judgments; this tool makes no claim to
  cover "rules 1-6".

Exit codes (computed over REPORTED findings after severity filter):
  0  clean — no reported findings.
  1  findings reported, none high.
  2  at least one high finding reported (critical) — OR — internal error
     (crash, unreadable corpus) / bad --rule token (distinguished on output).

--json emits one JSON object per line (EventSink-shaped: flat, no document
text): {"rule", "severity", "file", "description"}.

The DEFAULT human-readable format obeys the token contract with
tools/hooks/pre-commit: one finding per line as
`rule=<rule-id> severity=<sev> file=<path> <description>`
(the hook greps the literal `severity=high` in block mode); no document
text appears on the line.
"""

# Repository root = parent of tools/. From tools/check_all_lib/cli.py this is
# three dirnames up (the pre-split monolith computed the same value with two
# dirnames from tools/check_all.py).
DEFAULT_ROOT = os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))))

DESCRIPTION = ("Deterministic documentation compliance rule suite "
               "(rules 1, 2, 4, 6 + naming/schema). Rules 3 (glossary "
               "terms) and 5 (abstraction consistency) are skill/AI-"
               "reserved and NOT implemented here — coverage of "
               "'rules 1-6' is never claimed.")


def _build_parser():
    """argparse parser with the exact original prog/description/epilog
    and every option/default/help string (split helper for main)."""
    parser = argparse.ArgumentParser(
        prog="check_all.py",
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
    _add_rule_options(parser)
    return parser


def _add_rule_options(parser):
    """--rule / --strict / --strict-links / --core-root options (split
    helper for _build_parser; exact original help strings)."""
    parser.add_argument("--rule", action="append", dest="rules", metavar="ID",
                        help="restrict to a rule group (repeatable); default: all. "
                             "Note: changelog=rule-2, cross-ref=rule-4, "
                             "manifest-parity=rule-6")
    parser.add_argument("--strict", action="store_true",
                        help="report every finding regardless of severity "
                             "(equivalent to --severity warning)")
    parser.add_argument("--strict-links", action="store_true",
                        help="promote link-integrity code→docs warnings to "
                             "blocking (clean pre-merge runs); docs→manifest "
                             "findings are always blocking")
    parser.add_argument("--core-root", default=None, metavar="DIR",
                        help="second read-only resolution space: a reference token "
                             "that fails within the host corpus falls back to "
                             "<DIR>/docs/en/ (dual-root cross-resolution)")


def _validate_core_root(core_root):
    """(ok, message) for --core-root: must contain a docs/spec or docs/en
    directory (AC-5; Spec+Guide: dist 0.2.0 hosts ship docs/spec/,
    pre-migration hosts docs/en/)."""
    if core_root is None:
        return True, None
    if _core_root_doc_bases(core_root):
        return True, None
    message = (f"ERROR: {os.path.join(core_root, 'docs')}: no docs/spec or docs/en "
               f"directory under --core-root "
               f"{core_root!r}")
    return False, message


def _run_scan(root, args, core_root):
    """(findings, rc) after running the scan with the three exact exception
    handlers of the original main (ValueError / no-tree / fail-loud)."""
    try:
        return scan(root, rules=args.rules, strict_links=args.strict_links,
                    core_root=core_root), None
    except ValueError as exc:  # bad --rule token: usage error
        print(f"ERROR: {exc}", file=sys.stderr)
        return None, 2
    except _NoDocumentationTreeError as exc:
        # No docs/ tree at all: clean exit with informative message, no traceback.
        print(f"check_all: INTERNAL ERROR: {exc}", file=sys.stderr)
        return None, 2
    except Exception:
        print("check_all: INTERNAL ERROR (fail-loud per contract). Corpus at "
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
    # Hint lines sorted by severity (high → medium → low → warning),
    # each carrying the stable token contract.
    for f in reported:
        print(f"rule={f['rule']} severity={f['severity']} "
              f"file={f['file']} {f['description']}")


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)
    root = args.root or DEFAULT_ROOT
    ok, message = _validate_core_root(args.core_root)
    if not ok:
        print(message, file=sys.stderr)
        return 2
    findings, rc = _run_scan(root, args, args.core_root)
    if rc is not None:
        return rc
    reported = _filter_reported(findings, args)
    rc = _exit_code(reported)
    if args.json:
        _print_json(reported)
    else:
        _print_human(reported)
    return rc
