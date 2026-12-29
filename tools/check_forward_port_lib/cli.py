"""CLI surface (argparse + entry point) for the check-forward-port module.

Behaviour-preserving split of the pre-split monolith's ``parse_args`` and
``main`` into cohesive helpers (each ≤30 code lines): exact parser
description/help/defaults, message wording, check order (base/branch refs,
HEAD, source, base..source range, then per-fix-commit trailer / premise-shift
/ content checks) and the final ``sys.exit(0)`` are unchanged. Argparse
usage errors exit 2 via ``CheckErrorParser`` (not caught); audit errors
print ``ERROR: <msg>`` to stdout and exit 0 via ``_error``.
"""
from __future__ import annotations

import argparse
import os
import sys

from check_forward_port_lib.gitops import (
    _is_valid_commit_ref,
    _parse_commit_body,
    _run,
    build_added_lines,
    find_backport_commits,
    get_fix_commits,
)
from check_forward_port_lib.rules import check_content, check_premise_shift


class CheckErrorParser(argparse.ArgumentParser):
    """Argparse subclass that prefixes errors with 'check_forward_port: '."""

    def error(self, message):
        """Override to produce 'check_forward_port: <message>' on stderr."""
        self.exit(2, "check_forward_port: error: %s\n" % message)


def _error(msg):
    """Print ERROR line to stdout and exit 0."""
    print("ERROR: " + msg, flush=True)
    sys.exit(0)


def _add_audit_arguments(parser):
    """Attach the audit CLI arguments (verbatim from the monolith)."""
    parser.add_argument(
        "--base", required=True,
        help="Starting-point ref (e.g. v1-stable).",
    )
    parser.add_argument(
        "--branch", required=True,
        help="Branch ref to audit backports on (e.g. v2-dev).",
    )
    parser.add_argument(
        "--path", required=True,
        help="Source-side directory prefix (e.g. fallback/).",
    )
    parser.add_argument(
        "--source", default="HEAD",
        help="Source ref to enumerate fix commits from (default: HEAD).",
    )
    parser.add_argument(
        "--against", default=None,
        help="Branch-side directory prefix for content search (default: --path).",
    )
    parser.add_argument(
        "--root", default=None,
        help="Git repository root (default: cwd).",
    )
    parser.add_argument(
        "--min-len", type=int, default=10,
        help="Minimum stripped line length for content check (default: 10).",
    )


def parse_args():
    parser = CheckErrorParser(
        description="Forward-port / premise-shift audit.",
    )
    _add_audit_arguments(parser)
    return parser.parse_args()


def _validate_repo(args, root):
    """Audit-layer preflight: refs, non-empty repo, source — exit 0 on error."""
    # Verify we can resolve base and branch as commit refs
    for ref, label in [(args.base, "base"), (args.branch, "branch")]:
        if not _is_valid_commit_ref(ref, root):
            _error("unresolvable " + label + " '" + ref + "'")

    # Check if repo has commits
    out = _run(["git", "rev-parse", "HEAD"], cwd=root)
    if out.returncode != 0:
        _error("empty repository")

    # Also verify source resolves
    if not _is_valid_commit_ref(args.source, root):
        _error("unresolvable source '" + args.source + "'")


def _fix_findings(args, sha, root, against, min_len):
    """Findings for one fix commit: trailer, premise-shift, content."""
    sha8 = sha[:8]
    sha_prefix = sha[:7]

    # Get fix commit subject
    subject, _ = _parse_commit_body(sha, root)
    if not subject:
        subject = sha8

    # 1. Trailer check — find backport commits on branch via body search
    backports = find_backport_commits(args.branch, sha, sha_prefix, root)

    if not backports:
        return ["MISSING-TRAILER " + sha8 + " " + subject]

    # 2. Premise-shift check on every backport commit body
    findings = []
    for bp_sha, bp_subject in backports:
        _, bp_body = _parse_commit_body(bp_sha, root)
        if not check_premise_shift(bp_body):
            bp_sha8 = bp_sha[:8]
            findings.append("BAD-PREMISE-SHIFT " + bp_sha8)

    # 3. Content check — added lines must appear in branch --against tree
    add_lines = build_added_lines(sha, args.path, root, min_len)

    if add_lines:
        all_present, missing_count = check_content(
            add_lines, args.branch, against, root, min_len)
        if not all_present:
            findings.append("MISSING-CONTENT " + sha8 + " " +
                            str(missing_count) + " missing lines")

    return findings


def main():
    args = parse_args()

    root = args.root or os.getcwd()
    against = args.against if args.against else args.path
    min_len = args.min_len

    _validate_repo(args, root)

    # Get fix commits
    fix_shas = get_fix_commits(args.base, args.source, args.path, root)
    if fix_shas is None:
        _error("unable to resolve base..source range")

    findings = []
    for sha in fix_shas:
        findings.extend(_fix_findings(args, sha, root, against, min_len))

    for f in findings:
        print(f, flush=True)

    sys.exit(0)