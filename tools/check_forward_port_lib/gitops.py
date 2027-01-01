"""Subprocess helpers and read-only git queries for the check-forward-port module.

Verbatim behaviour from the pre-split monolith ``tools/check_forward_port.py``:
git failures degrade to ``None``/``[]``/``set()`` — never raised, never a
misleading default (each failure path is the monolith's own).
"""
from __future__ import annotations

import subprocess

from check_forward_port_lib.constants import _MARKDOWN_SYNTAX


def _run(cmd, cwd=None, check=False):
    """Run a command; return CompletedProcess."""
    return subprocess.run(
        cmd, capture_output=True, text=True, cwd=cwd, check=check,
    )


def _is_valid_commit_ref(ref, root):
    """Check if ref resolves to a valid commit in the repo."""
    out = _run(["git", "rev-parse", ref + "^{commit}"], cwd=root)
    return out.returncode == 0


def _parse_commit_body(sha, root):
    """Parse a commit object into (subject, body_lines) tuple."""
    out = _run(["git", "cat-file", "-p", sha], cwd=root)
    if out.returncode != 0:
        return None, []
    lines = out.stdout.splitlines()
    # First line is the commit header
    subject = ""
    body_start = 0
    for i, line in enumerate(lines):
        if line.startswith("tree "):
            # Header lines: tree, parent, author, committer
            body_start = i + 1
            # Subject is the first non-header line (after empty separator)
            for j in range(i + 1, len(lines)):
                if lines[j] == "":
                    body_start = j + 1
                    break
            break
    # Extract subject (first line of body)
    body_lines = lines[body_start:]
    if body_lines:
        subject = body_lines[0]
        body_lines = body_lines[1:]  # skip subject for trailer checks
    return subject, body_lines


def get_fix_commits(base, source, path, root):
    """Return list of SHA strings from git log, newest first."""
    out = _run(["git", "log", "--format=%H",
                base + ".." + source, "--", path],
               cwd=root)
    if out.returncode != 0:
        return None
    shas = out.stdout.strip().splitlines()
    return shas if shas else []


def find_backport_commits(branch, sha, sha_prefix, root):
    """Find backport commits on branch referencing *sha* via backport-of trailer.

    Returns list of (commit_sha, subject) tuples.
    We get all commits on the branch and filter by their body for backport-of.
    """
    # Get all commit hashes on the branch
    out = _run(["git", "log", branch, "--format=%H"], cwd=root)
    if out.returncode != 0:
        return []

    shas = out.stdout.strip().splitlines()
    result = []
    for csha in shas:
        subject, body_lines = _parse_commit_body(csha, root)
        if subject is None:
            continue
        for bl in body_lines:
            if bl.startswith("backport-of: "):
                val = bl[len("backport-of: "):]
                if val == sha or val[:7] == sha_prefix:
                    result.append((csha, subject))
                    break
    return result


def get_branch_files(branch, against, root):
    """Return set of file paths under --against on the branch."""
    out = _run(["git", "ls-tree", "-r", "--name-only",
                branch, "--", against], cwd=root)
    if out.returncode != 0:
        return set()
    files = out.stdout.strip().splitlines()
    return set(f for f in files if f)


def get_file_lines(branch, path, root):
    """Return stripped lines of a file as it exists in branch tree."""
    out = _run(["git", "show", branch + ":" + path], cwd=root)
    if out.returncode != 0:
        return set()
    return set(l.rstrip() for l in out.stdout.splitlines())


def build_added_lines(sha, path, root, min_len):
    """Extract content-worthy added lines from a fix commit."""
    out = _run(["git", "show", sha, "--", path], cwd=root)
    if out.returncode != 0:
        return []
    add_lines = []
    for line in out.stdout.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            stripped = line[1:].strip()
            if len(stripped) < min_len:
                continue
            if _MARKDOWN_SYNTAX.match(stripped):
                continue
            add_lines.append(stripped)
    return add_lines