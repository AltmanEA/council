"""backlog-evidence-exists advisory of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  Advisory evidence-existence scan of backlog entries (consensus
sess-v5-d5-backlog-archaeology D5; class F1 — an entry citing a proof
carrier that never existed).  Exact messages/indexes copied verbatim
from the pre-split monolith.  Read-only subprocess git plumbing in
tools/ is permitted (DOC-M-02 class).
"""
import os
import re
import subprocess

from .finding import _finding

BE_RULE = "backlog-evidence-exists"
_BE_SHA_RE = re.compile(r"(?<![0-9a-fA-F])[0-9a-f]{7,40}(?![0-9a-fA-F])")
_BE_SESSION_PATH_RE = re.compile(r"(?:archive/)?sessions/[A-Za-z0-9._/-]+")
_BE_BARE_ID_RE = re.compile(r"(?<![A-Za-z0-9_-])sess-[a-z0-9-]+")

_BACKLOG_REL = "backlog/project-backlog.md"


def _be_read_lines(root: str):
    """Backlog lines or None when the file is absent/unreadable (silent)."""
    try:
        with open(os.path.join(root, _BACKLOG_REL), encoding="utf-8") as fh:
            return fh.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return None


def _is_git_repo(root: str) -> bool:
    """True when git rev-parse --git-dir succeeds under *root* (split
    helper; OSError → False, sha sub-predicate goes quiet)."""
    try:
        probe = subprocess.run(["git", "rev-parse", "--git-dir"], cwd=root,
                               capture_output=True, text=True)
        return probe.returncode == 0
    except OSError:
        return False


def _sha_exists(root: str, tok: str) -> bool:
    """True when the git object exists (``git cat-file -e`` succeeded);
    OSError → False (probe failed, reported as absent)."""
    try:
        proc = subprocess.run(["git", "cat-file", "-e", tok], cwd=root,
                              capture_output=True)
    except OSError:
        return False
    return proc.returncode == 0


def _be_sha_findings(root: str, line: str, i: int, seen_shas: set,
                     is_git_repo: bool) -> list:
    """(1) git-sha tokens; '<tok>..' form = manifest sha256 prefixes,
    skipped.  Probed once per unique sha (split helper, exact message)."""
    findings = []
    for m in _BE_SHA_RE.finditer(line):
        if line[m.end():m.end() + 2].startswith(".."):
            continue
        tok = m.group(0)
        if tok in seen_shas:
            continue
        seen_shas.add(tok)
        if not is_git_repo:
            continue
        if not _sha_exists(root, tok):
            findings.append(_finding(
                BE_RULE, "low", _BACKLOG_REL,
                f"[sha] line {i}: git object '{tok}' absent — cited "
                "commit sha does not exist (`git cat-file -e` failed)"))
    return findings


def _be_path_findings(root: str, line: str, i: int) -> list:
    """(2a) explicit sessions paths must exist relative to <root>;
    (2b) bare sess-ids outside any explicit path on the same line
    (split helper; containment by MATCH span: bare ids inside a path
    token are never separate findings; exact messages)."""
    findings = []
    spans = []
    for m in _BE_SESSION_PATH_RE.finditer(line):
        tok = m.group(0).rstrip(".,;:)`")  # trailing punctuation isn't part of a path
        spans.append((m.start(), m.end()))
        if not os.path.exists(os.path.join(root, *tok.split("/"))):
            findings.append(_finding(
                BE_RULE, "low", _BACKLOG_REL,
                f"[session-path] line {i}: session path '{tok}' does not "
                "exist under the repository root"))
    for bm in _BE_BARE_ID_RE.finditer(line):
        if any(s <= bm.start() < e for s, e in spans):
            continue
        sid = bm.group(0).rstrip(".,;)")
        if not (os.path.exists(os.path.join(root, "sessions", sid))
                or os.path.exists(os.path.join(root, "archive", "sessions", sid))):
            findings.append(_finding(
                BE_RULE, "low", _BACKLOG_REL,
                f"[session-id] line {i}: bare session id '{sid}' resolves "
                "neither under sessions/ nor archive/sessions/"))
    return findings


def check_backlog_evidence_exists(root: str) -> list:
    """Advisory evidence-existence scan of backlog entries (consensus
    sess-v5-d5-backlog-archaeology D5; class F1 — an entry citing a proof
    carrier that never existed). For every ``- annotation:``/``- closed:``
    line of ``backlog/project-backlog.md``: (1) git-sha tokens are probed
    once per unique sha via ``git cat-file -e``; (2) explicit
    ``(archive/)?sessions/...`` paths and bare ``sess-…`` ids must resolve on
    disk. Silent without the backlog file or in a non-git root (the sha
    sub-predicate goes quiet there; the path sub-predicate keeps working);
    low only — never-gating."""
    findings: list = []
    lines = _be_read_lines(root)
    if lines is None:
        return findings
    is_git_repo = _is_git_repo(root)
    seen_shas = set()
    for i, line in enumerate(lines):
        if not re.search(r"- (?:annotation|closed):", line):
            continue
        findings.extend(_be_sha_findings(
            root, line, i, seen_shas, is_git_repo))
        findings.extend(_be_path_findings(root, line, i))
    return findings