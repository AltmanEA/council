"""Link-integrity pass of the check-all module (O-3, consensus
sess-operator-surface-split): docs→manifest registration and code→docs
reference checks.

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Logic, message strings and severities copied verbatim from the
pre-split monolith; oversized bodies are split into cohesive helpers
with identical control flow.
"""
import ast
import io
import os
import tokenize

from .constants import _LINK_DOC_PATH_RE, LINK_INTEGRITY_CODE_DIRS
from .corpus import _visible_lines
from .finding import _finding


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
    return {entry["path"] for entry in data["documents"]
            if isinstance(entry, dict) and isinstance(entry.get("path"), str)}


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
            findings.append(_link_doc_finding(root, rel, token, idx,
                                              exists_host))
    return findings


def _link_doc_finding(root: str, rel: str, token: str, idx: int,
                      exists_host: bool) -> dict:
    """One docs→manifest finding: missing on disk vs unregistered (split
    helper; exact original message wording preserved)."""
    return _finding(
        "docs-manifest-link", "high", rel,
        f"link-integrity docs→manifest: {token!r} on line {idx + 1} is "
        f"{'not a file under root' if not exists_host else 'not registered in docs-manifest.yaml'}"
        f" — hard fail (O-3, ADR-003 precedent)")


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
    comments, fallback = _tokenize_comments(src_bytes)
    if fallback is not None:
        return fallback
    out = list(comments)
    try:
        tree = ast.parse(source, filename=abs_path)
    except SyntaxError:
        return out
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef,
                             ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = ast.get_docstring(node, clean=False)
            if doc:
                out.extend(_docstring_lines(node, doc))
    return out


def _tokenize_comments(src_bytes: bytes):
    """(comment tokens, raw-line fallback) for one Python source; the
    fallback list is returned when tokenization fails (split helper for
    _code_comment_texts — file is broken for other tools too;
    link-integrity must not crash the suite)."""
    source = src_bytes.decode("utf-8", errors="replace")
    try:
        toks = list(tokenize.tokenize(io.BytesIO(src_bytes).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        fallback = []
        for i, line in enumerate(source.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("#"):
                fallback.append((i, line))
        return [], fallback
    return [(tok.start[0], tok.string) for tok in toks
            if tok.type == tokenize.COMMENT], None


def _docstring_lines(node, doc: str) -> list:
    """(line_no, line) pairs of one docstring, Module anchored at line 1
    (split helper for _code_comment_texts)."""
    start = getattr(node, "lineno", 1)
    if isinstance(node, ast.Module):
        start = 1
    return [(start + off, dline) for off, dline in enumerate(doc.splitlines())]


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
        findings.extend(_code_dir_findings(corpus, base, registered=registered,
                                           severity=severity,
                                           strict_links=strict_links))
    return findings


def _code_dir_findings(corpus: "_Corpus", base: str, registered: set,
                       severity: str, strict_links: bool) -> list:
    """Walk one package dir under root and collect its code→docs findings
    (split helper for check_link_integrity; LINK_INTEGRITY_CODE_DIRS is
    empty, so this pass is inert by contract)."""
    findings = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
        for name in sorted(filenames):
            if not name.endswith(".py"):
                continue
            abs_path = os.path.join(dirpath, name)
            rel = os.path.relpath(abs_path, corpus.root).replace("\\", "/")
            for lineno, text in _code_comment_texts(abs_path):
                for m in _LINK_DOC_PATH_RE.finditer(text):
                    findings.extend(_token_findings(
                        corpus, m.group(1), lineno, rel, registered,
                        severity, strict_links))
    return findings


def _token_findings(corpus: "_Corpus", token: str, lineno: int, rel: str,
                    registered: set, severity: str,
                    strict_links: bool) -> list:
    """Findings for one docs/... token inside one code comment/docstring
    (split helper for _code_dir_findings; exact original wording)."""
    if token in registered:
        return []
    if os.path.isfile(os.path.join(corpus.root, *token.split("/"))):
        # exists on disk but unregistered is a manifest concern; for
        # warn-only code refs, existence is enough to pass (worktree
        # drift tolerance)
        if strict_links:
            return [_finding(
                "code-docs-link", severity, rel,
                f"link-integrity code→docs: {token!r} on "
                f"line {lineno} exists but is not "
                f"registered in docs-manifest.yaml "
                f"(promoted by --strict-links)")]
        return []
    return [_finding(
        "code-docs-link", severity, rel,
        f"link-integrity code→docs: {token!r} on line "
        f"{lineno} does not exist under root (warn-only; "
        f"--strict-links promotes to blocking)")]