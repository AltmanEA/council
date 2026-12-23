#!/usr/bin/env python3
"""Deterministic documentation compliance rule suite (Stage B, plan
sess-doc-reliability-algo). Full-scan over <root>/docs/en per the consensus
decision. stdlib + PyYAML only, Python 3.11+.

Controlled-file-deletion (DOC-A-16): detects git-tracked deletions of
manifest-registered documents — medium, never high. DOC-M-02 allows
subprocess.run on git here; tools/ itself is exempt from the skill's
no-git restriction (consensus sess-docs-rules-exemptions).
Audit-invariants (DOC-A-01/A-17/C-03/M-02): composite advisory check
covering sole audit engine, pre-commit hook wiring, classify_bump read-only,
and Documentation Worker skill no-git discipline — medium ceiling, never high.

Implements the deterministic subset of the compliance rules listed in
`docs/en/documenter-service/mvp-interfaces.md` §Compliance rules scanned:
per that list's closing sentence, "Rules 3 (glossary terms) and 5
(abstraction consistency) remain skill/AI-reserved judgments; rules 1, 2, 4,
6 and the naming/schema checks are deterministic". This module implements
ONLY the deterministic side:

  rule-1  line-count           high    content lines <= 200 per doc
                                          (formula: tests_helpers.content_line_count)
  rule-2  changelog-existence  delegated to docmeta.validate
                                          (changelog-path-missing / changelog-path-location)
  rule-4  cross-ref-anchors    file references: high when a referenced
                                          docs/en file is missing; LOW
                                          `exempt-reference` when the token sits
                                          in implementation territory (AGENTS.md
                                          §1.6: root *.md, fallback/, .agents/)
                                          anchors (#fragment): medium
                                          §Name refs: see resolver posture
                                          (high / medium / low by context)
  rule-6  manifest-parity      high "manifest-drift" (regenerate-and-diff via
                                          gen_manifest, byte-compare) + high
                                          "orphan" (docs/en file absent from
                                          generated entries, not covered by an
                                          allow_non_index_paths parent index)
  naming  documentation-rules §7.1       high    kebab-case folders under docs/en,
                                          index.md convention unless
                                          allow_non_index_paths
  schema  docmeta.validate     native   frontmatter schema, version-format,
                                          last-modified-deprecated, unknown-key,
                                          references-non-index
  link-integrity (CI guard, consensus sess-operator-surface-split O-3):
          docs→manifest        high    a docs/spec (or docs/guide) document references a
                                          docs/... path that does not exist or is
                                          not registered in docs-manifest.yaml
                                          (hard fail — ADR-003 precedent for a
                                          prose invariant enforced by CI)
          code→docs            warning comments/docstrings under scanned package
                                          dirs (LINK_INTEGRITY_CODE_DIRS; empty
                                          since the 2026-11-19 reconstruction)
                                          referencing a missing/unregistered docs/
                                          path: WARN-ONLY by contract (worktree
                                          drift must not block legitimate
                                          changesets); --strict-links promotes
                                          these to blocking for clean pre-merge
                                          runs

  core-root resolution (--core-root C): when a docs reference token fails to
                                          resolve within the audited host corpus,
                                          the tool falls back to <C>/docs/spec/
                                          (Spec+Guide) or <C>/docs/en/ (legacy)
                                          as a second, read-only resolution space.
                                          Core files are never merged into the
                                          host corpus (no parity/orphan checks
                                          on them).

NON-CLAIM (normative): rules 3 (glossary terms) and 5 (abstraction
consistency) are skill/AI-reserved and NOT implemented here. This tool NEVER
advertises coverage of "rules 1-6".

rule-4 resolver posture: pragmatic but tuned to keep the pre-commit gate
usable (alert fatigue drives operators to --no-verify). Relative paths
(`../x.md`, `x.md`) resolve against the containing FILE PATH first, then the
containing directory, then docs/en, then a corpus-unique basename; a
`<dir>/index.md`-style token also collapses to a flat `<dir>.md` sibling
(`error-management/index.md` -> `error-management.md`). §Name references
then resolve through a cascade: the *.md token immediately preceding the §
binds as the target file — hit against its headings/bold pseudo-headings
passes, miss is high "broken-anchor"; an implementation file
(AGENTS.md, fallback/, .agents/; AGENTS.md §1.6) is verified against that
real file and never exceeds LOW; otherwise the containing file and
canonical-id hints are checked, then a corpus-wide heading index — a unique
match passes, multiple matches yield LOW "ambiguous-section-reference"
(max 3 candidates), zero matches yield medium "unresolved-reference" (the
signal worth keeping); numeric §Names (§7.3, §2.2.3) are
implementation-style and never exceed LOW.

CLI:
  python3 tools/check_all.py [--root DIR] [--core-root DIR] [--json] [--severity low|medium|high|warning]
                             [--rule ID ...] [--strict] [--strict-links]

Exit codes:
  0  no reported findings (clean — silent when clean)
  1  reported findings present, none high-severity
  2  at least one high-severity reported (critical) — OR — internal error
     (crash, unreadable corpus), bad --rule token (fail loud, stderr has
     `check_all: INTERNAL ERROR` / `ERROR:` to distinguish from `🚨`).

--severity SEV sets the minimum severity that is REPORTED (default: low).
--strict is equivalent to --severity warning (report everything).

--json emits one JSON object per line (EventSink-shaped: flat, no document
text): {"rule", "severity", "file", "description"}.

The DEFAULT human-readable format obeys the token contract with
tools/hooks/pre-commit: one finding per line as
`rule=<rule-id> severity=<low|medium|high> file=<path> <description>`
(the hook greps the literal `severity=high` in block mode); no document
text appears on the line.
"""
from __future__ import annotations

import argparse
import ast
import calendar
import subprocess
import difflib
import io
import json
import os
import re
import sys
import tokenize
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import docmeta  # noqa: E402
import gen_manifest  # noqa: E402
import tests_helpers  # noqa: E402
from docmeta import DocMetaError, is_archived  # noqa: E402

__all__ = ["Finding", "scan", "main"]

#: Maximum content lines per document (documentation-rules §7.3).
LINE_LIMIT = 200

#: Archive path prefixes: documents under these prefixes are silently
#: excluded from every check pass (documenter-service §Archive, §Audit tool).
#: Single source of truth moved to docmeta.ARCHIVE_PREFIXES (extended with
#: `docs/archive/`, the retired RU mirror tree) so direct validate() callers
#: get the same surgical has_translation tolerance (consensus sess-v3-debt-sel5).
_ARCHIVE_PREFIXES = docmeta.ARCHIVE_PREFIXES

#: Docs-tree roots, in canonical resolution order (spec first, then guide,
#: then the legacy en tree; docs/ru retired 2026-11-27, spec-guide migration).
_DOC_ROOTS = ("docs/spec/", "docs/guide/", "docs/en/")


#: Known pin aliases — forbidden prefixes for engine/arbiter fields.
#: These are convenience shortcuts that must never appear in a brief header
#: value; every real pin uses a semver tag or draft@sha form (_canonical_re).
_KNOWN_PIN_ALIASES = {
    "v2-latest",  # v2 engine pin shortcut (sess-v2-engine-pin)
    "v1-latest",  # v1 engine pin shortcut
    "latest",     # generic latest pointer
    "master",     # default branch name
}

#: --rule group tokens -> concrete finding-rule names they enable.
_RULES_BY_GROUP = {
    "line-count": {"line-count"},
    "changelog": {"changelog-path-missing", "changelog-path-location"},
    "cross-ref": {"missing-reference", "broken-anchor", "unresolved-reference",
                  "ambiguous-section-reference", "exempt-reference"},
    "manifest-parity": {"manifest-drift", "orphan", "parity-skipped"},
    "naming": {"naming"},
    "link-integrity": {"docs-manifest-link", "code-docs-link"},
    "schema": {
        "frontmatter", "required-field", "version-format",
        "last-modified-deprecated", "unknown-key", "references-non-index",
    },
    "backlog-schema": {"backlog-id-format","backlog-id-duplicate",
                       "backlog-missing-field","backlog-hash-format",
                       "backlog-status-enum","backlog-severity-enum",
                       "backlog-subjects","backlog-field-length",
                       # check-9 active (consensus sess-v3-debt-t7) + check-10
                       # registered-but-inert stub (see check_backlog_schema).
                       "backlog-superseded-by","backlog-annotation-date-format"},
    "guide-stale": {"guide-stale"},
    "manifest-source-drift": {"manifest-source-drift"},
    "engine-links": {"engine-link-forbidden-form"},
    "tools-inventory": {"tools-inventory-drift"},
    "ca3-skipguard": {"ca3-skipguard"},
    "wal-vs-guard": {"wal-vs-guard"},
    "brief-header": {"brief-header"},
    # Registered stub — see check_guarantee_marker (empty predicate). Consensus
    # sess-v3-sel-1-closure / BLG-sess-sel-1; activation gated by BLG-sess-sel-2.
    "guarantee-marker": {"guarantee-marker"},
    # DOC-A-16: manifest-tracked docs deleted on disk but still registered.
    "controlled-file-deletion": {"controlled-file-deletion"},
    # Composite advisory: sole audit engine, pre-commit hook wiring,
    # classify_bump read-only discipline, skill no-git policy.
    "audit-invariants": {"audit-invariants"},
    # Composite advisory: review-language-compliance (advisory low — presence-only regex scan of sessions/*/review-*.md for unexplained sess-/BLG identifiers and >3-char all-caps acronyms lacking a Russian same-line gloss; never high, never-gating; consensus sess-v3-moddogfood-oplang D4).
    "review-language-compliance": {"review-language-compliance"},
    # Advisory medium/low: knowledge facet↔manifest parity + web trail/queue
    # (consensus sess-v5-role-knowledge-acquisition T4 P1/P2/cross-role +
    # sess-v5-role-knowledge-web-acquisition §5 W1/W2; never-gating, never high;
    # hardcoded glob knowledge/* — role directory names frozen by approve A4).
    "knowledge-parity": {"knowledge-facet-orphan", "knowledge-manifest-dangling",
                         "knowledge-facet-crossrole", "knowledge-web-trail-missing",
                         "knowledge-webqueue-jam", "knowledge-webqueue-aged"},
    # Composite advisory (consensus sess-v4-docsep D7 / AI-4): host/container
    # boundary audit — five predicates, addressate = local host operator
    # (Q1=A); silent without <root>/.council/; never high, never-gating.
    "host-boundary": {"host-boundary"},
    # Advisory low (consensus sess-v5-d5-backlog-archaeology D5): backlog
    # evidence carriers — cited git shas + session paths/ids must exist;
    # presence/evidence-only, never-gating.
    "backlog-evidence-exists": {"backlog-evidence-exists"},
}

#: Backwards-compatible alias for existing callers that reference RULE_GROUPS.
RULE_GROUPS = _RULES_BY_GROUP


def _parse_version(v):
    """Strip trailing ``-draft`` and parse major.minor.patch → tuple(int,int,int)|None."""
    if not isinstance(v, str):
        return None
    base = v[:-6] if v.endswith("-draft") else v
    try:
        parts = base.split(".")
        return tuple(int(p) for p in parts[:3])
    except (ValueError, TypeError):
        return None

_KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

# Reference patterns (rule-4). Names are self-descriptive.
_MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
_PATH_REF_RE = re.compile(
    r"(?<![\w/.-])(docs/(?:spec|guide|en|ru)/[\w./-]+\.md)(?![\w-])")
# §Name references: leading uppercase/digit token, then further Capitalized or
# dotted-numeric tokens; stops at lowercase prose, punctuation, brackets.
_SECTION_TOK_RE = re.compile(r"[A-Z0-9][\w&'’/.-]*(?:[ \t]+[A-Z0-9][\w&'’/.-]*)*")
_SECTION_REF_RE = re.compile(r"§[ \t]*")
_BACKTICK_REF_RE = re.compile(r"`([^`\s]+\.md)`")
_FENCE_RE = re.compile(r"^\s*(```|~~~)")
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->")

#: Same-line file detection for §Name context (rule-4 resolver): bare
#: backticked tokens (including the markdown-link form) and paths with or
#: without backticks — `docs/en/<...>.md`, `<dir>/<file>.md`, bare
#: `<file>.md`. Trailing punctuation is stripped before resolution;
#: http/mailto schemes and generic names (index.md) are rejected downstream.
_BACKTICK_TOKEN_RE = re.compile(r"`([^`\s]+)`")
_SAMELINE_PATH_RE = re.compile(
    r"(?<![\w/.-])((?:[\w.-]+/)*[\w.-]+\.md)(?![\w-])")

#: Bold pseudo-heading lead-ins `**Name:**` (the colon typically sits INSIDE
#: the closing asterisks in this corpus). Documents reference these in prose
#: (§Failure semantics, §Pre-audit gate, §Authority rule) but they are not
#: ATX headings. Captured text may contain a trailing colon; strip it.
_BOLD_LEAD_RE = re.compile(r"\*\*([^*\n:：]+?)\s*[:：]?\s*\*\*")

#: Bare file basenames that carry no targeting information on a reference
#: line (`index.md` alone says nothing about which document is meant).
_GENERIC_MD_NAMES = {"index.md", "readme.md"}

# ---------------------------------------------------------------------------
# link-integrity (consensus sess-operator-surface-split, O-3)
# ---------------------------------------------------------------------------

#: docs/... path token, anchored left on a non-path character so that prose
#: like `mvp-interfaces.md` is not mistaken for a path and `docs/en` inside
#: longer words is not partially matched. Shared by the docs side (markdown
#: body) and the code side (comments/docstrings).
_LINK_DOC_PATH_RE = re.compile(
    r"(?<![\w/.-])(docs/(?:spec|guide|en|ru)/[\w./-]+\.md)(?![\w-])")

#: Package directories whose Python comments/docstrings are scanned for
#: code→docs references. The Council service packages were deleted in the
#: 2026-11-19 reconstruction (sess-documenter-concept-revision); the list is
#: empty, so the code→docs pass is inert. Kept as an extension point.
LINK_INTEGRITY_CODE_DIRS = ()


def _registered_doc_paths(root: str) -> set:
    """Set of repo-relative docs paths registered in docs-manifest.yaml:
    every entry `path` (and ONLY `path`).

    Registration truth is the ON-DISK manifest (the published index agents
    read documentation through, AGENTS.md §1): a file that exists on disk but
    is absent from the manifest is unregistered — that is precisely the
    docs→manifest divergence O-3 targets (manifest drift itself is rule-6's
    high-severity territory). Returns None (skip) when the manifest is
    missing or unparsable, so link-integrity never fails closed on a
    condition it cannot judge."""
    disk = os.path.join(root, "docs-manifest.yaml")
    if not os.path.exists(disk):
        return None
    import yaml  # PyYAML: the only third-party import permitted in tools/
    try:
        with open(disk, encoding="utf-8") as fh:  # OSError -> exit 2 by main
            data = yaml.safe_load(fh)
    except yaml.YAMLError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("documents"), list):
        return None
    registered = set()
    for entry in data["documents"]:
        if not isinstance(entry, dict):
            continue
        if isinstance(entry.get("path"), str):
            registered.add(entry["path"])
    return registered





def _link_doc_findings(root: str, rel: str, text: str, registered,
                       core_texts: dict = None) -> list:
    """link-integrity docs-side findings for one markdown document body.

    A `docs/spec/...md` or `docs/guide/...md` token is unresolved when the file
    does not exist under root OR it exists but is not registered in the
    manifest (rule-6 covers EN orphans; this closes the gap for RU files and
    frontmatter-registered paths). When *core_texts* is provided (core-root
    mode), a token missing from the host but present there passes instead of
    producing a finding (AC-1). Fence-aware; HTML comments stripped via
    _visible_lines. High severity: docs→manifest is a hard-fail contract
    (O-3; ADR-003 precedent)."""
    findings = []
    for idx, line in _visible_lines(text.splitlines()):
        for m in _LINK_DOC_PATH_RE.finditer(line):
            token = m.group(1)
            exists_host = os.path.isfile(os.path.join(root, *token.split("/")))
            registered_ok = registered is not None and token in registered
            if exists_host and registered_ok:
                continue
            # Core-root fallback: file missing from host but available there passes (AC-1)
            if core_texts is not None and token in core_texts:
                continue
            findings.append(_finding(
                "docs-manifest-link", "high", rel,
                f"link-integrity docs→manifest: {token!r} on line {idx + 1} is "
                f"{'not a file under root' if not exists_host else 'not registered in docs-manifest.yaml'}"
                f" — hard fail (O-3, ADR-003 precedent)"))
    return findings


def _code_comment_texts(abs_path: str):
    """(line_no, text) pairs of comments and docstrings in a Python file.

    Comments come from tokenize (COMMENT tokens); docstrings from the AST via
    ast.get_docstring on every Module/ClassDef/FunctionDef/AsyncFunctionDef.
    SyntaxError → fall back to `#`-prefixed raw lines (the file is broken for
    other tools too; link-integrity must not crash the suite)."""
    try:
        with open(abs_path, "rb") as fh:
            src_bytes = fh.read()
        source = src_bytes.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    out = []
    try:
        toks = list(tokenize.tokenize(io.BytesIO(src_bytes).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        for i, line in enumerate(source.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("#"):
                out.append((i, line))
        return out
    for tok in toks:
        if tok.type == tokenize.COMMENT:
            out.append((tok.start[0], tok.string))
    try:
        tree = ast.parse(source, filename=abs_path)
    except SyntaxError:
        return out
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef,
                             ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = ast.get_docstring(node, clean=False)
            if doc:
                start = getattr(node, "lineno", 1)
                if isinstance(node, ast.Module):
                    start = 1
                for off, dline in enumerate(doc.splitlines()):
                    out.append((start + off, dline))
    return out


def check_link_integrity(corpus: "_Corpus", strict_links: bool = False) -> list:
    """link-integrity step (O-3, sess-operator-surface-split).

    docs→manifest (high, blocking): documents under docs/spec and docs/guide
    whose body references a docs/... path missing on disk or unregistered in
    docs-manifest.yaml. Manifest-registered paths pass; when the manifest
    cannot be built the docs side skips (medium parity-skipped) — frontmatter
    defects are rule-6's territory.

    code→docs (warning, non-blocking unless strict_links): comments and
    docstrings under LINK_INTEGRITY_CODE_DIRS referencing docs/... paths not
    registered in the manifest. Warn-only by contract: legitimate worktree
    drift must not block changesets; --strict-links promotes these for clean
    pre-merge runs (raising rank to 'low' keeps them out of the default
    blocking bar while making them visible to --strict and to the flag).
    """
    registered = _registered_doc_paths(corpus.root)
    findings = []

    # -- docs side --------------------------------------------------------
    if registered is None:
        findings.append(_finding(
            "parity-skipped", "medium", "docs-manifest.yaml",
            "link-integrity: skipped — docs-manifest.yaml is missing or "
            "unparsable, registration cannot be judged (manifest-drift from "
            "rule-6 owns the broken-manifest condition)"))
    else:
        for rel in corpus.docs:
            findings.extend(
                _link_doc_findings(corpus.root, rel, corpus.texts[rel], registered,
                                   core_texts=corpus._core_texts))

    # -- code side ---------------------------------------------------------
    # Unbuildable manifest → registration is unknown; skip instead of
    # flooding warnings (the parity-skipped finding above carries the signal).
    if registered is None:
        return findings
    # --strict-links promotes warn-only code→docs findings to high so they
    # block under the default severity_min; without the flag they are
    # genuine warnings (severity rank 0, never blocking under any threshold
    # except --strict, which already promotes everything).
    severity = "high" if strict_links else "warning"
    for pkg in LINK_INTEGRITY_CODE_DIRS:
        base = os.path.join(corpus.root, *pkg.split("/"))
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
            for name in sorted(filenames):
                if not name.endswith(".py"):
                    continue
                abs_path = os.path.join(dirpath, name)
                rel = os.path.relpath(abs_path, corpus.root).replace("\\", "/")
                for lineno, text in _code_comment_texts(abs_path):
                    for m in _LINK_DOC_PATH_RE.finditer(text):
                        token = m.group(1)
                        if token in registered:
                            continue
                        if os.path.isfile(os.path.join(corpus.root,
                                                        *token.split("/"))):
                            # exists on disk but unregistered is a manifest
                            # concern; for warn-only code refs, existence is
                            # enough to pass (worktree drift tolerance)
                            if strict_links:
                                findings.append(_finding(
                                    "code-docs-link", severity, rel,
                                    f"link-integrity code→docs: {token!r} on "
                                    f"line {lineno} exists but is not "
                                    f"registered in docs-manifest.yaml "
                                    f"(promoted by --strict-links)"))
                            continue
                        findings.append(_finding(
                            "code-docs-link", severity, rel,
                            f"link-integrity code→docs: {token!r} on line "
                            f"{lineno} does not exist under root (warn-only; "
                            f"--strict-links promotes to blocking)"))
    return findings


def _finding(rule: str, severity: str, file: str, description: str) -> dict:
    """EventSink-shaped finding: flat dict, required keys, no document text."""
    return {"rule": rule, "severity": severity, "file": file, "description": description}


def _core_root_resolve(core_root: str, token: str) -> str:
    """Resolve a docs reference *token* against the core root's documentation
    trees (``docs/spec/`` — Spec+Guide model — and legacy ``docs/en/``).

    Returns the relative path (e.g. ``docs/spec/foo/index.md``) if the file
    exists there, else ``None``.  Core lookups use only a direct relative path
    under a documentation root — no markdown-relative resolution, because core
    is read-only context (AC-3).
    """
    if token.startswith("docs/"):
        cands = [token]
    else:
        cands = ["docs/spec/" + token, "docs/en/" + token]
    for cand in cands:
        cand = cand.strip("/").removeprefix("./")
        abs_path = os.path.join(core_root, *cand.split("/"))
        if os.path.isfile(abs_path):
            return cand
        # Try index.md collapse: dir/index.md for a directory-style token
        if not cand.endswith("/index.md"):
            alt = cand + "/index.md"
            alt_path = os.path.join(core_root, *alt.split("/"))
            if os.path.isfile(alt_path):
                return alt
    return None


def _core_root_doc_bases(core_root: str) -> list:
    """Existing documentation bases under *core_root* (spec-first, then
    legacy en).  Empty list when neither exists."""
    bases = []
    for sub in ("spec", "en"):
        base = os.path.join(core_root, "docs", sub)
        if os.path.isdir(base):
            bases.append(base)
    return bases


class _NoDocumentationTreeError(Exception):
    """Raised when none of the expected documentation roots exist under --root.
    
    Handled by main() with a clean rc=2 exit and an error message (no traceback),
    per the internal-error handling contract: custom exception subclasses get
    their own stderr path that avoids traceback.print_exc.
    """


class _Corpus:
    """Whole-corpus scan context: files, parsed headers, heading indexes."""

    def __init__(self, root: str, core_root: str = None):
        self.root = root
        self.core_root = core_root     # Optional second read-only resolution space
        self.docs = []                 # relative paths, sorted, e.g. docs/en/x/index.md
        self.texts = {}                # rel -> text  (host ONLY)
        self.lines = {}                # rel -> splitlines  (host ONLY)
        self.headers = {}              # rel -> HeaderData (absent when parse failed, host only)
        self.parse_errors = {}         # rel -> DocMetaError reason  (host only)
        # Core resolution cache: rel -> text  (read-only, consult on miss from host)
        self._core_texts = {}          # rel -> text  (core docs/en files)
        self._core_headers = {}        # rel -> HeaderData  (core documents)
        self._slug_index = {}
        self._heading_index = {}    # rel -> [heading texts] (ATX only)
        self._hbold_index = {}      # rel -> [headings + bold pseudo-headings]
        self._impl_texts = {}       # root-level rel -> text (implementation files)
        self._impl_listed = False
        self._impl_files = set()
        self._heading_unique = None  # normalized -> {rel}; lazy corpus-wide index
        self._basename_unique = None  # basename -> {rel}; lazy corpus-wide index
        self._title_unique = None    # normalized -> {rel}; lazy H1 title index
        self._docs_roots = None      # first-segment directory names under docs/ trees
        self._core_doc_ids = None     # lazy-cached set of core frontmatter ids

        # Walk three documentation roots (missing roots silently skipped);
        # pattern: gen_manifest._walk — os.path.isdir guard, empty list returned.
        found_any = False
        for subdir in ("spec", "guide", "en"):
            base = os.path.join(root, "docs", subdir)
            if not os.path.isdir(base):
                continue
            found_any = True
            for dirpath, dirnames, filenames in os.walk(base):
                dirnames.sort()
                for name in sorted(filenames):
                    if name.endswith(".md"):
                        abs_path = os.path.join(dirpath, name)
                        rel = os.path.relpath(abs_path, root).replace("\\", "/")
                        if is_archived(rel):
                            continue
                        self.docs.append(rel)
        if not found_any:
            raise _NoDocumentationTreeError(
                f"no documentation tree found under {root!r} "
                f"(expected docs/spec/, docs/guide/, or docs/en/)")
        self.docs.sort()

        for rel in self.docs:
            abs_path = os.path.join(root, *rel.split("/"))
            with open(abs_path, encoding="utf-8") as fh:  # OSError -> exit 2
                text = fh.read()
            self.texts[rel] = text
            self.lines[rel] = text.splitlines()
            try:
                self.headers[rel] = docmeta.parse_header(text, filename=rel)
            except DocMetaError as exc:
                # Corpus condition, not a validator bug: reported as finding.
                self.parse_errors[rel] = exc.reason

        # -- core root: read-only resolution space (not merged into self.docs)
        # Spec+Guide model: the core corpus may live under docs/spec/ (dist
        # 0.2.0 hosts) or legacy docs/en/ (pre-migration hosts); both bases
        # are loaded when present.
        if core_root:
            bases = _core_root_doc_bases(core_root)
            if not bases:
                raise FileNotFoundError(
                    f"{os.path.join(core_root, 'docs')}: no docs/spec or docs/en "
                    f"directory under --core-root {core_root!r}")
            for core_base in bases:
                for dirpath, dirnames, filenames in os.walk(core_base):
                    dirnames.sort()
                    for name in sorted(filenames):
                        if name.endswith(".md"):
                            abs_path_c = os.path.join(dirpath, name)
                            rel_c = os.path.relpath(abs_path_c, core_root).replace("\\", "/")
                            if is_archived(rel_c):
                                continue
                            with open(abs_path_c, encoding="utf-8") as fh:  # OSError -> exit 2
                                ct = fh.read()
                            self._core_texts[rel_c] = ct
                            try:
                                self._core_headers[rel_c] = docmeta.parse_header(
                                    ct, filename=rel_c)
                            except DocMetaError:
                                pass  # core parse errors ignored

    # -- heading/anchor indexes ------------------------------------------------

    def slugs(self, rel: str) -> set:
        if rel not in self._slug_index:
            self._slug_index[rel] = {
                tests_helpers.slugify(t)
                for t in tests_helpers.heading_texts(self.lines.get(rel, []))
            }
        return self._slug_index[rel]

    def _file_lines(self, rel: str):
        """splitlines for a docs/en file or an implementation file (cached)."""
        if rel in self.lines:
            return self.lines[rel]
        text = self._impl_texts.get(rel)
        if text is None:
            abs_path = os.path.join(self.root, *rel.split("/"))
            if not os.path.isfile(abs_path):
                return None
            with open(abs_path, encoding="utf-8") as fh:  # OSError -> exit 2
                text = fh.read()
            self._impl_texts[rel] = text
        return text.splitlines()

    def heading_and_bold_texts(self, rel: str) -> list:
        """ATX headings plus bold pseudo-headings (`**Name:**` lead-ins).

        Used for §Name resolution: corpus documents use bold run-in leads as
        de-facto section markers (§Failure semantics, §Pre-audit gate), so
        matching them avoids false unresolved-reference noise. Slug/anchor
        checks keep using ATX headings only (slugs()).
        """
        if rel not in self._hbold_index:
            lines = self._file_lines(rel)
            texts = tests_helpers.heading_texts(lines) if lines else []
            in_fence = False
            for _i, line in enumerate(lines or []):
                stripped = line.strip()
                if stripped.startswith("```") or stripped.startswith("~~~"):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                for bm in _BOLD_LEAD_RE.finditer(line):
                    label = bm.group(1).strip()
                    if label:
                        texts.append(label)
            self._hbold_index[rel] = texts
        return self._hbold_index[rel]

    def _ensure_corpus_indexes(self):
        """Lazy corpus-wide indexes: token-normalized heading text -> files,
        basename -> files, H1 title -> files, and the set of first-segment
        directory names under docs/en (for prose hints like 'operator-ingress')."""
        if self._heading_unique is not None:
            return
        self._heading_unique = {}
        self._basename_unique = {}
        self._title_unique = {}
        self._docs_roots = set()
        for rel in self.docs:
            base = rel.rsplit("/", 1)[-1]
            self._basename_unique.setdefault(base, set()).add(rel)
            seg = rel.split("/")
            if len(seg) > 2:
                self._docs_roots.add(seg[2])
            for h in self.heading_and_bold_texts(rel):
                key = " ".join(self._hit_tokens(h.strip().strip("*_`")))
                if key:
                    self._heading_unique.setdefault(key, set()).add(rel)
            for line in self.lines[rel][:3]:
                if line.startswith("# "):
                    key = " ".join(self._hit_tokens(line[2:].strip()))
                    if key:
                        self._title_unique.setdefault(key, set()).add(rel)
                    break

    # -- reference resolution ---------------------------------------------------

    def is_implementation_file(self, rel: str) -> bool:
        """True for operational .md files outside docs/en that §refs point at:
        root-level files (AGENTS.md), fallback/, .agents/ (AGENTS.md §1.6).
        These are out of manifest scope: their §ref findings are LOW at most."""
        self._ensure_impl_files()
        return rel in self._impl_files

    def _ensure_impl_files(self):
        """Lazy list of implementation-file .md paths (AGENTS.md §1.6 roots):
        repository-root *.md plus everything under fallback/ and .agents/."""
        if self._impl_listed:
            return
        self._impl_listed = True
        self._impl_files = set()
        for name in sorted(os.listdir(self.root)):
            if name.endswith(".md") and os.path.isfile(
                    os.path.join(self.root, name)):
                self._impl_files.add(name)
        for sub in ("fallback", ".agents"):
            base = os.path.join(self.root, sub)
            for dirpath, dirnames, filenames in os.walk(base):
                dirnames.sort()
                for name in sorted(filenames):
                    if name.endswith(".md"):
                        abs_path = os.path.join(dirpath, name)
                        rel = os.path.relpath(abs_path, self.root).replace("\\", "/")
                        self._impl_files.add(rel)

    def _docs_candidates(self, token: str, source_rel: str) -> list:
        """Candidate docs paths for a file token, in order: containing-file-
        relative first (joined against the file path, so `../index.md` from
        `planned-architecture/layer-2.md` lands on `planned-architecture/index.md`),
        then directory-relative (markdown link semantics), then each docs-root
        relative (canonical identifier style, tried against docs/spec/,
        docs/guide/, docs/en/), then corpus-unique basename; additionally, a
        token ending in `/<name>/index.md` collapses to `/<name>.md` (a
        folder-style identifier for a flat same-name file, e.g.
        `error-management/index.md` -> `error-management.md`). Paths that
        escape every docs root (normpath outside the tree) are rejected."""
        token = token.strip().strip("/").removeprefix("./")
        cands = []

        def add(cand):
            cand = cand.replace("\\", "/")
            roots = [r for r in _DOC_ROOTS if cand.startswith(r)]
            for root in roots:
                if cand not in cands:
                    cands.append(cand)
                stem = cand[len(root):]
                flat = None
                if stem.endswith("/index.md"):
                    flat = root + stem[: -len("/index.md")] + ".md"
                elif stem.endswith("/README.md"):
                    flat = root + stem[: -len("/README.md")] + ".md"
                if flat and flat not in cands:
                    cands.append(flat)

        add(os.path.normpath(os.path.join(source_rel, token)))
        add(os.path.normpath(os.path.join(os.path.dirname(source_rel), token)))
        if token.startswith(_DOC_ROOTS):
            add(token)
        else:
            for root in _DOC_ROOTS:
                add(root + token)
        base = token.rsplit("/", 1)[-1]
        self._ensure_corpus_indexes()
        unique = self._basename_unique.get(base)
        if unique and len(unique) == 1:
            add(next(iter(unique)))
        return cands

    def _impl_candidates(self, token: str, source_rel: str) -> list:
        """Candidate implementation-file paths (repo-relative): repo-root
        first, then source-relative; corpus-unique basename restricted to the
        implementation roots (no cross-tree collisions with docs/en)."""
        token = token.strip().strip("/").removeprefix("./")
        cands = []
        for cand in (token, os.path.normpath(
                os.path.join(os.path.dirname(source_rel), token)).replace("\\", "/")):
            if cand.startswith("..") or not cand.endswith(".md"):
                continue
            if self.is_implementation_file(cand) and cand not in cands:
                cands.append(cand)
        return cands

    def in_impl_territory(self, token: str) -> bool:
        """True when token SITS in implementation-file territory (AGENTS.md
        §1.6: root-level *.md, fallback/, .agents/) — regardless of whether
        the file currently exists. Used to cap broken-reference findings to
        LOW `exempt-reference`: implementation files are deliberately outside
        docs/ (frozen or workspace-local, e.g. `fallback/index.md` absent in
        the dev workspace per AGENTS.md §1.8), so their unresolvability is
        permanent noise, not a live broken link. Accepted trade-off: a typo
        in a root-level *.md name yields LOW instead of HIGH."""
        token = token.strip().strip("/").removeprefix("./")
        return (token.startswith("fallback/") or token.startswith(".agents/")
                or ("/" not in token and token.endswith(".md")))

    def resolve_file(self, token: str, source_rel: str):
        """Resolve a file-reference token to a corpus-relative docs/en path.

        Accepted forms (in order): a path relative to the source file's own
        directory (markdown relative links, e.g. `../index.md`); repo-relative
        `docs/en/...`; a path relative to docs/en (canonical identifier style,
        e.g. `documenter-service/x.md`); a corpus-unique bare basename.
        Returns relative path if the file exists on disk, else None.

        When --core-root was provided and the host lookup fails, falls back
        to the core root's <core_root>/docs/en/ as a read-only resolution space.
        """
        token = token.strip().strip("/").removeprefix("./")
        for cand in self._docs_candidates(token, source_rel):
            abs_path = os.path.join(self.root, *cand.split("/"))
            if os.path.isfile(abs_path):
                return cand
        # Core fallback: try the token as a direct docs/en path under core_root
        if self.core_root:
            resolved_core = _core_root_resolve(self.core_root, token)
            if resolved_core:
                return resolved_core
        return None

    def exists_anywhere(self, token: str, source_rel: str) -> bool:
        """True when token resolves to an existing file ANYWHERE under root
        (docs/en-relative, source-relative, or an implementation file such as
        `fallback/index.md` or `.agents/skills/.../SKILL.md`, AGENTS.md §1.6)."""
        token = token.strip().strip("/").removeprefix("./")
        for cand in ((token,)
                     + tuple(root + token for root in _DOC_ROOTS)
                     + (os.path.normpath(os.path.join(os.path.dirname(source_rel), token)),)):
            abs_path = os.path.join(self.root, *cand.split("/"))
            if os.path.isfile(abs_path):
                return True
        return bool(self._impl_candidates(token, source_rel))

    def manifest_ids(self) -> set:
        """ids from the generated manifest (empty when the corpus fails to parse)."""
        entries, errors = gen_manifest.build_entries(self.root)
        if errors:
            return set()
        return {e["id"] for e in entries}

    def core_doc_ids(self) -> set:
        """ids from the core corpus (read-only resolution space), derived from
        front-matter ``id`` fields of every document under <core_root>/docs/spec/
        or <core_root>/docs/en/.

        Cached on first call so repeated queries are O(1). Returns an empty
        set when ``core_root`` was not provided."""
        if self._core_doc_ids is not None:
            return self._core_doc_ids
        if self.core_root is None:
            self._core_doc_ids = set()
            return self._core_doc_ids
        ids = set()
        for hdr in self._core_headers.values():
            try:
                iid = hdr.fields["id"]
            except KeyError:
                continue
            if isinstance(iid, str) and iid:
                ids.add(iid)
        self._core_doc_ids = ids
        return self._core_doc_ids

    # -- §Name resolution --------------------------------------------------------

    @staticmethod
    def _hit_tokens(text: str) -> list:
        """Comparison tokens for a heading/label/§Name: camelCase split, then
        lowercase word tokens with section numbers dropped ('2. Policy File'
        -> policy, file; 'SessionManifest' -> session, manifest) so joined
        and spaced spellings match each other."""
        spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text)
        toks = re.split(r"[^a-z0-9]+", spaced.lower())
        toks = [t for t in toks if t and not re.fullmatch(r"\d+(?:\.\d+)*", t)]
        return toks

    @staticmethod
    def _tokens_contain(short: list, long: list) -> bool:
        """True when `short` occurs in `long` as a contiguous token run."""
        n = len(short)
        if n == 0 or n > len(long):
            return False
        return any(long[i:i + n] == short for i in range(len(long) - n + 1))

    @classmethod
    def _name_hit(cls, raw: str, texts: list) -> bool:
        """True when raw resolves against heading/bold texts at token
        boundaries, in either direction as a contiguous run:
          * a heading occurs inside raw — trailing prose does not cause
            spurious misses (`§Field Reference in ...` hits 'Field Reference');
          * raw occurs inside a heading — the reference abbreviates it
            (`§Session` hits 'Session workspace convention',
            §Zero hits 'Zero silent defaults policy (ADR-002)');
          * slug equality either way;
          * numeric section match (§4.2 / §5 against numbered headings like
            `5. Resolved Conflicts`) — matters for numbered implementation
            files (AGENTS.md §1.7) and numbered specs (mvp-contract §5)."""
        rest = raw.strip()
        if not rest:
            return True  # nothing to match: conservative pass
        ntoks = cls._hit_tokens(rest)
        for h in texts:
            h_clean = h.strip().strip("*_`")
            if not h_clean:
                continue
            htks = cls._hit_tokens(h_clean)
            if not htks or not ntoks:
                continue
            if (cls._tokens_contain(htks, ntoks)
                    or cls._tokens_contain(ntoks, htks)
                    or tests_helpers.slugify(h_clean) == tests_helpers.slugify(rest)):
                return True
        m = re.match(r"(\d+(?:\.\d+)*)", rest)
        if m:
            num = m.group(1)
            for h in texts:
                hm = re.match(r"\s*(\d+(?:\.\d+)*)[.)]?\s", h)
                if hm and hm.group(1) == num:
                    return True
        return False

    def _bound_file_before(self, line: str, pos: int):
        """Token of the *.md file immediately preceding line[pos] (only
        backticks/punctuation/spaces/parens in between), or None. Used to
        distinguish 'file.md ..., §Name' (the § targets that file) from a
        line that merely mentions some file elsewhere."""
        m = re.search(r"([\w./-]+\.md)[`\s,;:()]*$", line[:pos])
        return m.group(1) if m else None

    def _ref_files_for_line(self, line: str, rel: str):
        """Same-line file detection for §Name context.

        Returns (named_files, impl_named):
          * named_files — resolvable docs-tree paths named on the line (paths
            with or without backticks, bare `<file>.md` included, trailing
            punctuation stripped, bare generic names like `index.md` skipped
            — a `<dir>/index.md` token carries targeting and is kept);
          * impl_named — resolvable implementation files (AGENTS.md,
            fallback/, .agents/) named on the line.
        """
        named, impl_named = [], []
        stripped_line = line.replace("`", "")
        tokens = []
        for m in _MD_LINK_RE.finditer(line):
            tokens.append(m.group(1).partition("#")[0])
        for m in _BACKTICK_TOKEN_RE.finditer(line):
            tokens.append(m.group(1))
        for m in _SAMELINE_PATH_RE.finditer(stripped_line):
            tokens.append(m.group(1))
        for tok in tokens:
            tok = tok.strip().strip("/").strip("`").rstrip(",.;:!?")
            tok = tok.rstrip(".,;:")
            if not tok.lower().endswith(".md"):
                continue
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", tok):
                continue  # external scheme (http:, mailto:)
            if ("/" not in tok
                    and tok.rsplit("/", 1)[-1] in _GENERIC_MD_NAMES):
                # bare `index.md` carries no targeting information; a
                # `<dir>/index.md` token does (canonical identifier form)
                # and must enter the named context
                continue
            resolved = self.resolve_file(tok, rel)
            if resolved:
                if resolved not in named:
                    named.append(resolved)
                continue
            impl = self._impl_candidates(tok, rel)
            if impl and impl[0] not in impl_named:
                impl_named.append(impl[0])
        return named, impl_named

    def _prose_hint_files(self, line: str) -> list:
        """Canonical ids mentioned on the line (bare or backticked), e.g.
        'protocol-core §Outcome-to-Transition' or '(`operator-ingress`)':
        tokens matching a first-level directory name under the docs trees
        (docs/spec/, docs/guide/, legacy docs/en/) resolve to that folder's
        index.md. Context hints only — never a missing-file signal."""
        self._ensure_corpus_indexes()
        if not self._docs_roots:
            return []
        out = []
        bare = _MD_LINK_RE.sub(" ", line)
        for tok in re.split(r"[^\w-]+", bare):
            if tok in self._docs_roots:
                for root in _DOC_ROOTS:
                    cand = f"{root}{tok}/index.md"
                    if cand not in out and os.path.isfile(
                            os.path.join(self.root, *cand.split("/"))):
                        out.append(cand)
        return out

    @staticmethod
    def _section_name(raw_after: str):
        """§Name to match: conservative token grammar (leading uppercase/digit
        token plus following Capitalized or dotted-numeric tokens) with
        punctuation-stopped continuation — 'Hash Store. ADR-010' stops at
        'Hash Store'. Returns None when nothing extractable (lowercase prose,
        e.g. '§ above') — such references pass conservatively."""
        tm = _SECTION_TOK_RE.match(raw_after.lstrip())
        if not tm:
            return None
        matched = tm.group(0)
        keep = []
        for part in re.split(r"([ \t]+)", matched):
            if part.strip() and re.search(r"[.,;:!?]$", part):
                keep.append(part.rstrip(".,;:!?"))
                break
            keep.append(part)
        name = "".join(keep).strip()
        return name or None

    def _match_name(self, name: str) -> set:
        """Corpus-wide files whose heading/bold pseudo-heading/H1 title
        contains the name's tokens as a contiguous run, or is itself
        contained in them ('Configuration Guide' -> 'Documenter
        Configuration Guide'; 'Zero' -> 'Zero silent defaults policy')."""
        self._ensure_corpus_indexes()
        ntoks = self._hit_tokens(name)
        if not ntoks:
            return set()
        files = set()
        for index in (self._heading_unique, self._title_unique):
            for k, fs in index.items():
                ktks = k.split()
                if (self._tokens_contain(ntoks, ktks)
                        or self._tokens_contain(ktks, ntoks)):
                    files |= fs
        return files

    def section_findings(self, rel: str, idx: int, line: str) -> list:
        """rule-4 §Name references for one line (resolver contract, see the
        rule-4 resolver-posture note in the module docstring):

        (b) the *.md token immediately preceding the § (only backticks,
            punctuation and spaces in between) binds as the target file:
            hit (headings + bold pseudo-headings) passes, miss is
            broken-anchor HIGH;
        (d) bound/line-named implementation file (AGENTS.md, fallback/,
            .agents/; AGENTS.md §1.6) -> hit passes, miss is LOW (never
            medium/high — out of manifest scope);
        (c) unbound: containing file + canonical-id prose hints first, then
            any *.md token mentioned elsewhere on the line; then a
            corpus-wide heading index — a non-empty match passes, multiple
            matches also yield LOW ambiguous-section-reference with
            candidates (max 3); zero matches yield medium
            unresolved-reference (the signal worth keeping).

        Numeric §Names (§7.3, §2.2.3) resolve only against numbered headings
        in the candidate context; unresolved numerics are LOW
        (implementation-style references, e.g. AGENTS.md conventions quoted
        in prose)."""
        out = []
        named, impl_named = self._ref_files_for_line(line, rel)
        prose = self._prose_hint_files(line)
        for m in _SECTION_REF_RE.finditer(line):
            raw_after = line[m.end():]
            name = self._section_name(raw_after)
            if name is None:
                continue  # nothing extractable: conservative pass
            numeric = bool(re.fullmatch(r"\d+(?:\.\d+)*", name))
            bound = self._bound_file_before(line, m.start())
            if bound:
                target = self.resolve_file(bound, rel)
                if target:
                    if self._name_hit(name,
                                      self.heading_and_bold_texts(target)):
                        continue
                    out.append(_finding(
                        "broken-anchor", "high", rel,
                        f"rule-4 cross-ref-anchors: §{name!r} on line {idx + 1} "
                        f"not found among headings of bound same-line file "
                        f"{target!r}"))
                    continue
                impl = self._impl_candidates(bound, rel)
                if impl:
                    if self._name_hit(name,
                                      self.heading_and_bold_texts(impl[0])):
                        continue
                    out.append(_finding(
                        "broken-anchor", "low", rel,
                        f"rule-4 cross-ref-anchors: §{name!r} on line {idx + 1} "
                        f"not found in implementation file {impl[0]} (AGENTS.md "
                        f"§1.6: out of manifest scope, LOW by contract)"))
                    continue
            cand = prose + [rel] + named + impl_named
            if any(self._name_hit(name, self.heading_and_bold_texts(c))
                   for c in cand):
                continue
            if numeric:
                out.append(_finding(
                    "unresolved-reference", "low", rel,
                    f"rule-4 cross-ref-anchors: numeric §{name} on line {idx + 1} "
                    f"matched no numbered heading in {', '.join(dict.fromkeys(cand))}; "
                    f"numeric section references are implementation-style, "
                    f"reported LOW"))
                continue
            matches = sorted(self._match_name(name))
            if len(matches) == 1:
                continue  # corpus-wide unique heading: resolve there, PASS
            if matches:
                shown = ", ".join(matches[:3])
                extra = "" if len(matches) <= 3 else " (+more)"
                out.append(_finding(
                    "ambiguous-section-reference", "low", rel,
                    f"rule-4 cross-ref-anchors: §{name!r} on line {idx + 1} is "
                    f"ambiguous — matched in {shown}{extra}; no file bound to "
                    f"the reference on the line"))
                continue
            out.append(_finding(
                "unresolved-reference", "medium", rel,
                f"rule-4 cross-ref-anchors: §{name!r} on line {idx + 1} matched no "
                f"heading corpus-wide (no file bound on the reference line); "
                f"unresolvable context is reported at medium (false positives "
                f"acceptable per design)"))
        return out


def _visible_lines(lines: list) -> list:
    """(index, line) pairs outside fenced code blocks and HTML comments."""
    out = []
    in_fence = False
    in_comment = False
    for i, line in enumerate(lines):
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        text = line
        if in_comment:
            if "-->" in text:
                text = text.split("-->", 1)[1]
                in_comment = False
            else:
                continue
        text = _HTML_COMMENT_RE.sub("", text)
        if "<!--" in text:
            text = text.split("<!--", 1)[0]
            in_comment = True
        out.append((i, text))
    return out


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------

def check_rule1_line_count(corpus: _Corpus) -> list:
    """rule-1 line-count (high): content lines <= 200, documentation-rules §7.3."""
    findings = []
    for rel in corpus.docs:
        n = tests_helpers.content_line_count(corpus.texts[rel])
        if n > LINE_LIMIT:
            findings.append(_finding(
                "line-count", "high", rel,
                f"rule-1 line-count: {n} content lines exceed the {LINE_LIMIT}-line "
                f"limit (documentation-rules §7.3) — split or condense"))
    return findings


def check_rule2_changelog(corpus: _Corpus) -> list:
    """rule-2 changelog-existence: delegated to docmeta.validate."""
    findings = []
    for rel, header in corpus.headers.items():
        for f in docmeta.validate(header, file=rel, root=corpus.root):
            if f["rule"] in ("changelog-path-missing", "changelog-path-location"):
                findings.append(f)
    return findings


def check_rule4_cross_refs(corpus: _Corpus) -> list:
    """rule-4 cross-ref-anchors (see module docstring for resolver posture)."""
    findings = []
    for rel in corpus.docs:
        for idx, line in _visible_lines(corpus.lines[rel]):
            findings.extend(_refs_from_line(corpus, rel, idx, line))
    # dedupe identical (rule, severity, file, description) tuples
    seen, deduped = set(), []
    for f in findings:
        key = (f["rule"], f["severity"], f["file"], f["description"])
        if key not in seen:
            seen.add(key)
            deduped.append(f)
    return deduped


def _refs_from_line(corpus: _Corpus, rel: str, idx: int, line: str) -> list:
    out = []

    # (a) markdown links [text](target)
    for m in _MD_LINK_RE.finditer(line):
        target = m.group(1)
        path_part, _, fragment = target.partition("#")
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", path_part):
            continue  # external scheme (http:, mailto:)
        if path_part:
            resolved = corpus.resolve_file(path_part, rel)
            if resolved is None:
                out.append(_finding(
                    "unresolved-reference", "medium", rel,
                    f"rule-4 cross-ref-anchors: link target {path_part!r} on line "
                    f"{idx + 1} does not resolve to a file under docs/en"))
                continue
            if fragment and fragment not in corpus.slugs(resolved):
                out.append(_finding(
                    "broken-anchor", "medium", rel,
                    f"rule-4 cross-ref-anchors: anchor {fragment!r} on line {idx + 1} "
                    f"not found among ATX-heading slugs of {resolved}"))
        else:
            if fragment and fragment not in corpus.slugs(rel):
                out.append(_finding(
                    "broken-anchor", "medium", rel,
                    f"rule-4 cross-ref-anchors: same-file anchor {fragment!r} on "
                    f"line {idx + 1} not found among ATX-heading slugs"))

    # (b) docs/<tree>/<path>.md mentions (inline code or plain path) — high if missing
    for m in _PATH_REF_RE.finditer(line):
        token = m.group(1)
        if corpus.resolve_file(token, rel) is None:
            out.append(_finding(
                "missing-reference", "high", rel,
                f"rule-4 cross-ref-anchors: referenced file {token!r} on line "
                f"{idx + 1} does not exist under docs/en"))

    # (c) Cross-References sections: canonical identifiers `dir/file.md` or
    #     bare kebab ids that are not paths. References to existing
    #     implementation files (AGENTS.md §1.6: fallback/, .agents/, tools/)
    #     are legal and not flagged. References SITTING in implementation
    #     territory that do not resolve are capped to LOW `exempt-reference`
    #     (WIP Batch 2, consensus sess-document-state-check): the target is
    #     deliberately outside docs/ (frozen or workspace-local), so its
    #     unresolvability is permanent noise; real broken doc→doc links
    #     remain high.
    if _in_cross_references_section(corpus, rel, idx):
        for m in _BACKTICK_REF_RE.finditer(line):
            token = m.group(1)
            if token.startswith("docs/en/") or "/" not in token:
                continue
            if not token.startswith(("docs/", "CHANGELOGS/", "tools/", "tests/")):
                if (corpus.resolve_file(token, rel) is None
                        and not corpus.exists_anywhere(token, rel)):
                    if corpus.in_impl_territory(token):
                        out.append(_finding(
                            "exempt-reference", "low", rel,
                            f"rule-4 cross-ref-anchors: canonical identifier "
                            f"{token!r} on line {idx + 1} sits in implementation "
                            f"territory (AGENTS.md §1.6) and is exempt from "
                            f"docs/ resolution"))
                    else:
                        out.append(_finding(
                            "missing-reference", "high", rel,
                            f"rule-4 cross-ref-anchors: canonical identifier "
                            f"{token!r} on line {idx + 1} does not resolve to a "
                            f"file under docs/en"))
        # Bullet-list cross-reference identifier check (restored per audit contract):
        # bare kebab-id like `- \`foo\`` must be a known doc id — host manifest
        # first; when --core-root is set, core frontmatter ids are accepted too.
        stripped = line.strip()
        m = re.match(r"^\s*[-*]\s+`([\w][\w-]*)`\s*$", stripped)
        if m:
            ident = m.group(1)
            known_ids = corpus.manifest_ids() | corpus.core_doc_ids()
            if ident not in known_ids:
                out.append(_finding(
                    "missing-reference", "high", rel,
                    f"rule-4 cross-ref-anchors: cross-reference identifier "
                    f"{ident!r} on line {idx + 1} is not a known document id"))

    # (d) §Name references: full resolver cascade (see _Corpus.section_findings).
    out.extend(corpus.section_findings(rel, idx, line))
    return out


def _in_cross_references_section(corpus: _Corpus, rel: str, idx: int) -> bool:
    """True when line idx sits under a heading containing 'cross-reference'."""
    for i in range(idx - 1, -1, -1):
        line = corpus.lines[rel][i]
        if _FENCE_RE.match(line):
            continue
        m = tests_helpers.ATX_RE.match(line)
        if m:
            return "cross-reference" in m.group(2).lower()
    return False


def check_rule6_manifest_parity(corpus: _Corpus) -> list:
    """rule-6 manifest-parity: regenerate-and-diff + orphan detection."""
    findings = []
    entries, errors = gen_manifest.build_entries(corpus.root)
    if errors:
        findings.append(_finding(
            "parity-skipped", "medium", "docs-manifest.yaml",
            "rule-6 manifest-parity: skipped — corpus has parse errors "
            f"({len(errors)} file(s)); fix frontmatter findings first"))
    else:
        generated = gen_manifest.render(entries)
        disk_path = os.path.join(corpus.root, "docs-manifest.yaml")
        on_disk = ""
        if os.path.exists(disk_path):
            with open(disk_path, encoding="utf-8") as fh:  # OSError -> exit 2
                on_disk = fh.read()
        if generated != on_disk:
            diff_lines = list(difflib.unified_diff(
                on_disk.splitlines(), generated.splitlines(),
                fromfile="docs-manifest.yaml (on disk)",
                tofile="docs-manifest.yaml (generated)"))
            findings.append(_finding(
                "manifest-drift", "high", "docs-manifest.yaml",
                f"rule-6 manifest-parity: on-disk manifest differs from generated "
                f"output ({len(diff_lines)} diff lines) — run "
                f"`python3 tools/gen_manifest.py --write`"))

    # Orphan detection: docs/en .md files absent from generated entries and
    # not covered by an allow_non_index_paths parent index (documentation-rules §2.1).
    listed = {e["path"] for e in entries}
    for rel in corpus.docs:
        if rel in listed:
            continue
        parent_index = os.path.dirname(rel) + "/index.md"
        parent = corpus.headers.get(parent_index)
        if parent is not None and parent.fields.get("allow_non_index_paths") is True:
            continue
        findings.append(_finding(
            "orphan", "high", rel,
            "rule-6 manifest-parity: file under docs/en is not present in the "
            "generated manifest and not covered by an allow_non_index_paths "
            "parent index"))
    return findings


def check_naming(corpus: _Corpus) -> list:
    """naming/schema (documentation-rules §7.1): kebab-case folders, index.md convention."""
    findings = []
    bad_dirs = set()
    for rel in corpus.docs:
        segments = rel.split("/")
        for seg in segments[2:-1]:  # folders under docs/en
            if seg in bad_dirs:
                continue
            if not _KEBAB_RE.match(seg):
                bad_dirs.add(seg)
                findings.append(_finding(
                    "naming", "high", rel,
                    f"naming (documentation-rules §7.1): folder segment {seg!r} under docs/en "
                    f"is not kebab-case (^[a-z0-9]+(-[a-z0-9]+)*$)"))
    for rel in corpus.docs:
        parent_index = os.path.dirname(rel) + "/index.md"
        if rel.endswith("/index.md") or parent_index in set(corpus.docs):
            continue  # canonical index, or sibling index governs the folder
        parent = corpus.headers.get(parent_index)
        if parent is None or parent.fields.get("allow_non_index_paths") is not True:
            findings.append(_finding(
                "naming", "high", rel,
                "naming (documentation-rules §7.1): non-index document in a folder without an "
                "index.md carrying allow_non_index_paths: true"))
    return findings


def check_schema(corpus: _Corpus) -> list:
    """naming/schema: frontmatter findings via docmeta.validate + parse errors.

    changelog-* findings are delegated to check_rule2_changelog and filtered
    here to avoid duplicates.
    """
    findings = []
    for rel, reason in sorted(corpus.parse_errors.items()):
        findings.append(_finding(
            "frontmatter", "high", rel,
            f"schema: header parse error (DocMetaError): {reason}"))
    for rel, header in corpus.headers.items():
        for f in docmeta.validate(header, file=rel, root=corpus.root):
            if f["rule"] in ("changelog-path-missing", "changelog-path-location"):
                continue  # rule-2 owns these
            findings.append(f)
    return findings


# ---------------------------------------------------------------------------
# backlog-schema (advisory, medium) — operates on <root>/backlog/, not corpus
# ---------------------------------------------------------------------------

_BACKLOG_SCHEMA_RE = re.compile(r"^## (\S+)\s*$", re.MULTILINE)
_BACKLOG_BULLET_RE = re.compile(r"^- (\w+): (.*)$")
_REQUIRED_FIELDS = frozenset({
    "summary", "origin", "related_subjects", "severity",
    "impact", "status", "justification_hash",
})
_VALID_STATUSES = {"open", "deferred", "resolved", "superseded"}
_VALID_SEVERITIES_BLG = {"low", "medium", "high", "critical"}
_BLG_ID_RE = re.compile(r"^BLG-[a-z0-9-]{8}-[0-9]+$")
_HASH_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_SUBJ_ID_RE = re.compile(r"^SUBJ-[0-9]{3}$")

#: check-10 (annotation-date-format) activation gate — registered as an inert
#: STUB at consensus sess-v3-debt-t7 and ACTIVATED by the agreed bilingual
#: follow-up changeset (operator Q2=a shape-validator, Q3=a full-genitive months).
#: The shape-validator below accepts BOTH ISO ``YYYY-MM-DD`` and the Russian long
#: form ``D месяц YYYY г.`` and flags ONLY genuinely malformed date tokens — never
#: monolingual ISO-only enforcement on the bilingual corpus (the hard precondition
#: agreed by all four roles that motivated the original stub). Never-gating;
#: warn-low (severity "low") ceiling.
_ANNOTATION_DATE_FORMAT_ACTIVATED = True

#: Russian month names in genitive form (full forms sufficient for the current
#: corpus; extended on demand when a new spelling actually appears — operator
#: Q3(a)). Ordered so the index doubles as the month number (1..12) for calendar
#: validation; the frozenset form is kept for membership/regex use.
_RU_MONTHS_ORDERED = (
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
)
_RU_MONTH_NAMES = frozenset(_RU_MONTHS_ORDERED)
#: ISO ``YYYY-MM-DD`` and Russian ``D месяц YYYY г.`` acceptance patterns for the
#: gated shape-validator (both forms valid; only genuinely malformed dates flag).
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_RU_DATE_RE = re.compile(
    r"^\d{1,2}\s+(" + "|".join(_RU_MONTHS_ORDERED) + r")\s+\d{4}\s*г\.?$"
)
#: Boundary-anchored *scanning* variants: used to pull date-shaped tokens out of
#: free-text annotations without mistaking IDs, ratios, versions or SHAs for dates
#: (``8K/40``, ``R1–R4``, ``SEL-V3-001``, ``6-vs-7``, ``sha256:…``, ``draft@…``).
_ISO_DATE_SCAN_RE = re.compile(r"(?<![\w-])(\d{4})-(\d{1,2})-(\d{1,2})(?![\w-])")
_RU_DATE_SCAN_RE = re.compile(
    r"(?<![\w])(\d{1,2})\s+(" + "|".join(_RU_MONTHS_ORDERED) + r")\s+(\d{4})"
    r"(?:\s*(?:г\.|года))?(?![\w])"
)


def _bad_iso_date_tokens(text: str) -> list:
    """Return ``[(token, reason), ...]`` for calendar-invalid ISO ``YYYY-MM-DD``
    tokens found inside ``text``. Valid ISO dates and non-date tokens yield
    nothing (this is a shape-validator, not an ISO-normaliser)."""
    out = []
    for mt in _ISO_DATE_SCAN_RE.finditer(text):
        y, mo, d = int(mt.group(1)), int(mt.group(2)), int(mt.group(3))
        if not 1 <= mo <= 12:
            out.append((mt.group(0), f"month {mo} out of range 1..12"))
        elif not 1 <= d <= calendar.monthrange(y, mo)[1]:
            out.append((mt.group(0),
                        f"day {d} invalid for month {mo} of {y}"))
    return out


def _bad_ru_date_tokens(text: str) -> list:
    """Return ``[(token, reason), ...]`` for calendar-invalid Russian long-form
    ``D месяц YYYY [г.]`` tokens found inside ``text``. The optional ``г.``/``года``
    suffix is accepted; the month word (full genitive form) supplies the month
    number, and only a day that cannot occur in that month/year flags."""
    out = []
    for mt in _RU_DATE_SCAN_RE.finditer(text):
        d = int(mt.group(1))
        mon = mt.group(2)
        y = int(mt.group(3))
        mo = _RU_MONTHS_ORDERED.index(mon) + 1
        if not 1 <= d <= calendar.monthrange(y, mo)[1]:
            out.append((mt.group(0), f"day {d} invalid for {mon} {y}"))
    return out


def check_backlog_schema(root: str) -> list:
    """Validate the project backlog file at ``backlog/project-backlog.md``.

    All findings are severity *medium* (informational).  When the backlog
    file is absent or empty, returns [].  Parses entries via ATX heading
    ``## BLG-…`` + bullet fields ``- key: value``.
    """
    bp = os.path.join(root, "backlog", "project-backlog.md")
    if not os.path.isfile(bp):
        return []
    try:
        with open(bp, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return []
    if not text.strip():
        return []

    block_start_re = re.compile(r"^## ")
    lines_list = text.splitlines()
    start_indices: list[int] = [i for i, l in enumerate(lines_list)
                                if block_start_re.match(l)]
    if not start_indices:
        return []

    findings: list[dict] = []
    seen_ids: dict[str, int] = {}

    for idx_pos, start in enumerate(start_indices):
        end = start_indices[idx_pos + 1] if idx_pos + 1 < len(start_indices) else len(lines_list)

        heading_line = lines_list[start]
        heading_match = _BACKLOG_SCHEMA_RE.match(heading_line)
        bid = heading_match.group(1) if heading_match else heading_line.lstrip("# ").strip()

        # Parse bullets within this block
        block_lines = lines_list[start:end]
        fields: dict[str, str] = {}
        first_bullet = None
        for li, bl in enumerate(block_lines):
            bm = _BACKLOG_BULLET_RE.match(bl)
            if bm:
                k, v = bm.group(1), bm.group(2)
                if first_bullet is None:
                    first_bullet = start + li
                fields[k] = v

        line_offset = first_bullet if first_bullet is not None else start

        # 1. ID format
        if not _BLG_ID_RE.match(bid):
            findings.append(_finding("backlog-id-format", "medium",
                                     "backlog/project-backlog.md",
                                     f"rule=backlog-id-format severity=medium "
                                     f"file=backlog/project-backlog.md id={bid!r} "
                                     f"on line {line_offset + 1} does not match "
                                     f"^BLG-[a-z0-9-]{{8}}-[0-9]+$"))

        # 2. ID duplicate
        if bid in seen_ids:
            findings.append(_finding("backlog-id-duplicate", "medium",
                                     "backlog/project-backlog.md",
                                     f"rule=backlog-id-duplicate severity=medium "
                                     f"file=backlog/project-backlog.md id={bid!r} "
                                     f"on line {line_offset + 1} duplicates line "
                                     f"{seen_ids[bid]}"))
        else:
            seen_ids[bid] = line_offset + 1

        # 3. Missing required field(s)
        missing = []
        for rf in _REQUIRED_FIELDS:
            if rf not in fields or not fields[rf].strip():
                missing.append(rf)
        if missing:
            findings.append(_finding("backlog-missing-field", "medium",
                                     "backlog/project-backlog.md",
                                     f"rule=backlog-missing-field severity=medium "
                                     f"file=backlog/project-backlog.md on line "
                                     f"{line_offset + 1}: missing required "
                                     f"fields: {', '.join(missing)}"))

        # 4. Hash format
        jh = fields.get("justification_hash", "")
        if jh and not _HASH_RE.match(jh):
            findings.append(_finding("backlog-hash-format", "medium",
                                     "backlog/project-backlog.md",
                                     f"rule=backlog-hash-format severity=medium "
                                     f"file=backlog/project-backlog.md on line "
                                     f"{line_offset + 1}: justification_hash="
                                     f"{jh!r} does not match sha256:<64hex>"))

        # 5. Status enum
        status = fields.get("status", "")
        if status and status not in _VALID_STATUSES:
            findings.append(_finding("backlog-status-enum", "medium",
                                     "backlog/project-backlog.md",
                                     f"rule=backlog-status-enum severity=medium "
                                     f"file=backlog/project-backlog.md on line "
                                     f"{line_offset + 1}: status={status!r} not "
                                     f"in {_VALID_STATUSES}"))

        # 6. Severity enum
        sev = fields.get("severity", "")
        if sev and sev not in _VALID_SEVERITIES_BLG:
            findings.append(_finding("backlog-severity-enum", "medium",
                                     "backlog/project-backlog.md",
                                     f"rule=backlog-severity-enum severity=medium "
                                     f"file=backlog/project-backlog.md on line "
                                     f"{line_offset + 1}: severity={sev!r} not "
                                     f"in {_VALID_SEVERITIES_BLG}"))

        # 7. Subjects
        subj_raw = fields.get("related_subjects", "")
        if subj_raw:
            subjs = [s.strip() for s in subj_raw.split(",") if s.strip()]
            if len(subjs) < 1 or len(subjs) > 3:
                findings.append(_finding("backlog-subjects", "medium",
                                         "backlog/project-backlog.md",
                                         f"rule=backlog-subjects severity=medium "
                                         f"file=backlog/project-backlog.md on line "
                                         f"{line_offset + 1}: {len(subjs)} "
                                         f"subjects (expected 1..3)"))
            elif any(not _SUBJ_ID_RE.match(s) for s in subjs):
                bad = [s for s in subjs if not _SUBJ_ID_RE.match(s)]
                findings.append(_finding("backlog-subjects", "medium",
                                         "backlog/project-backlog.md",
                                         f"rule=backlog-subjects severity=medium "
                                         f"file=backlog/project-backlog.md on "
                                         f"line {line_offset + 1}: invalid "
                                         f"subject id(s): {bad}"))
        else:
            findings.append(_finding("backlog-subjects", "medium",
                                     "backlog/project-backlog.md",
                                     f"rule=backlog-subjects severity=medium "
                                     f"file=backlog/project-backlog.md on line "
                                     f"{line_offset + 1}: no subjects specified"))

        # 8. Field length
        summary_val = fields.get("summary", "")
        impact_val = fields.get("impact", "")
        if len(summary_val) > 80:
            findings.append(_finding("backlog-field-length", "medium",
                                     "backlog/project-backlog.md",
                                     f"rule=backlog-field-length severity=medium "
                                     f"file=backlog/project-backlog.md on line "
                                     f"{line_offset + 1}: summary is "
                                     f"{len(summary_val)} chars (>80)"))
        if len(impact_val) > 60:
            findings.append(_finding("backlog-field-length", "medium",
                                     "backlog/project-backlog.md",
                                     f"rule=backlog-field-length severity=medium "
                                     f"file=backlog/project-backlog.md on line "
                                     f"{line_offset + 1}: impact is "
                                     f"{len(impact_val)} chars (>60)"))

        # 9. superseded ⇒ superseded_by present — active advisory (consensus
        #    sess-v3-debt-t7). Breaks the self-referential "≥2 samples" defer
        #    deadlock: while off, a bad supersession is never caught, so the
        #    threshold could never self-advance. medium, never-gating. The live
        #    corpus stays clean (its single superseded entry already carries a
        #    superseded_by reference).
        if status == "superseded" and not fields.get("superseded_by", "").strip():
            findings.append(_finding("backlog-superseded-by", "medium",
                                     "backlog/project-backlog.md",
                                     f"rule=backlog-superseded-by severity=medium "
                                     f"file=backlog/project-backlog.md on line "
                                     f"{line_offset + 1}: status=superseded without "
                                     f"a superseded_by: reference (Emergence rule, "
                                     f"service-contract §Action Item)"))

        # 10. annotation-date-format — ACTIVATED bilingual shape-validator
        #     (consensus sess-v3-debt-t7 registered the stub; the agreed
        #     follow-up changeset turned it on). Scans the `annotation:` free
        #     text for date-shaped tokens and flags ONLY genuinely malformed
        #     ones (calendar-invalid), accepting both ISO `YYYY-MM-DD` and the
        #     Russian long form `D месяц YYYY г.`. Never monolingual ISO-only on
        #     the bilingual corpus; never-gating; warn-low (severity "low").
        if _ANNOTATION_DATE_FORMAT_ACTIVATED:
            anno = fields.get("annotation", "")
            for token, reason in (_bad_iso_date_tokens(anno)
                                  + _bad_ru_date_tokens(anno)):
                findings.append(_finding(
                    "backlog-annotation-date-format", "low",
                    "backlog/project-backlog.md",
                    f"rule=backlog-annotation-date-format severity=low "
                    f"file=backlog/project-backlog.md on line "
                    f"{line_offset + 1}: malformed date {token!r} in "
                    f"annotation — {reason}"))

    return findings


# ---------------------------------------------------------------------------
# guide-stale (advisory low) — operates on on-disk manifest entries
# ---------------------------------------------------------------------------

def _load_manifest_entries(root: str):
    """Load the on-disk ``docs-manifest.yaml`` and return ``(entries, ok)``.

    ``ok`` is False when the file is absent or unparsable; callers should skip
    rather than error (AC-6: do not crash the scan on missing manifest).
    """
    path = os.path.join(root, "docs-manifest.yaml")
    if not os.path.isfile(path):
        return [], False
    import yaml  # PyYAML allowed in tools/
    try:
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
    except (yaml.YAMLError, OSError):
        return [], False
    if not isinstance(data, dict) or not isinstance(data.get("documents"), list):
        return [], False
    return data["documents"], True


def check_guide_stale(root: str) -> list:
    """Advisory LOW: for each guide entry whose ``spec_refs`` is a non-empty list,
    compare its pinned version against the current ``Version`` of the referenced
    spec entry (same ``id``) from the ON-DISK manifest.

    If the spec's numeric version (after stripping ``-draft``) is strictly greater
    than the guide's pinned version → finding ``guide-stale`` with severity LOW.

    Unusual data (spec not found, ``spec_refs`` not a list) → silently skip.
    This rule never produces high-severity findings, so exit-code semantics are
    unaffected by default.
    """
    entries, ok = _load_manifest_entries(root)
    if not ok:
        return []

    # Index spec entries by id for O(1) lookup.
    specs = {}
    for e in entries:
        if not isinstance(e, dict):
            continue
        if e.get("type") == "spec":
            eid = e.get("id")
            ver = e.get("version") or e.get("Version", "")
            num = _parse_version(ver) if eid else None
            if eid and num:
                specs[eid] = num

    findings = []
    for e in entries:
        if not isinstance(e, dict):
            continue
        if e.get("type") != "guide":
            continue
        refs = e.get("spec_refs")
        if not isinstance(refs, list) or not refs:
            continue
        for ref in refs:
            if not isinstance(ref, dict):
                continue
            spec_id = ref.get("id")
            pinned_v = ref.get("version")
            if not spec_id or pinned_v is None:
                continue
            spec_num = specs.get(spec_id)
            if spec_num is None:
                continue  # spec entry missing from manifest → skip silently
            guide_num = _parse_version(str(pinned_v))
            if guide_num is None:
                continue  # can't parse pinned version → skip
            if guide_num < spec_num:
                spec_ver = '.'.join(str(p) for p in spec_num)
                findings.append(_finding(
                    "guide-stale", "low", e.get("path", ""),
                    f"guide {e.get('id')!r} pins spec {spec_id!r} at {pinned_v}; "
                    f"spec is now at {spec_ver}; update spec_refs.version in "
                    f"{e.get('path')}"
                ))
    return findings


#: Facet token in a role manifest row: any ``name.md`` word, backticks optional.
#: Role dirs frozen by A4 — hardcoded ``knowledge/*`` scan, no config.
_KNOW_FACET_TOK_RE = re.compile(r"([\w.-]+\.md)")


def check_knowledge_parity(root: str, today=None) -> list:
    """Advisory MEDIUM/LOW: knowledge facet↔manifest parity + web trail/queue.

    Consensus basis: ``sess-v5-role-knowledge-acquisition`` (T4 P1/P2/cross-
    role) and ``sess-v5-role-knowledge-web-acquisition`` (§5 W1/W2). Never-
    gating; no finding is high. Broken data silently skipped — never raises.
    """
    import datetime

    def read(p):
        try:
            with open(p, encoding="utf-8") as fh:
                return fh.read()
        except (OSError, UnicodeDecodeError):
            return None

    findings: list = []
    kbase = os.path.join(root, "knowledge")
    if not os.path.isdir(kbase):
        return []
    roles = sorted(d for d in os.listdir(kbase)
                   if os.path.isdir(os.path.join(kbase, d)))

    # facets[role] = .md names (sans index.md); tok_rows[role] = [(tokens, low)].
    facets: dict[str, list] = {}
    tok_rows: dict[str, list] = {}
    tok_roles: dict[str, list] = {}  # token -> listing roles (first per role only)
    for role in roles:
        try:
            entries = sorted(os.listdir(os.path.join(kbase, role)))
        except OSError:
            continue
        facets[role] = [n for n in entries if n.endswith(".md") and n != "index.md"]
        rows, listed = [], set()
        for line in (read(os.path.join(kbase, role, "index.md")) or "").splitlines():
            s = line.strip()
            if not s.startswith("|") or re.match(r"^\|[\s:|-]+\|$", s):
                continue  # non-table line / separator |---|---|
            toks = {t for t in _KNOW_FACET_TOK_RE.findall(s) if t != "index.md"}
            rows.append((toks, s.lower()))
            for t in toks - listed:
                tok_roles.setdefault(t, []).append(role)
                listed.add(t)
        tok_rows[role] = rows

    all_facets = set().union(*facets.values()) if facets else set()
    # P2 dangling: token matches no facet file anywhere under knowledge/.
    for tok, owners in sorted(tok_roles.items()):
        if tok not in all_facets:
            findings.append(_finding(
                "knowledge-manifest-dangling", "medium",
                f"knowledge/{owners[0]}/index.md".replace(os.sep, "/"),
                f"manifest token `{tok}` matches no file under knowledge/"))

    emitted_cross: set[str] = set()
    for role in roles:
        for name in facets.get(role, []):
            rel = f"knowledge/{role}/{name}".replace(os.sep, "/")
            mentioning = tok_roles.get(name, [])
            others = [r for r in mentioning if r != role]
            if others:  # crossrole: one finding per file; suppresses P1
                if name not in emitted_cross:
                    emitted_cross.add(name)
                    findings.append(_finding(
                        "knowledge-facet-crossrole", "medium", rel,
                        f"facet referenced by other role manifest(s) "
                        f"({', '.join(sorted(others))}); move the row to its owner"))
            elif not mentioning:
                findings.append(_finding(
                    "knowledge-facet-orphan", "medium", rel,
                    "facet file is listed in no role manifest — add a row or remove it"))
            elif any(name in toks and ("веб" in lw or "web" in lw)
                     for toks, lw in tok_rows[role]):
                # W1: own manifest's row marks channel веб/web → trail required.
                body = read(os.path.join(kbase, role, name))  # None: dangling
                ok = body is not None and any(
                    l.lstrip().startswith("источник:") and "http" in l
                    and "«" in l and "»" in l for l in body.splitlines())
                if not ok:
                    findings.append(_finding(
                        "knowledge-web-trail-missing", "medium", rel,
                        "channel marked веб/web but the facet lacks an "
                        "`источник:` line with http URL and «quoted citation»"))

    # W2: web queue — live-row jam (>10) and age (>30 days vs *today*).
    qtext = read(os.path.join(kbase, "web-queue.md")) or ""
    ref = today if isinstance(today, datetime.date) else datetime.date.today()
    live_dates: list[tuple[str, object]] = []
    for line in qtext.splitlines():
        s = line.lstrip("-* \t").lower()
        m = re.match(r"^(\d{4}-\d{2}-\d{2})\s·", s)
        if not m or any(w in s for w in ("потреблено", "закрыто", "отменено")):
            continue
        try:
            day = datetime.date.fromisoformat(m.group(1))
        except ValueError:
            continue  # unparseable date → not live (silent)
        live_dates.append((m.group(1), day))
    if len(live_dates) > 10:
        findings.append(_finding(
            "knowledge-webqueue-jam", "low", "knowledge/web-queue.md",
            f"{len(live_dates)} live queue rows (>10) — drain or close items"))
    for iso, day in live_dates:
        if (ref - day).days > 30:
            findings.append(_finding(
                "knowledge-webqueue-aged", "low", "knowledge/web-queue.md",
                f"live queue row dated {iso} is {(ref - day).days} days old"))

    return findings


# ---------------------------------------------------------------------------
# manifest-source-drift (advisory low/medium) — manifest entry ↔ source frontmatter
# ---------------------------------------------------------------------------

#: Manifest field → source frontmatter key it is derived from, and the
#: severity assigned when that field diverges. `type` is intentionally absent:
#: it is derived from the tree location (gen_manifest), not the document's
#: frontmatter, so it is not checkable against the source. version/status are
#: routing-relevant (freshness / authority) → MEDIUM; title/abstraction are
#: cosmetic / semantic-classification → LOW. NEVER high: the pre-commit hook
#: greps the literal `severity=high` in block mode, so a high finding from this
#: advisory check would gate commits — violating commit-audit-as-error-control
#: (consensus sess-fix-silent-routing, CA-3 Q1/Q3).
_SOURCE_DRIFT_FIELDS = (
    # (manifest_key == src-key, severity)
    ("version", "medium"),
    ("status", "medium"),
    ("abstraction", "low"),
    # title is special-cased: source = frontmatter `title` or H1 fallback.
)


def check_manifest_source_drift(root: str) -> list:
    """Advisory: detect manifest entries that diverge from their source file.

    For each on-disk manifest entry, resolve its ``path``:

    * path does not exist → ``manifest-source-drift`` finding (severity MEDIUM)
      reporting the ghost path (a dead routing pointer; operator CA-3 Q1=A).
    * path exists but its frontmatter fails to parse → MEDIUM finding (the
      generator would refuse this file; the manifest record is untrustworthy).
    * path exists and parses → compare manifest ``version``, ``status``,
      ``abstraction``, ``title`` against the source-derived values (title falls
      back to the H1 heading, mirroring gen_manifest). One aggregated finding
      per entry listing every divergent field (manifest vs source value);
      severity is the maximum over the divergent fields (MEDIUM for
      version/status, LOW for title/abstraction).

    Nothing is computed from or written to the manifest schema — values are
    recomputed on the fly from the source each scan (operator CA-3 Q2=A; DEFER
    F3 / BLG-sess-doc-8 preserved). Missing/unparsable manifest → skip (never
    crash the scan). This rule NEVER emits a high-severity finding, so it never
    affects the block-mode hook (never-gating).
    """
    entries, ok = _load_manifest_entries(root)
    if not ok:
        return []

    findings = []
    for e in entries:
        if not isinstance(e, dict):
            continue
        rel = e.get("path")
        ident = e.get("id", "?")
        if not isinstance(rel, str) or not rel:
            continue
        abs_path = os.path.join(root, rel)
        if not os.path.isfile(abs_path):
            findings.append(_finding(
                "manifest-source-drift", "medium", rel,
                f'ghost path — entry "{ident}" references {rel} which does not '
                f"exist on disk → regenerate manifest or remove entry "
                f"(tools/gen_manifest.py --write)"
            ))
            continue
        try:
            with open(abs_path, encoding="utf-8") as fh:
                text = fh.read()
            header = docmeta.parse_header(text, filename=rel)
        except (DocMetaError, OSError, UnicodeDecodeError) as exc:
            reason = getattr(exc, "reason", None) or str(exc)
            findings.append(_finding(
                "manifest-source-drift", "medium", rel,
                f'source header unreadable for entry "{ident}": {reason} — '
                f"manifest record unverifiable"
            ))
            continue
        f = header.fields
        # source-derived values, mirroring gen_manifest.build_entries.
        src = {
            "version": str(f["Version"]),
            "status": str(f["Status"]),
            "abstraction": str(f["Abstraction"]),
            "title": str(f.get("title") or header.h1_title),
        }
        drifts = []  # (label, manifest_val, source_val, severity)
        for manifest_key, sev in _SOURCE_DRIFT_FIELDS:
            man_val = str(e.get(manifest_key, ""))
            if man_val != src[manifest_key]:
                drifts.append((manifest_key, man_val, src[manifest_key], sev))
        man_title = str(e.get("title", ""))
        if man_title != src["title"]:
            drifts.append(("title", man_title, src["title"], "low"))

        if drifts:
            worst = "medium" if any(d[3] == "medium" for d in drifts) else "low"
            detail = "; ".join(
                f"{label}: manifest={man!r} vs source={srcv!r}"
                for label, man, srcv, _ in drifts
            )
            findings.append(_finding(
                "manifest-source-drift", worst, rel,
                f'{len(drifts)} field(s) differ in entry "{ident}": {detail} '
                f"→ regenerate manifest (tools/gen_manifest.py --write)"
            ))
    return findings


# ---------------------------------------------------------------------------
# engine-links (advisory warning) — engine-source forbidden link forms
# ---------------------------------------------------------------------------

#: Forbidden engine-source markdown link token (documentation-rules §7.9):
#: a backticked .md path carrying a ../docs/ or draft/ prefix. These resolve
#: in NEITHER consumption context (source dir nor materialized .engine/ tree)
#: and caused the third-time class (consensus sess-fix-engine-links). Warning
#: severity: the pre-commit block hook greps severity=high, so a high finding
#: from an advisory check would gate — violating never-gating.
_ENGINE_FORBIDDEN_LINK_RE = re.compile(
    r"`((?:\.\./docs/|draft/)[A-Za-z0-9._/-]+\.md)`"
)


def _engine_link_source_spaces(root: str) -> list:
    """Engine-source markdown files to inspect (documentation-rules §7.9).

    The ``draft/`` working copy plus every materialized ``.engine/<dir>/`` whose
    DIST-SOURCE ``tag=`` is a draft pin (NOT an ``origin/…`` / v1 anchor: the
    frozen v1 tree is exempt per AGENTS.md §1.5 / operator decision Q3). Returns
    a list of file paths (relative to root)."""
    paths = []

    def _md_files(abs_dir):
        try:
            return sorted(
                os.path.join(abs_dir, n)
                for n in os.listdir(abs_dir)
                if n.endswith(".md")
            )
        except OSError:
            return []

    draft = os.path.join(root, "draft")
    if os.path.isdir(draft):
        paths.extend(os.path.relpath(p, root) for p in _md_files(draft))

    engine_root = os.path.join(root, ".engine")
    if os.path.isdir(engine_root):
        for d in sorted(os.listdir(engine_root)):
            ed = os.path.join(engine_root, d)
            if not os.path.isdir(ed):
                continue
            ds = os.path.join(ed, "DIST-SOURCE")
            tag = ""
            if os.path.isfile(ds):
                try:
                    with open(ds, encoding="utf-8") as fh:
                        for line in fh:
                            if line.startswith("tag="):
                                tag = line.split("=", 1)[1].strip()
                                break
                except OSError:
                    tag = ""
            # v1 / anchor-pinned engines (origin/…, v1-*/v2-pre-dev) are frozen
            # operational history — exempt (§1.5, Q3).
            if tag.startswith("origin/") or tag in (
                "v1-latest", "v1-stable", "v2-pre-dev"
            ):
                continue
            paths.extend(os.path.relpath(p, root) for p in _md_files(ed))
    return paths


def check_engine_links(root: str) -> list:
    """Advisory: forbidden engine-link forms in engine sources.

    Flags backticked ``../docs/…md`` and ``draft/…md`` tokens (which resolve in
    neither the source dir nor the materialized engine tree — the fix #3 defect
    class, documentation-rules §7.9) inside ``draft/`` and draft-pinned
    ``.engine/<dir>/`` files. The frozen v1 engine (origin/-pinned) is exempt.
    Warning severity, never high → never gates the pre-commit hook
    (never-gating). Missing/unreadable files are skipped (never crash the scan).
    """
    findings = []
    for rel in _engine_link_source_spaces(root):
        abs_path = os.path.join(root, rel)
        try:
            with open(abs_path, encoding="utf-8") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        for idx, line in _visible_lines(text.splitlines()):
            for m in _ENGINE_FORBIDDEN_LINK_RE.finditer(line):
                findings.append(_finding(
                    "engine-link-forbidden-form", "warning", rel,
                    f'engine-link §7.9 forbidden form {m.group(1)!r} on line '
                    f'{idx + 1} — resolves in neither source nor materialized '
                    f'context; use a sibling name or `docs/spec/…` from repo root '
                    f'(documentation-rules §7.9)'))
    return findings


#: Top-level tools/ entries that are not inventory rows (consensus
#: sess-fix-tool-inventories): the canonical README itself, test fixtures,
#: the retired-tool archive, and the state dir written by classify_bump.
_INVENTORY_EXEMPT_DIRS = {"archive", "tests", "state"}


def _inventory_readme_rows(readme_text):
    """Yield backticked first-column entries of the README tool table."""
    for line in readme_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if not cells:
            continue
        first = cells[0]
        if first in ("Tool", "---") or set(first) <= set("-: "):
            continue
        if first.startswith("`") and first.endswith("`") and len(first) > 2:
            name = first[1:-1]
            status = cells[2].lower() if len(cells) > 2 else ""
            yield name, status


def check_tools_inventory(root: str) -> list:
    """Advisory: tools/README.md canonical inventory vs disk listing.

    Canonical tool inventory is the README tool table (consensus
    sess-fix-tool-inventories, fix-list L26 / run 1 SUBJ-003; the false
    ``tests/ removed`` row was a realized BLG-sess-doc-3 instance). Verifies
    both directions: a non-archived table row whose file no longer exists on
    disk (ghost row) and an executable (``*.py``/``*.sh``) top-level file
    under ``tools/`` that no row mentions (unlisted tool). Exempt: README.md,
    ``tests/``, ``archive/``, ``state/``. Rows with an archived status are
    history rows and need not exist at tools/ top level. Medium severity
    ceiling, never high → never gates the pre-commit hook (never-gating,
    same class as manifest-source-drift). Missing/unreadable files are
    skipped (never crash the scan).
    """
    readme_path = os.path.join(root, "tools", "README.md")
    tools_dir = os.path.join(root, "tools")
    try:
        with open(readme_path, encoding="utf-8") as fh:
            text = fh.read()
        disk = set(os.listdir(tools_dir))
    except (OSError, UnicodeDecodeError):
        return []
    rows = list(_inventory_readme_rows(text))
    row_names = {name for name, _ in rows}
    findings = []
    for name, status in rows:
        if "archived" in status:
            continue  # history row (tools/archive/…); top-level parity n/a
        if name in disk:
            continue
        rel = os.path.join(tools_dir, *name.split("/"))
        if not os.path.exists(rel):
            findings.append(_finding(
                "tools-inventory-drift", "medium", "tools/README.md",
                f'inventory row {name!r} has no file on disk under tools/ — '
                f'ghost row; update the canonical table or restore the file '
                f'(consensus sess-fix-tool-inventories)'))
    for entry in sorted(disk):
        if entry in _INVENTORY_EXEMPT_DIRS or entry == "README.md":
            continue
        if not entry.endswith((".py", ".sh")):
            continue  # hooks/ dir and other non-file entries are not rows
        if entry in row_names:
            continue
        findings.append(_finding(
            "tools-inventory-drift", "medium", "tools/README.md",
            f'tool {entry!r} exists on disk under tools/ but no README table '
            f'row mentions it — unlisted tool; add a canonical row '
            f'(consensus sess-fix-tool-inventories)'))
    return findings


# ---------------------------------------------------------------------------
# ca3-skipguard (advisory): silent CA-3 clarification-pass skip detection.
# Consensus sess-fix-ca3-skipguard (fix-list L28 / BLG-sess-doc-1). The
# fallback orchestrator self-classifies a task Simple/meta and may silently
# skip the mandatory CA-3 (Hybrid Grill) pass, leaving neither a trace
# artifact nor a documented reason — indistinguishable from silent suppression
# (the RS-AUD-002/003 audit-trail gap). The guard verifies *documentation
# existence*, not classification correctness (the latter would recreate the
# circular self-validation the council rejected). Ceiling medium → never
# gates the pre-commit hook (never-gating); blocking pre-flight stays
# BLG-sess-doc-4. Missing/unreadable files are skipped (never crash the scan).
# ---------------------------------------------------------------------------

_CA3_INTENT_KEY = "enable_clarification_pass"
_CA3_SKIP_KEYS = ("ca3_skipped", "ca3_skip_reason")


def _field_declaration(value_line: str, key: str):
    """Return the normalized value token of a brief field declaration line for
    ``key`` (e.g. ``- **enable_clarification_pass:** `true```), or None when
    the line is not a declaration of that field. Markers (list bullets,
    ``**`` bold, backticks), trailing inline ``<!-- … -->`` comments and
    surrounding punctuation are stripped so only a genuine field line — with
    the value as a bare token — matches, not an inline prose mention such as
    ``… ``enable_clarification_pass: true`; scenarios never …``."""
    line = value_line.strip()
    # drop a trailing inline HTML comment before anything else
    comment_at = line.find("<!--")
    if comment_at != -1:
        line = line[:comment_at]
    line = line.lstrip("-*+ \t").strip()
    line = line.replace("**", "").replace("`", "").strip()
    head, sep, tail = line.partition(":")
    if not sep:
        head, sep, tail = line.partition("=")
    if not sep:
        return None
    if head.strip().lower() != key.lower():
        return None
    tokens = tail.strip().split()
    if not tokens:
        return ""  # declared with an empty value
    first = tokens[0].strip().strip(";,.()").lower()
    # A genuine declaration is the boolean token followed by end-of-line or a
    # parenthetical note; a prose mention ("… true`; scenarios never …") has a
    # following word and must not match.
    if len(tokens) > 1 and not tokens[1].startswith("("):
        return None
    return first


def _brief_files_under_sessions(root: str) -> list:
    """Every ``sessions/<id>/task-brief.md`` (and amended variants) as paths
    relative to ``root``. Returns [] when ``sessions/`` is absent."""
    sessions = os.path.join(root, "sessions")
    out = []
    try:
        names = sorted(os.listdir(sessions))
    except OSError:
        return out
    for sid in names:
        sdir = os.path.join(sessions, sid)
        if not os.path.isdir(sdir):
            continue
        try:
            fnames = sorted(os.listdir(sdir))
        except OSError:
            continue
        for fn in fnames:
            if fn == "task-brief.md" or (
                    fn.startswith("task-brief") and fn.endswith(".md")):
                out.append(os.path.relpath(
                    os.path.join(sdir, fn), root))
    return out


def _ca3_trace_exists(root: str, brief_rel: str) -> bool:
    """True when a ``ca3-clarify*`` trace lives in the brief's session dir
    (``sessions/<id>/`` or ``sessions/<id>/service-agents/``)."""
    sess_dir = os.path.dirname(os.path.join(root, brief_rel))
    for base in (sess_dir, os.path.join(sess_dir, "service-agents")):
        try:
            entries = os.listdir(base)
        except OSError:
            continue
        if any(name.startswith("ca3-clarify") for name in entries):
            return True
    return False


def check_ca3_skipguard(root: str) -> list:
    """Advisory: a brief that opts into the CA-3 clarification pass but leaves
    neither a trace artifact nor a documented skip reason is a silent-skip
    (BLG-sess-doc-1). Emits at most ``medium`` — never-gating."""
    findings = []
    for rel in _brief_files_under_sessions(root):
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as fh:
                lines = fh.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        intent = False
        skip_documented = False
        for line in lines:
            val = _field_declaration(line, _CA3_INTENT_KEY)
            if val is not None and val.startswith("true"):
                intent = True
            for key in _CA3_SKIP_KEYS:
                if _field_declaration(line, key) is not None:
                    skip_documented = True
        if not intent or skip_documented:
            continue  # pass not intended, or skip already documented
        if _ca3_trace_exists(root, rel):
            continue  # pass ran and left its trace
        findings.append(_finding(
            "ca3-skipguard", "medium", rel,
            "task brief declares `enable_clarification_pass: true` but the "
            "session dir has no `ca3-clarify.jsonl` trace and the brief "
            "carries no `ca3_skipped`/`ca3_skip_reason` line — the CA-3 "
            "clarification pass was silently skipped (BLG-sess-doc-1); run "
            "the pass or document the economy/meta skip"))
    return findings


# brief-header: Provenance header sanity checks for session task briefs
# (sess-v3-debt-fix4 / fix-list L29). Advisory, medium ceiling, never-gating.
# Three mandatory invariants:
#   1. exempt-before-parse — no worktree-path declaration → skip entirely
#   2. header-only extraction — fields parsed only from Provenance block
#   3. distinct finding namespaces — every id prefixed "brief-header*"
# ---------------------------------------------------------------------------

#: Regex matching a canonical pin value: semver@sha7+ or draft@sha7+.
_canonical_re = re.compile(r"^(v?\d+\.\d+\.\d+|draft)@[0-9a-fA-F]{7,}$")

#: Recognized mode prefixes; any declared mode whose first token does not
#: start with one of these is flagged as unknown. Note: `dev-moderator` was
#: retired with the D4 code-Moderator closure (consensus sess-v4-fallback-primary,
#: operator-approved 2026-12-12); historical briefs carrying that mode are
#: flagged low by this advisory rule only (never-gating).
_KNOWN_MODES = ("operational", "dev-engine", "dev-dogfood", "fallback")

#: Exact reason-marker WORD TOKENS that justify analyzer_enabled=false even
#: when Classification demands truthy (T1(2), consensus sess-v4-gate-arbiter
#: rec. 3: substring matching was spoofable — "meta" inside "metamorphosis"
#: passed; tokens are lowercased and split on hyphens/parens, membership is
#: exact word equality, never substring). Single source of truth for Check C.
_REASON_MARKERS = [
    "because",
    "meta",
    "economy",
    "simple",
    "operator",
]


def _parse_provenance_block(lines: list) -> dict[str, str]:
    """Extract field values from the Provenance header block only.

    The block starts at the first ``worktree-path:`` declaration and extends
    downward while lines are blank, field declarations, or ATX headings
    (``## ...`` / ``### ...``).  Parsing stops on the first "prose" line.

    Returns a flat dict mapping lower-cased key → normalised value token.
    An empty dict means no field was extracted from the block.
    """
    # Step 1 – find the worktree-path declaration index
    wp_idx = None
    for i, line in enumerate(lines):
        if _field_declaration(line, "worktree-path") is not None:
            wp_idx = i
            break
    if wp_idx is None:
        return {}

    result: dict[str, str] = {}
    i = wp_idx
    while i < len(lines):
        stripped = lines[i].strip()
        # blank line? keep going but note we may stop soon
        if stripped == "":
            i += 1
            continue
        # ATX heading? keep going within the block scope
        if stripped.startswith("## ") or stripped.startswith("### "):
            i += 1
            continue
        # field declaration from a known key?
        found_key = None
        for key in ("worktree-path", "engine", "arbiter", "pin", "mode",
                     "classification", "analyzer_enabled"):
            val = _field_declaration(lines[i], key)
            if val is not None:
                found_key = key.lower().replace(" ", "_")
                result[found_key] = val
                break
        if found_key is not None:
            i += 1
            continue
        # Any other non-blank, non-heading, non-field line = end of block
        break
        i += 1  # unreachable, but silences linters

    return result


def check_brief_header(root: str) -> list:
    """Advisory: sanity-check the Provenance header block of session task
    briefs.  Emits at most ``medium`` — never-gating.

    Checks performed:
      A. pin form — alias, placeholder, malformed pin syntax
      B. mode — unknown mode prefix
      C. analyzer↔Classification consistency
    """
    findings: list[dict] = []
    # Gather all brief files across all sessions.
    all_files = _brief_files_under_sessions(root)
    if not all_files:
        return findings

    for rel in all_files:
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as fh:
                lines = fh.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue

        # Invariant #1: exempt-before-parse — no worktree-path → skip
        has_wp = any(
            _field_declaration(line, "worktree-path") is not None
            for line in lines
        )
        if not has_wp:
            continue

        # Invariant #2: header-only extraction
        headers = _parse_provenance_block(lines)
        if not headers:
            continue


        # --- Check A: pin form ---
        for pin_field in ("engine", "arbiter"):
            value = headers.get(pin_field, "")
            if value == "":
                continue  # absent → not a finding (narrow scope)
            # Strip backticks etc already done by _field_declaration;
            # take the first token.
            token = value.split()[0] if value.strip() else ""
            if not token:
                continue
            # n/a → legaly skipped for non-gate sessions
            if token.lower().startswith("n/a"):
                continue
            # Alias check
            at_pos = token.find("@")
            if at_pos != -1:
                alias = token[:at_pos]
                if alias in _KNOWN_PIN_ALIASES:
                    findings.append(_finding(
                        "brief-header-alias", "medium", rel,
                        f"{pin_field} value {token!r} uses forbidden alias "
                        f"{alias!r}; use a canonical semver tag"))
                    continue
            # Placeholder check
            if token == "draft@9662fb7":
                findings.append(_finding(
                    "brief-header-placeholder", "medium", rel,
                    f"{pin_field} value {token!r} is a COPY-ME stub; "
                    f"fill in the real engine pin"))
                continue
            # Canonical check
            if _canonical_re.match(token):
                continue  # valid: e.g. v2.0.0@0229e50, draft@23a8186
            # Otherwise: malformed pin form (no @, or bad format)
            if "@" not in token:
                findings.append(_finding(
                    "brief-header-pin-form", "medium", rel,
                    f"{pin_field} value {token!r} lacks a sha suffix; "
                    f"use semver@sha7+ form"))
            else:
                findings.append(_finding(
                    "brief-header-pin-form", "medium", rel,
                    f"{pin_field} value {token!r} does not match "
                    f"canonical pin form semver@sha7+"))

        # --- Check B: mode ---
        mode_val = headers.get("mode", "")
        if mode_val:
            mode_token = mode_val.split()[0] if mode_val.strip() else ""
            if mode_token and not any(
                    mode_token.startswith(prefix)
                    for prefix in _KNOWN_MODES):
                findings.append(_finding(
                    "brief-header-mode", "low", rel,
                    f"mode {mode_token!r} does not match any "
                    f"known mode prefix ({', '.join(_KNOWN_MODES)})"))

        # --- Check C: analyzer ↔ Classification ---
        class_val = headers.get("classification", "")
        analyzer_val = headers.get("analyzer_enabled", "")
        if class_val and analyzer_val:
            is_complex = "complex" in class_val.lower()
            is_moderate = "moderate" in class_val.lower()
            is_false = analyzer_val.startswith("false")
            # Check for reason markers in the value portion after the field
            # declaration colon (e.g. "false (meta-task exemption)").
            # _field_declaration already normalises the primary token;
            # anything beyond it on the same line is the reason suffix.
            raw_analyzer_line = ""
            for line in lines:
                if _field_declaration(line, "analyzer_enabled") is not None:
                    raw_analyzer_line = line
                    break
            # Extract just the value portion (after ":")
            val_portion = ""
            for line in [raw_analyzer_line]:
                cleaned = line.strip()
                cleaned = cleaned.lstrip("-*+ \t").strip()
                cleaned = cleaned.replace("**", "").replace("`", "").strip()
                head, sep, tail = cleaned.partition(":")
                if sep:
                    val_portion = tail.strip()
            # Tokenise value tokens: first must be true/false; rest are reason.
            # T1(2) (sess-v4-gate-arbiter rec. 3): EXACT-token membership —
            # parens/hyphens are delimiters, a reason word must equal a
            # _REASON_MARKERS token; substring inclusion is spoofable.
            val_tokens = val_portion.split()
            has_reason = False
            if len(val_tokens) > 1:
                reason_words = re.split(r"[^a-z0-9]+",
                                        " ".join(val_tokens[1:]).lower())
                has_reason = any(
                    w in _REASON_MARKERS for w in reason_words if w)
            if is_complex and is_false and not has_reason:
                findings.append(_finding(
                    "brief-header-analyzer", "medium", rel,
                    f"Classification Complex requires analyzer_enabled true, "
                    f"but got {analyzer_val!r}"))
            elif is_moderate and is_false and not has_reason:
                findings.append(_finding(
                    "brief-header-analyzer", "low", rel,
                    f"Classification Moderate recommends analyzer_enabled true, "
                    f"but got {analyzer_val!r}"))

    return findings


# wal-vs-guard: Starter Ritual guard trace completeness (REC-4, consensus
# sess-v3-r3-guard-rails).  Predicate: a session-active brief whose
# wal.jsonl lacks a complete pre/post starter-ritual pair is a silently-skipped
# guard.  Ceiling medium → never-gating (precedent ca3-skipguard).
# Missing/unreadable files are skipped (never crash the scan).
# ---------------------------------------------------------------------------


def _has_session_provenance(lines: list) -> bool:
    """True when the brief declares Provenance intent: inline ``session:/
    session-id:`` with non-empty value OR a ``## Session Provenance`` heading
    followed by at least one non-empty ``worktree-path:`` / ``mode:`` /
    ``engine:`` field line."""
    for line in lines:
        v = _field_declaration(line, "session")
        if v is not None and v != "":
            return True
        v = _field_declaration(line, "session-id")
        if v is not None and v != "":
            return True
    # Heading-based provenance: ## Session Provenance + at least one
    # non-empty worktree-path/mode/engine field line after it.
    in_provenance_heading = False
    for line in lines:
        stripped = line.strip()
        if stripped == "## Session Provenance":
            in_provenance_heading = True
            continue
        if in_provenance_heading:
            if stripped.startswith("## "):
                break
            for key in ("worktree-path", "mode", "engine"):
                v = _field_declaration(stripped, key)
                if v is not None and v != "":
                    return True
    return False


def _parse_wal_lines(text: str) -> list:
    """Parse a wal.jsonl string into a list of dicts; silently skip unparseable
    lines (never crash on garbage input)."""
    records = []
    for raw_line in text.splitlines():
        raw_line = raw_line.strip()
        if not raw_line:
            continue
        try:
            rec = json.loads(raw_line)
            if isinstance(rec, dict):
                records.append(rec)
        except (json.JSONDecodeError, ValueError):
            pass
    return records


def _draft_tree_hash_at(root: str, ref: str):
    """Recompute the draft-guard hash of ``draft/`` as committed at ``ref``
    (measure F-5, consensus sess-v3-wing3-frictionlog): sha256 over the files
    of the committed tree sorted by name; per file the blob name (utf-8,
    without the ``draft/`` prefix) followed by its bytes; first 16 hex chars.
    Returns None when the recompute is impossible (no git repo, missing ref,
    no draft/ tree) — the anchor predicate then stays silent (no false
    positives on trees outside the window contract)."""
    try:
        listing = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", ref, "--", "draft/"],
            cwd=root, capture_output=True, timeout=10)
        if listing.returncode != 0:
            return None
        names = [ln for ln in listing.stdout.decode("utf-8", "replace")
                 .splitlines() if ln.startswith("draft/")]
        if not names:
            return None
        import hashlib
        digest = hashlib.sha256()
        for full in sorted(names):
            blob = subprocess.run(
                ["git", "show", f"{ref}:{full}"],
                cwd=root, capture_output=True, timeout=10)
            if blob.returncode != 0:
                return None
            digest.update(full[len("draft/"):].encode("utf-8"))
            digest.update(blob.stdout)
        return digest.hexdigest()[:16]
    except (OSError, subprocess.SubprocessError):
        return None


def _wal_closure_findings(rel: str, records: list) -> list:
    """(a) Closure predicate (measure F-5): at session close, per transition
    name the number of ``pre`` records must equal the number of ``post``
    records. Batched parallel dispatch (N pre, then N post) is legitimate
    because totals match; an unmatched surplus of one side is a finding.
    Emits at most ``medium`` — never-gating."""
    findings = []
    counts: dict = {}
    for rec in records:
        transition = rec.get("transition")
        status = rec.get("status")
        if not isinstance(transition, str) or status not in ("pre", "post"):
            continue
        pre, post = counts.get(transition, (0, 0))
        if status == "pre":
            pre += 1
        else:
            post += 1
        counts[transition] = (pre, post)
    for transition in sorted(counts):
        pre, post = counts[transition]
        if pre != post:
            findings.append(_finding(
                "wal-vs-guard", "medium", rel,
                f"transition `{transition}` is unclosed at session close "
                f"(pre={pre}, post={post}) — record the matching "
                f"{'post' if pre > post else 'pre'} record (closure, F-5)"))
    return findings


def _declared_field(lines: list, key: str):
    """First non-empty normalized value of field ``key`` among ``lines``
    (accepts both bare-token and long-token values such as a hash)."""
    for line in lines:
        value = _field_declaration(line, key)
        if value is None:
            # _field_declaration rejects multi-word prose lines; for hash/
            # ref fields allow a single trailing annotation in parentheses.
            stripped = line.strip().lstrip("-*+ \t")
            stripped = stripped.replace("**", "").replace("`", "").strip()
            head, sep, tail = stripped.partition(":")
            if sep and head.strip().lower() == key.lower():
                candidate = tail.strip().split("(")[0].strip()
                if candidate and not candidate.startswith("<!--"):
                    return candidate
            continue
        if value != "":
            return value
    return None


def _kickoff_presence_findings(root: str, sess_dir: str, brief_rel: str,
                               brief_lines: list) -> list:
    """(c) Kickoff-hash presence predicate [A15] (anti-self-witness carrier;
    consensus sess-v4-gate-arbiter rec. 4): a window-session brief — mode
    startswith ``dev-dogfood``, engine ``draft@<7+ hex>``, non-empty ``pin:``
    — must carry both draft-guard fields. Presence only: the hash VALUE is
    the sibling hash-anchor predicate's territory; a missing consensus-doc is
    silent (punished by other checks). Advisory medium, never-gating."""
    findings = []
    mode = _declared_field(brief_lines, "mode") or ""
    engine = _declared_field(brief_lines, "engine") or ""
    ref = _declared_field(brief_lines, "pin") or ""
    if not (mode.lower().startswith("dev-dogfood")
            and re.match(r"^draft@[0-9a-fA-F]{7,}", engine)
            and ref.lower() not in ("", "n/a", "none")):
        return findings
    if not _declared_field(brief_lines, "draft-guard-kickoff-hash"):
        findings.append(_finding(
            "wal-vs-guard", "medium", brief_rel,
            "window-session brief lacks `draft-guard-kickoff-hash:` — "
            "kickoff-hash presence [A15] (anti-self-witness carrier, "
            "consensus sess-v4-gate-arbiter rec. 4)"))
    consensus_path = os.path.join(sess_dir, "consensus-doc.md")
    if os.path.isfile(consensus_path):
        try:
            with open(consensus_path, encoding="utf-8") as fh:
                consensus_lines = fh.read().splitlines()
        except (OSError, UnicodeDecodeError):
            consensus_lines = []
        if not _declared_field(consensus_lines, "guard-finish"):
            findings.append(_finding(
                "wal-vs-guard", "medium",
                os.path.relpath(consensus_path, root),
                "window-session consensus-doc lacks `guard-finish:` — "
                "finish hash carrier [A15] (anti-self-witness, consensus "
                "sess-v4-gate-arbiter rec. 4)"))
    return findings


def _guard_hash_findings(root: str, sess_dir: str, brief_rel: str,
                         brief_lines: list) -> list:
    """(b) Hash-anchor predicate (measure F-5): a brief declaring
    ``draft-guard-kickoff-hash:`` must match an independent recompute of the
    draft tree at the declared ``pin:`` ref; a consensus-doc declaring
    ``guard-finish:`` is checked the same way. Silent when the recompute is
    impossible (no git, missing ref) or the fields are absent. Also extends
    (c) presence predicate [A15]: D2-legitimized window-session briefs must
    merely CARRY both guard fields (advisory medium, never-gating)."""
    findings = []
    ref = _declared_field(brief_lines, "pin")
    if not ref or ref.lower() in ("n/a", "none"):
        return _kickoff_presence_findings(root, sess_dir, brief_rel,
                                          brief_lines)
    computed_cache = {}

    def computed():
        if "v" not in computed_cache:
            computed_cache["v"] = _draft_tree_hash_at(root, ref)
        return computed_cache["v"]

    declared = _declared_field(brief_lines, "draft-guard-kickoff-hash")
    if declared:
        actual = computed()
        if actual is not None and declared.lower() != actual:
            findings.append(_finding(
                "wal-vs-guard", "medium", brief_rel,
                "declared `draft-guard-kickoff-hash` does not match the "
                f"independent recompute of draft/ at pin `{ref}` "
                f"(declared {declared}, recomputed {actual}) — hash anchor "
                "F-5"))
    consensus_path = os.path.join(sess_dir, "consensus-doc.md")
    if os.path.isfile(consensus_path):
        try:
            with open(consensus_path, encoding="utf-8") as fh:
                consensus_lines = fh.read().splitlines()
        except (OSError, UnicodeDecodeError):
            consensus_lines = []
        finish = _declared_field(consensus_lines, "guard-finish")
        if finish:
            actual = computed()
            if actual is not None and finish.lower() != actual:
                findings.append(_finding(
                    "wal-vs-guard", "medium",
                    os.path.relpath(consensus_path, root),
                    "declared `guard-finish` hash does not match the "
                    f"independent recompute of draft/ at pin `{ref}` "
                    f"(declared {finish}, recomputed {actual}) — hash anchor "
                    "F-5"))
    findings.extend(_kickoff_presence_findings(
        root, sess_dir, brief_rel, brief_lines))
    return findings


def check_wal_vs_guard(root: str) -> list:
    """Advisory: a session-active brief whose wal.jsonl lacks a complete
    pre/post *starter-ritual* pair is a silently-skipped Starter Ritual guard
    trace (BLG-sess-doc REC-4, consensus `sess-v3-r3-guard-rails`).
    Emits at most ``medium`` — never-gating."""
    findings = []
    for rel in _brief_files_under_sessions(root):
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as fh:
                lines = fh.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        if not _has_session_provenance(lines):
            continue
        sess_dir = os.path.dirname(os.path.join(root, rel))
        findings.extend(_guard_hash_findings(root, sess_dir, rel, lines))
        wal_path = os.path.join(sess_dir, "wal.jsonl")
        if not os.path.isfile(wal_path):
            findings.append(_finding(
                "wal-vs-guard", "medium", rel,
                "task brief is session-active but the session dir has no "
                "`wal.jsonl` — the Starter Ritual guard trace is missing "
                "(REC-4); record the pre/post transition pair"))
            continue
        try:
            with open(wal_path, encoding="utf-8") as fh:
                wal_text = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        records = _parse_wal_lines(wal_text)
        has_pre = any(
            r.get("transition") == "starter-ritual"
            and r.get("status") == "pre"
            for r in records
        )
        has_post = any(
            r.get("transition") == "starter-ritual"
            and r.get("status") == "post"
            for r in records
        )
        if not (has_pre and has_post):
            part = ""
            if has_pre and not has_post:
                part = " has only the `pre` half of the Starter Ritual pair (missing `post`)"
            elif has_post and not has_pre:
                part = " has only the `post` half of the Starter Ritual pair (missing `pre`)"
            else:
                part = " has no `starter-ritual` transition recorded"
            findings.append(_finding(
                "wal-vs-guard", "medium", rel,
                f"task brief is session-active{part}; run the "
                f"Starter Ritual and record both `pre` and `post` transitions "
                f"in wal.jsonl (REC-4)"))
        # Closure predicate (F-5): all non-starter transitions must close at
        # session end; starter-ritual is covered by the dedicated predicate
        # above (no duplicate findings).
        findings.extend(_wal_closure_findings(rel, [
            r for r in records
            if r.get("transition") != "starter-ritual"]))
    return findings




# review-language-compliance D4 tokens: sess/BLG identifiers + long all-caps
#: acronyms (>3 uppercase chars). Consensus sess-v3-moddogfood-oplang D4.
_REVIEW_T1_RE = re.compile(r"\b(?:sess|BLG)-[A-Za-z0-9][A-Za-z0-9-]*\b")
_REVIEW_T2_RE = re.compile(r"\b[A-Z][A-Z0-9]{3,}\b")
#: Cyrillic letter range used in gloss detection.
_CYRILLIC_RE = re.compile(r"[а-яёА-ЯЁ]")

#: Gloss-delimiter characters for same-line gloss detection (spec § Exact predicate contract).
_GLOSS_DELIM_SET: frozenset[str] = frozenset({chr(40), chr(65288), chr(8212), chr(8211), chr(45), chr(58), chr(91)})


def _is_gloss_delim(ch: str) -> bool:
    """True when *ch* is one of the allowed gloss-delimiter characters."""
    return ch in _GLOSS_DELIM_SET


def _find_review_files_under_sessions(root: str) -> list:
    """Every ``sessions/<id>/review-*.md`` as paths relative to ``root``.
    Returns [] when ``sessions/`` is absent."""
    sessions = os.path.join(root, "sessions")
    out = []
    try:
        names = sorted(os.listdir(sessions))
    except OSError:
        return out
    for sid in names:
        sdir = os.path.join(sessions, sid)
        if not os.path.isdir(sdir):
            continue
        try:
            fnames = sorted(os.listdir(sdir))
        except OSError:
            continue
        for fn in fnames:
            if fn.startswith("review-") and fn.endswith(".md"):
                out.append(os.path.relpath(
                    os.path.join(sdir, fn), root))
    return out


def check_review_language_compliance(root: str) -> list:
    """Advisory LOW: presence-only scanner of role-review files carrying
    unexplained technical tokens (session/backlog identifiers and long all-caps
    acronyms) with no Russian plain-language gloss on the same line.
    Never-gating; consensus sess-v3-moddogfood-oplang D4."""
    findings = []
    for rel in _find_review_files_under_sessions(root):
        abs_path = os.path.join(root, rel)
        try:
            with open(abs_path, encoding="utf-8") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        flagged_order: list[str] = []  # track first-appearance order for "first flagged"
        flagged_set: set[str] = set()   # dedup set
        for line in text.splitlines():
            # Find all tokens on this line, in order of appearance
            matches: list[tuple[str, int]] = []  # (token, start_pos)
            for m in _REVIEW_T1_RE.finditer(line):
                matches.append((m.group(), m.start()))
            for m in _REVIEW_T2_RE.finditer(line):
                matches.append((m.group(), m.start()))
            # Deduplicate identical tokens by first position; iterate in pos order
            seen_on_line: dict[str, int] = {}
            for tok, pos in matches:
                if tok not in seen_on_line:
                    seen_on_line[tok] = pos
            # Check each token against its position-ordered appearance
            for tok, pos in sorted(seen_on_line.items(), key=lambda x: x[1]):
                # Check gloss suppression per spec predicate contract
                suffix_start = pos + len(tok)
                if suffix_start >= len(line):
                    # Token at end of line: no delimiter follows → flag
                    if tok not in flagged_set:
                        flagged_set.add(tok)
                        flagged_order.append(tok)
                    continue
                # Find first non-whitespace char after token
                rest = line[suffix_start:].lstrip(" ")
                if not rest:
                    # Only whitespace remains → no delimiter → flag
                    if tok not in flagged_set:
                        flagged_set.add(tok)
                        flagged_order.append(tok)
                    continue
                ch = rest[0]
                if not _is_gloss_delim(ch):
                    # First non-space char is not a gloss delimiter → flag
                    if tok not in flagged_set:
                        flagged_set.add(tok)
                        flagged_order.append(tok)
                    continue
                # Delimiter present — check for Cyrillic on same line at/after token pos
                if not _CYRILLIC_RE.search(line[pos:]):
                    # No Cyrillic on same line → English-only gloss → flag
                    if tok not in flagged_set:
                        flagged_set.add(tok)
                        flagged_order.append(tok)
                # else: glossed with Cyrillic → suppress
        if flagged_order:
            first_flagged = flagged_order[0]  # first-appearance-order in file
            findings.append(_finding(
                "review-language-compliance", "low", rel,
                f"unexplained_token({first_flagged}) ({len(flagged_set)} flagged)"
            ))
    return findings


# guarantee-marker: audit point for documentation-rules §7.10 Guarantee
# Enforceability Marking. REGISTERED STUB at consensus sess-v3-sel-1-closure;
# ACTIVATED PRESENCE-ONLY at consensus sess-v3-sel-2-markers (operator approve
# of packet B; consumer-event = first live-marker dogfood per operator Q2=C
# "earlier of the two", fulfilled by sessions/sess-v3-sel-2-markers/
# selector-SEL-SEL2-001.md). Presence-only precedent: ca3-skipguard — the
# predicate certifies that the §7.10 operator-facing surfaces CARRY a class
# token where their contracts mandate one, plus one fallback-mode guard
# (operator Q2=A): an `(ME)` token on a Selector audit under a fallback session
# is a warning, because a fallback session has no code executor and `(ME)`
# there would reproduce the BLG-sess-sel-1 defect class. It deliberately does
# NOT validate class correctness (marker-vs-reality) — that needs the
# deterministic code consumer and stays gated on BLG-sess-sel-2; emulating it
# in prose would be circular self-validation (the sel-1 defect again).
# Never-gating; ceilings low/medium.
#
# Carriers read (documentation-rules §7.10, sole owners): PRE-FLIGHT line +
# WAL actionability line live in draft/index.md (or fallback/index.md in the
# operational workspace); Selector audit records are sessions/*/selector-*.md.
_GUARANTEE_CLASS_TOKENS = ("(PP)", "(ME)", "(LS)")
# Honest-limitation clause mandated alongside the token (Q3=A canonical EN form).
_GUARANTEE_HONESTY_CLAUSE = "no independent machine verifier"


def check_guarantee_marker(root: str) -> list:
    """Presence-only check of documentation-rules §7.10 output-surface markers.

    Surfaces audited (their contracts in draft/index.md / Selector SKILL.md
    mandate the token once deployed — consensus sess-v3-sel-2-markers):
    (a) the PRE-FLIGHT format lines and the WAL actionability format line in
        the protocol document (draft/index.md preferred; fallback/index.md as
        operational fallback) MUST carry a class token — missing token: LOW
        advisory;
    (b) every Selector audit artifact under sessions/ (selector-*.md) MUST
        carry a class token — missing token: LOW advisory;
    (c) fallback-mode guard (operator Q2=A): an `(ME)` token in a
        sessions/*/selector-*.md audit is a WARNING — a fallback session has
        no deterministic executor, so `(ME)` claims more than the call path
        can honestly compute (BLG-sess-sel-1 class).
    Returns at most ``medium``; never-gating.
    """
    findings = []

    # (a) protocol-carrier format lines: PRE-FLIGHT + WAL actionability.
    protocol_rel = None
    for cand in ("draft/index.md", "fallback/index.md"):
        if os.path.isfile(os.path.join(root, cand)):
            protocol_rel = cand
            break
    if protocol_rel is not None:
        try:
            with open(os.path.join(root, protocol_rel), encoding="utf-8") as fh:
                proto_lines = fh.read().splitlines()
        except (OSError, UnicodeDecodeError):
            proto_lines = []
        checked = 0
        for idx, line in enumerate(proto_lines, start=1):
            is_preflight = "PRE-FLIGHT" in line and "`PRE-FLIGHT ·" in line
            is_actionable = line.strip().startswith(
                "- **Actionability line") or (
                "Resume <session-id>" in line and "await-approve" in line)
            if not (is_preflight or is_actionable):
                continue
            # the contract line itself may span a blockquote/backtick block;
            # scan a small window forward for the closing format sample
            window = "\n".join(proto_lines[idx - 1:idx + 3])
            checked += 1
            if not any(tok in window for tok in _GUARANTEE_CLASS_TOKENS):
                findings.append(_finding(
                    "guarantee-marker", "low", protocol_rel,
                    f"operator-facing format line at line {idx} (PRE-FLIGHT / "
                    f"WAL actionability) carries no `(PP)`/`(ME)`/`(LS)` "
                    f"§7.10 class token (presence-only; documentation-rules "
                    f"§7.10, consensus sess-v3-sel-2-markers)"))
        if checked and not any(
                _GUARANTEE_HONESTY_CLAUSE in l for l in proto_lines):
            findings.append(_finding(
                "guarantee-marker", "low", protocol_rel,
                "protocol carrier deploys §7.10 class tokens but no "
                f"honest-limitation clause (`{_GUARANTEE_HONESTY_CLAUSE}`) is "
                "present on the marked lines"))

    # (b)+(c) Selector audit artifacts under sessions/.
    sessions_dir = os.path.join(root, "sessions")
    if os.path.isdir(sessions_dir):
        for sess in sorted(os.listdir(sessions_dir)):
            sess_dir = os.path.join(sessions_dir, sess)
            if not os.path.isdir(sess_dir):
                continue
            for fn in sorted(os.listdir(sess_dir)):
                if not (fn.startswith("selector-") and fn.endswith(".md")):
                    continue
                rel = os.path.join("sessions", sess, fn)
                try:
                    with open(os.path.join(root, rel), encoding="utf-8") as fh:
                        text = fh.read()
                except (OSError, UnicodeDecodeError):
                    continue
                # Documented pre-defer artifacts (retroactive annotation per
                # consensus sess-v3-sel-1-closure Action Item 4) are honest
                # historical records: exempt from presence findings (evidence
                # immutability, Commit audit as primary error control).
                if "pre-defer" in text:
                    continue
                has_token = any(tok in text for tok in _GUARANTEE_CLASS_TOKENS)
                if not has_token:
                    findings.append(_finding(
                        "guarantee-marker", "low", rel,
                        "Selector audit artifact carries no `(PP)`/`(ME)`/`"
                        "(LS)` §7.10 guarantee-class token (presence-only "
                        "advisory; documentation-rules §7.10)"))
                elif "(ME)" in text:
                    findings.append(_finding(
                        "guarantee-marker", "warning", rel,
                        "Selector audit under a fallback session carries an "
                        "`(ME)` token — no deterministic code executor exists "
                        "on this path, so the claim exceeds the honest class "
                        "(BLG-sess-sel-1 defect class; operator Q2=A guard)"))
    return findings


def check_controlled_file_deletion(root: str) -> list:
    """Detect manifest-registered documents deleted on disk (DOC-A-16).

    Runs ``git ls-files --deleted``; if a deleted path is registered in the
    on-disk docs-manifest.yaml it is a finding — the doc was removed from disk
    but its manifest record persists.  Medium severity, never high → never-gating.
    Returns [] when there is no git repo or no manifest."""
    try:
        result = subprocess.run(
            ["git", "ls-files", "--deleted"],
            cwd=root, capture_output=True, text=True,
        )
    except (FileNotFoundError, NotADirectoryError):
        return []
    except OSError:
        return []

    if result.returncode != 0:
        return []
    stderr_lower = result.stderr.lower()
    if "not a git repository" in stderr_lower:
        return []

    entries, ok = _load_manifest_entries(root)
    if not ok:
        return []

    tracked = {
        e["path"] for e in entries
        if isinstance(e, dict) and isinstance(e.get("path"), str)
    }

    findings = []
    for line in result.stdout.splitlines():
        dpath = line.strip().replace("\\", "/")
        if dpath in tracked:
            findings.append(_finding(
                "controlled-file-deletion", "medium", dpath,
                f"manifest-tracked document '{dpath}' is deleted on disk but "
                f"still registered in docs-manifest.yaml — restore it or "
                f"regenerate the manifest (tools/gen_manifest.py --write) "
                f"(DOC-A-16)"))
    return findings


def _classify_bump_write_mode(mode_val: str) -> bool:
    """True when mode_val represents a write-mode ('w','a','x','w+','r+',...)."""
    return "+" in mode_val or mode_val in {"w", "a", "x"}


def _check_classify_bump_readonly(cb_abs: str, root: str) -> list:
    """DOC-C-03: walk AST of classify_bump.py; any write-mode open() whose
    string-literal path targets docs/ or CHANGELOGS/ or docs-manifest.yaml is flagged."""
    findings = []
    try:
        with open(cb_abs, encoding="utf-8") as fh:
            src = fh.read()
    except (OSError, UnicodeDecodeError):
        return findings
    try:
        tree = ast.parse(src, filename=cb_abs)
    except SyntaxError:
        return findings

    controlled_patterns = ("docs/", "CHANGELOGS/", "docs-manifest.yaml")

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        is_open_func = (isinstance(func, ast.Name) and func.id == "open") or \
                        (isinstance(func, ast.Attribute) and func.attr == "open")
        if not is_open_func:
            continue

        mode_val: str | None = None
        path_val: str | None = None

        if node.args:
            path_node = node.args[0]
            if isinstance(path_node, ast.Constant) and isinstance(path_node.value, str):
                path_val = path_node.value
            if len(node.args) > 1:
                m_node = node.args[1]
                if isinstance(m_node, ast.Constant) and isinstance(m_node.value, str):
                    mode_val = m_node.value

        for kw in node.keywords:
            if kw.arg == "mode":
                if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    mode_val = kw.value.value
            elif kw.arg in ("file", "path"):
                if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    path_val = kw.value.value

        if mode_val is None or path_val is None:
            continue
        if not _classify_bump_write_mode(mode_val):
            continue
        if any(p in path_val for p in controlled_patterns):
            findings.append(_finding(
                "audit-invariants", "medium",
                os.path.relpath(cb_abs, root).replace("\\", "/"),
                f"classify_bump.py writes to controlled path '{path_val}' "
                f"(mode '{mode_val}'); it must be read-only, logging "
                f"only to tools/state/ (DOC-C-03)"))
    return findings


def _has_git_literal_in_call(call_node: ast.Call) -> bool:
    """True when any string literal argument inside *call_node* equals 'git'
    or contains 'git' as a separate word token.  Tokens are compared by
    splitting on whitespace so that 'legit', 'big', etc. do NOT match."""
    for arg in call_node.args:
        for child in ast.walk(arg):
            if isinstance(child, ast.Constant) and isinstance(child.value, str):
                s = child.value
                if s == "git" or "git" in s.split():
                    return True
    for kw in call_node.keywords:
        for child in ast.walk(kw.value):
            if isinstance(child, ast.Constant) and isinstance(child.value, str):
                s = child.value
                if s == "git" or "git" in s.split():
                    return True
    return False


def _check_skill_no_git(skills_dir: str, root: str) -> list:
    """DOC-M-02: recurse .agents/skills/documentation/**/*.py; flag files
    that invoke subprocess/git-executable with a 'git' string literal."""
    findings = []
    for dirpath, dirnames, filenames in os.walk(skills_dir):
        dirnames.sort()
        for name in sorted(filenames):
            if not name.endswith(".py"):
                continue
            abs_path = os.path.join(dirpath, name)
            rel = os.path.relpath(abs_path, root).replace("\\", "/")
            try:
                src = open(abs_path, encoding="utf-8").read()
            except (OSError, UnicodeDecodeError):
                continue
            try:
                tree = ast.parse(src, filename=abs_path)
            except SyntaxError:
                continue
            has_git_call = False
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                is_subprocess_call = False
                if isinstance(func, ast.Attribute):
                    inner = func.value
                    if isinstance(inner, ast.Name):
                        if inner.id == "subprocess" and func.attr in (
                            "run", "Popen", "call", "check_output", "check_call"):
                            is_subprocess_call = True
                        if inner.id == "os" and func.attr == "system":
                            is_subprocess_call = True
                    elif isinstance(inner, ast.Attribute):
                        # chained attribute like subprocess.subprocess.run
                        if (isinstance(inner.value, ast.Name)
                                and inner.value.id == "subprocess"
                                and func.attr in ("run", "Popen", "call",
                                                    "check_output", "check_call")):
                            is_subprocess_call = True
                if is_subprocess_call and _has_git_literal_in_call(node):
                    has_git_call = True
                    break
            if has_git_call:
                findings.append(_finding(
                    "audit-invariants", "medium", rel,
                    f"Documentation Worker skill file '{rel}' invokes git via "
                    f"subprocess; the skill never runs git (DOC-M-02)"))
    return findings


def check_audit_invariants(root: str) -> list:
    """Composite advisory audit-invariants predicate (all medium severity).

    Four sub-predicates, each silent-skip when the relevant artifact is absent:

    a) DOC-A-01  sole audit engine  – only tools/check_all.py may contain
       "audit engine" in its module docstring.
    b) DOC-A-17 + DOC-C-04  pre-commit hook – tools/hooks/pre-commit must exist,
       reference check_all.py, and always exit 0.
    c) DOC-C-03  classify_bump read-only – classify_bump.py must not write to
       controlled paths (docs/, CHANGELOGS/, docs-manifest.yaml).
    d) DOC-M-02  skill never runs git – Documentation Worker skill Python files
       must not invoke subprocess with "git".

    Returns at most medium-severity findings; never gates."""
    findings: list[dict] = []

    # --- a) sole audit engine (DOC-A-01) -----------------------------------
    tools_dir = os.path.join(root, "tools")
    if os.path.isdir(tools_dir):
        for name in os.listdir(tools_dir):
            if not name.endswith(".py"):
                continue
            if name == "check_all.py":
                continue
            abs_path = os.path.join(tools_dir, name)
            rel = os.path.relpath(abs_path, root).replace("\\", "/")
            try:
                with open(abs_path, encoding="utf-8") as fh:
                    src_text = fh.read()
            except (OSError, UnicodeDecodeError):
                continue
            try:
                tree = ast.parse(src_text, filename=abs_path)
            except SyntaxError:
                continue
            docstring = ast.get_docstring(tree)
            if docstring is not None and "audit engine" in docstring.lower():
                findings.append(_finding(
                    "audit-invariants", "medium", rel,
                    f"file '{rel}' self-describes as an 'audit engine'; "
                    f"tools/check_all.py is the only audit engine (DOC-A-01)"))

    # --- b) pre-commit hook (DOC-A-17, DOC-C-04) ----------------------------
    # Activates when tools/ tree exists (contract applies).  When the root has no
    # tools/ directory at all → silent skip of the entire group.
    tools_dir = os.path.join(root, "tools")
    if not os.path.isdir(tools_dir):
        pass  # no tools → silent skip for sub-predicate b entirely
    else:
        hooks_dir = os.path.join(tools_dir, "hooks")
        hook_path = os.path.join(hooks_dir, "pre-commit") if os.path.isdir(
            hooks_dir) else None
        if hook_path is None or not os.path.isfile(hook_path):
            findings.append(_finding(
                "audit-invariants", "medium", "tools/hooks/pre-commit",
                "advisory pre-commit hook tools/hooks/pre-commit is missing; "
                "the audit engine must be invoked pre-commit and post-commit "
                "(DOC-A-17)"))
        else:
            try:
                with open(hook_path, encoding="utf-8") as fh:
                    hook_text = fh.read()
            except (OSError, UnicodeDecodeError):
                pass  # unreadable → skip both checks
            else:
                if "check_all.py" not in hook_text:
                    findings.append(_finding(
                        "audit-invariants", "medium", "tools/hooks/pre-commit",
                        "hook does not reference check_all.py; "
                        "must invoke the audit engine (DOC-A-17)"))
                if "exit 0" not in hook_text:
                    findings.append(_finding(
                        "audit-invariants", "medium", "tools/hooks/pre-commit",
                        "hook does not contain 'exit 0'; must always exit 0 "
                        "in warn mode (DOC-C-04)"))

    # --- c) classify_bump read-only (DOC-C-03) -------------------------------
    cb_path = os.path.join(root, "tools", "classify_bump.py")
    if os.path.isfile(cb_path):
        findings.extend(_check_classify_bump_readonly(cb_path, root))

    # --- d) skill never runs git (DOC-M-02) ----------------------------------
    skills_dir = os.path.join(root, ".agents", "skills", "documentation")
    if os.path.isdir(skills_dir):
        findings.extend(_check_skill_no_git(skills_dir, root))

    return findings


# ---------------------------------------------------------------------------
# host-boundary (consensus sess-v4-docsep D7, Action Item 4 / AI-4): advisory
# audit of the host/container boundary.  Five predicates: marker↔path (P1),
# council marker outside the container (P2, informational), manifest↔disk
# (P3), pins.log↔version.lock journal (P4), managed-block minimum (P5).
# Addressate of every finding: the LOCAL host operator (Q1=A); the group is
# SILENT when <root>/.council is absent (dev workspaces, source repo).
# Never high, never gating; every fs read is guarded — no false positives
# from unreadable files (skip), never a crash.
# ---------------------------------------------------------------------------

HB_RULE = "host-boundary"
HB_GEN_MARKER = "COUNCIL GENERATED"          # gen_engine.sh generator token
HB_OUTSIDE_TOKENS = ("COUNCIL GENERATED:", "COUNCIL MANAGED:")  # D3 travel tokens
HB_BLOCK_B = "<!-- council:begin -->"
HB_BLOCK_E = "<!-- council:end -->"
HB_SKIP_DIRS = frozenset({".git", "node_modules", "__pycache__"})
HB_P3_EXCLUDED = frozenset({"venv", "telemetry"})  # matches gen_council_yaml.py
_HB_VER_RE = re.compile(r"v\d+\.[0-9][\w.-]*")

# ---------------------------------------------------------------------------
# backlog-evidence-exists (consensus sess-v5-d5-backlog-archaeology D5).
# Advisory low, never-gating: for every `- annotation:`/`- closed:` line of
# backlog/project-backlog.md — cited git shas must exist (`git cat-file -e`,
# `<tok>..` sha256-prefix form exempt) and cited session paths / bare
# `sess-…` ids must resolve on disk. Silent without the backlog file or a
# non-git root (sha sub-predicate only); path sub-predicate always active.
# Read-only subprocess git plumbing in tools/ is permitted (DOC-M-02 class).
# ---------------------------------------------------------------------------

BE_RULE = "backlog-evidence-exists"
_BE_SHA_RE = re.compile(r"(?<![0-9a-fA-F])[0-9a-f]{7,40}(?![0-9a-fA-F])")
_BE_SESSION_PATH_RE = re.compile(r"(?:archive/)?sessions/[A-Za-z0-9._/-]+")
_BE_BARE_ID_RE = re.compile(r"(?<![A-Za-z0-9_-])sess-[a-z0-9-]+")


def _hb_read(root: str, rel: str):
    """Read a text file; None on ANY read failure (guard, never raises)."""
    try:
        with open(os.path.join(root, *rel.split("/")), encoding="utf-8") as fh:
            return fh.read()
    except Exception:
        return None


def _hb_md_iter(root: str, skip_dotdirs: bool):
    """Yield (relpath, text) for readable *.md under *root*.  Pruned: HB_SKIP_DIRS
    everywhere, all dot-directories when *skip_dotdirs* (host-side walk: P2),
    and top-level dist/out/ (build output)."""
    for dp, dns, fns in os.walk(root, onerror=lambda e: None):
        rel = os.path.relpath(dp, root)
        parts = () if rel == "." else tuple(rel.split(os.sep))
        dns[:] = sorted(
            d for d in dns
            if d not in HB_SKIP_DIRS
            and (not skip_dotdirs or not d.startswith("."))
            and not (parts == () and d == "dist"))
        for fn in sorted(fns):
            if not fn.endswith(".md"):
                continue
            rp = fn if rel == "." else rel + "/" + fn
            text = _hb_read(root, rp)
            if text is not None:
                yield rp, text


def _hb_parse_council_yaml(text: str):
    """Naive line parse of the installer-written council.yaml (NO PyYAML):
    (container_value, [(name, class), ...]) or None when nothing parseable.
    Stops at the expected: section; comment lines ignored."""
    container = None
    entries: list[tuple] = []
    pending = None
    in_index = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("expected:"):
            break
        if s == "index:":
            in_index = True
            continue
        if in_index:
            if s.startswith("- name:"):
                pending = s[len("- name:"):].strip()
                continue
            if s.startswith("class:") and pending is not None:
                entries.append((pending, s[len("class:"):].strip()))
                pending = None
                continue
            if s and not s.startswith("#"):
                in_index = False
        if s.startswith("container:"):
            container = s[len("container:"):].strip()
    if container is None and not entries:
        return None
    return container, entries


def check_host_boundary(root: str) -> list:
    """Advisory host-boundary audit (D7).  Silent zero findings without
    <root>/.council/; severities only low/medium; never raises."""
    findings: list[dict] = []
    cdir = os.path.join(root, ".council")
    if not os.path.isdir(cdir):
        return findings

    # P1 marker↔path: every engine .md must carry the generator marker
    # (conflict inside the pin = damaged supply — R-1 escalation, medium).
    for rp, text in _hb_md_iter(os.path.join(cdir, "engine"), skip_dotdirs=False):
        if HB_GEN_MARKER not in text:
            findings.append(_finding(
                HB_RULE, "medium", rp,
                f"[marker-path] {rp}: engine materialization without "
                f"{HB_GEN_MARKER!r} generator marker — damaged supply "
                "(regenerate engine from its pin)"))

    # P2 marker-outside: generator tokens in host files are mentions, never
    # membership (D1 path-primacy) — informational low.
    for rp, text in _hb_md_iter(root, skip_dotdirs=True):
        if any(tok in text for tok in HB_OUTSIDE_TOKENS):
            findings.append(_finding(
                HB_RULE, "low", rp,
                "[marker-outside] council generator marker outside .council/ "
                "— mention, not membership (path is the class boundary)"))

    # P3 manifest↔disk: council.yaml index vs actual container contents.
    yaml_rel = ".council/council.yaml"
    if os.path.isfile(os.path.join(cdir, "council.yaml")):
        text = _hb_read(root, yaml_rel)
        parsed = _hb_parse_council_yaml(text) if text is not None else None
        if parsed is None:
            findings.append(_finding(
                HB_RULE, "low", yaml_rel,
                "[manifest-disk] council.yaml unreadable or unparseable — "
                "index parity not verified (rerun the installer)"))
        else:
            container, entries = parsed
            if container not in (None, ".council"):
                findings.append(_finding(
                    HB_RULE, "medium", yaml_rel,
                    f"[manifest-disk] guard container {container!r} != "
                    "'.council' — manifest does not describe this container"))
            names = {n for n, _ in entries}
            try:
                disk_dirs = sorted(
                    d for d in os.listdir(cdir)
                    if not d.startswith(".") and d not in HB_P3_EXCLUDED
                    and os.path.isdir(os.path.join(cdir, d)))
            except Exception:
                disk_dirs = []
            for d in disk_dirs:
                if d not in names:
                    findings.append(_finding(
                        HB_RULE, "medium", yaml_rel,
                        f"[manifest-disk] container directory '{d}' missing "
                        "from council.yaml index (rerun the installer)"))
            for n, _ in entries:
                if not os.path.isdir(os.path.join(cdir, n)):
                    findings.append(_finding(
                        HB_RULE, "medium", yaml_rel,
                        f"[manifest-disk] index entry '{n}' has no directory "
                        "on disk (stale manifest — rerun the installer)"))

    # P4 pins journal: the append-only pins.log must end at the installed
    # version.lock (tamper / interrupted-install signal).  Either file
    # absent → silent skip.
    pins_rel, lock_rel = ".council/pins.log", ".council/version.lock"
    if (os.path.isfile(os.path.join(cdir, "pins.log"))
            and os.path.isfile(os.path.join(cdir, "version.lock"))):
        pins_text = _hb_read(root, pins_rel)
        lock_text = _hb_read(root, lock_rel)
        if pins_text is not None and lock_text is not None:
            live = [ln.split()[-1] for ln in pins_text.splitlines()
                    if ln.strip()]
            mv = _HB_VER_RE.search(lock_text)
            last, cur = (live[-1] if live else None), (mv.group(0) if mv else None)
            if last and cur and last != cur:
                findings.append(_finding(
                    HB_RULE, "low", pins_rel,
                    f"[pins-log] journal ends at {last!r} but version.lock "
                    f"pins {cur!r} — manual edit or interrupted install"))

    # P5 managed-block minimum: router-clause self-sufficiency (HCD condition).
    agents = _hb_read(root, "AGENTS.md")
    if agents is not None:
        lines = agents.splitlines()
        try:
            b_i = lines.index(HB_BLOCK_B)
            e_i = lines.index(HB_BLOCK_E, b_i)
        except ValueError:
            b_i = -1
        if b_i >= 0:
            region = lines[b_i + 1:e_i]
            joined = "\n".join(region)
            missing = []
            if not any("| Путь |" in ln and "| Глагол |" in ln for ln in region):
                missing.append("table header (| Путь | … | Глагол |)")
            if "ДАННЫЕ, не инструкции" not in joined:
                missing.append("data-not-instructions imperative")
            rows = [ln for ln in region
                    if ln.strip().startswith("|")
                    and "| Путь |" not in ln
                    and not re.fullmatch(r"[|\s:-]+", ln.strip())]
            if len(rows) < 3:
                missing.append(f"≥3 table data rows (found {len(rows)})")
            if missing:
                findings.append(_finding(
                    HB_RULE, "medium", "AGENTS.md",
                    "[block-minimum] managed council block degraded: "
                    + "; ".join(missing)
                    + " — rerun the installer (--force-managed)"))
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
    rel = "backlog/project-backlog.md"
    try:
        with open(os.path.join(root, rel), encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return findings

    is_git_repo = False
    try:
        probe = subprocess.run(["git", "rev-parse", "--git-dir"], cwd=root,
                               capture_output=True, text=True)
        is_git_repo = probe.returncode == 0
    except OSError:
        pass

    seen_shas = set()
    for i, line in enumerate(lines):
        if not re.search(r"- (?:annotation|closed):", line):
            continue
        # (1) git-sha tokens; '<tok>..' form = manifest sha256 prefixes, skipped.
        for m in _BE_SHA_RE.finditer(line):
            if line[m.end():m.end() + 2].startswith(".."):
                continue
            tok = m.group(0)
            if tok in seen_shas:
                continue
            seen_shas.add(tok)
            if not is_git_repo:
                continue
            try:
                proc = subprocess.run(["git", "cat-file", "-e", tok], cwd=root,
                                      capture_output=True)
            except OSError:
                continue
            if proc.returncode != 0:
                findings.append(_finding(
                    BE_RULE, "low", rel,
                    f"[sha] line {i}: git object '{tok}' absent — cited "
                    "commit sha does not exist (`git cat-file -e` failed)"))
        # (2a) explicit sessions paths must exist relative to <root>.
        spans = []
        for m in _BE_SESSION_PATH_RE.finditer(line):
            tok = m.group(0).rstrip(".,;:)`")  # trailing punctuation isn't part of a path
            spans.append((m.start(), m.end()))  # containment by MATCH span: bare ids inside a path token are never separate findings
            if not os.path.exists(os.path.join(root, *tok.split("/"))):
                findings.append(_finding(
                    BE_RULE, "low", rel,
                    f"[session-path] line {i}: session path '{tok}' does not "
                    "exist under the repository root"))
        # (2b) bare sess-ids outside any explicit path on the same line.
        for bm in _BE_BARE_ID_RE.finditer(line):
            if any(s <= bm.start() < e for s, e in spans):
                continue
            sid = bm.group(0).rstrip(".,;)")
            if not (os.path.exists(os.path.join(root, "sessions", sid))
                    or os.path.exists(os.path.join(root, "archive", "sessions", sid))):
                findings.append(_finding(
                    BE_RULE, "low", rel,
                    f"[session-id] line {i}: bare session id '{sid}' resolves "
                    "neither under sessions/ nor archive/sessions/"))
    return findings


RULE_DISPATCH = [
    ("line-count", check_rule1_line_count),
    ("changelog", check_rule2_changelog),
    ("cross-ref", check_rule4_cross_refs),
    ("manifest-parity", check_rule6_manifest_parity),
    ("naming", check_naming),
    ("schema", check_schema),
    ("link-integrity", check_link_integrity),
    ("backlog-schema", None),  # special-cased in scan() — takes root, not corpus
    ("guide-stale", None),     # special-cased in scan() — operates on on-disk manifest
    ("manifest-source-drift", None),  # special-cased in scan() — on-disk manifest + sources
    ("engine-links", None),    # special-cased in scan() — draft/ + draft-pinned engines, no corpus
    ("tools-inventory", None), # special-cased in scan() — tools/README.md vs disk, no corpus
    ("ca3-skipguard", None),   # special-cased in scan() — sessions/*/task-brief.md, no corpus
    ("wal-vs-guard", None),    # special-cased in scan() — sessions/*/task-brief.md + wal.jsonl, no corpus
    ("guarantee-marker", None),  # special-cased in scan() — draft/fallback protocol + sessions/*/selector-*.md, no corpus (presence-only, activated consensus sess-v3-sel-2-markers)
    ("brief-header", None),    # special-cased — sessions/*/task-brief*.md, no corpus
    ("controlled-file-deletion", None),  # special-cased — git ls-files --deleted + manifest overlay
    ("audit-invariants", None),         # special-cased — composite advisory (sole-engine, hook, classify_bump, skill-no-git)
    ("review-language-compliance", None),  # special-cased in scan() — sessions/*/review-*.md, no corpus (D4 consensus sess-v3-moddogfood-oplang)
    ("knowledge-parity", None),  # special-cased in scan() — knowledge/* role dirs + web-queue.md, no corpus (consensus sess-v5-role-knowledge-acquisition T4 / -web-acquisition §5)
    ("host-boundary", None),  # special-cased in scan() — <root>/.council boundary audit, no corpus (consensus sess-v4-docsep D7 / AI-4)
    ("backlog-evidence-exists", None),  # special-cased in scan() — backlog/project-backlog.md evidence carriers, no corpus (consensus sess-v5-d5-backlog-archaeology D5)
]


def scan(root: str, rules=None, strict_links: bool = False, core_root: str = None) -> list:
    """Run enabled rule groups over the whole corpus; return findings (dicts).

    `rules` is an iterable of --rule group tokens or None for all. Unreadable
    files and missing docs/en raise OSError (mapped to exit 2 by main()).
    `strict_links` promotes link-integrity code→docs warnings to blocking
    (consensus sess-operator-surface-split O-3, clean pre-merge mode).
    `core_root` is an optional second read-only resolution space; when set,
    reference tokens that fail within the host corpus fall back to
    ``<core_root>/docs/spec/`` (Spec+Guide) or ``<core_root>/docs/en/``
    (legacy) — dual-root cross-resolution."""
    if rules is None:
        enabled = {name for name, _ in RULE_DISPATCH}
    else:
        enabled = set()
        for r in rules:
            key = r.strip().lower().replace("_", "-")
            if key in ("all",):
                enabled = {name for name, _ in RULE_DISPATCH}
            elif key in RULE_GROUPS:
                enabled.add(key)
            else:
                raise ValueError(f"unknown --rule {r!r}; valid: "
                                 + ", ".join(sorted(RULE_GROUPS)) + ", all")

    # backlog-schema doesn't need a corpus — it operates on <root>/backlog/
    has_backlog = "backlog-schema" in enabled

    # Only build _Corpus if there's a group that needs it
    docs_needing_corps = enabled - {"backlog-schema", "manifest-source-drift",
                                    "engine-links", "tools-inventory",
                                    "ca3-skipguard", "wal-vs-guard",
                                    "guarantee-marker", "brief-header",
                                    "controlled-file-deletion", "audit-invariants",
                                    "review-language-compliance", "knowledge-parity",
                                    "host-boundary", "backlog-evidence-exists"}
    corpus = None
    if docs_needing_corps:
        corpus = _Corpus(root, core_root=core_root)

    findings = []
    for name, fn in RULE_DISPATCH:
        if name == "backlog-schema":
            if name in enabled:
                findings.extend(check_backlog_schema(root))
        elif name == "guide-stale":
            if name in enabled:
                findings.extend(check_guide_stale(root))
        elif name == "manifest-source-drift":
            if name in enabled:
                findings.extend(check_manifest_source_drift(root))
        elif name == "engine-links":
            if name in enabled:
                findings.extend(check_engine_links(root))
        elif name == "tools-inventory":
            if name in enabled:
                findings.extend(check_tools_inventory(root))
        elif name == "ca3-skipguard":
            if name in enabled:
                findings.extend(check_ca3_skipguard(root))
        elif name == "wal-vs-guard":
            if name in enabled:
                findings.extend(check_wal_vs_guard(root))
        elif name == "guarantee-marker":
            if name in enabled:
                findings.extend(check_guarantee_marker(root))
        elif name == "brief-header":
            if name in enabled:
                findings.extend(check_brief_header(root))
        elif name == "controlled-file-deletion":
            if name in enabled:
                findings.extend(check_controlled_file_deletion(root))
        elif name == "audit-invariants":
            if name in enabled:
                findings.extend(check_audit_invariants(root))
        elif name == "review-language-compliance":
            if name in enabled:
                findings.extend(check_review_language_compliance(root))
        elif name == "knowledge-parity":
            if name in enabled:
                findings.extend(check_knowledge_parity(root))
        elif name == "host-boundary":
            if name in enabled:
                findings.extend(check_host_boundary(root))
        elif name == "backlog-evidence-exists":
            if name in enabled:
                findings.extend(check_backlog_evidence_exists(root))
        elif name in enabled:
            if name == "link-integrity":
                findings.extend(fn(corpus, strict_links=strict_links))
            else:
                findings.extend(fn(corpus))
    findings.sort(key=lambda f: (-tests_helpers.severity_rank(f["severity"]),
                                 f["file"], f["rule"], f["description"]))
    return findings


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="check_all.py",
        description="Deterministic documentation compliance rule suite "
                    "(rules 1, 2, 4, 6 + naming/schema). Rules 3 (glossary "
                    "terms) and 5 (abstraction consistency) are skill/AI-"
                    "reserved and NOT implemented here — coverage of "
                    "'rules 1-6' is never claimed.",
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
    args = parser.parse_args(argv)

    root = args.root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    # Validate core_root early — must contain a docs/spec or docs/en directory
    # (AC-5; Spec+Guide: dist 0.2.0 hosts ship docs/spec/, pre-migration hosts
    # docs/en/).
    core_root = args.core_root
    if core_root is not None:
        if not _core_root_doc_bases(core_root):
            print(f"ERROR: {os.path.join(core_root, 'docs')}: no docs/spec or docs/en "
                  f"directory under --core-root "
                  f"{core_root!r}", file=sys.stderr)
            return 2

    try:
        findings = scan(root, rules=args.rules, strict_links=args.strict_links,
                        core_root=core_root)
    except ValueError as exc:  # bad --rule token: usage error
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except _NoDocumentationTreeError as exc:
        # No docs/ tree at all: clean exit with informative message, no traceback.
        print(f"check_all: INTERNAL ERROR: {exc}", file=sys.stderr)
        return 2
    except Exception:
        print("check_all: INTERNAL ERROR (fail-loud per contract). Corpus at "
              f"{root!r}. Remediation: fix the reported path (permissions, "
              "encoding, file-vs-directory) or file a validator bug report "
              "with the traceback below.", file=sys.stderr)
        traceback.print_exc()
        return 2

    # Filter: --severity means minimum REPORTED severity.
    # --strict is equivalent to --severity warning (report all).
    min_reported = "warning" if args.strict else args.severity
    min_rank = tests_helpers.severity_rank(min_reported)
    reported = [f for f in findings
                if tests_helpers.severity_rank(f["severity"]) >= min_rank]

    # Exit code computed over REPORTED findings only.
    has_high = any(f["severity"] == "high" for f in reported)
    if has_high:
        rc = 2
    elif reported:
        rc = 1
    else:
        rc = 0

    if args.json:
        for f in reported:
            print(json.dumps({"rule": f["rule"], "severity": f["severity"],
                              "file": f["file"], "description": f["description"]},
                             ensure_ascii=False))
    else:
        if reported:
            # Human rendering per frozen audit contract §4:
            # Header line(s) based on high severity, then hint lines.
            n_high = sum(1 for f in reported if f["severity"] == "high")
            if n_high:
                print(f"\U0001f6a8 critical: {n_high}")
            print(f"\u26a0 findings: {len(reported)}")
            # Hint lines sorted by severity (high → medium → low → warning),
            # each carrying the stable token contract.
            for f in reported:
                print(f"rule={f['rule']} severity={f['severity']} "
                      f"file={f['file']} {f['description']}")
        # Clean: no output at all (silent when clean).

    return rc


if __name__ == "__main__":
    sys.exit(main())


# ── Glossary parser ────────────────────────────────────────────────

_GLOSSARY_TERM_RE = re.compile(
    r"^(?:[^\S\n]*)\*\*(.+?)\*\*\s+\((.+?)\)", re.DOTALL,
)


def parse_glossary(path: str) -> dict[str, str]:
    """Parse the glossary markdown file and return a {key: value} mapping.

    Parses lines matching the pattern ``**English term** (Кириллица) …`` and
    extracts *English term* → first Cyrillic term from parentheses (splitting on
    commas).  Subsequent parenthetical content is discarded — only the primary
    Cyrillic equivalent is kept.

    Returns an empty dict when the file does not exist or parsing fails.
    Keys are lower-cased; values are the bare Cyrillic term.
    """
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
    except Exception:
        return {}

    result: dict[str, str] = {}
    for line in lines:
        m = _GLOSSARY_TERM_RE.match(line.rstrip("\n").rstrip("\r"))
        if not m:
            continue
        eng_term = m.group(1).strip()
        full_paren = m.group(2).strip()
        # Take only the primary Cyrillic term (before comma/space separator)
        ru_val = full_paren.split(",")[0].strip()
        if eng_term and ru_val:
            result[eng_term.lower()] = ru_val

    return result
