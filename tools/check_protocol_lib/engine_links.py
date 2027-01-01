"""Engine-links advisory of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Forbidden engine-source link forms (documentation-rules §7.9):
backticked ``../docs/…md`` / ``draft/…md`` tokens in ``draft/`` and
draft-pinned engine sources; the frozen v1 (origin/-pinned) engine is
exempt. Warning severity, never gating.
"""
import os
import re

from .finding import _finding

#: Fenced-code and HTML-comment patterns for the protocol engine's private
#: visible-line filter (the document corpus layer owns its own copy in the
#: document home).
_FENCE_RE = re.compile(r"^\s*(```|~~~)")
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->")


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

#: Forbidden engine-source markdown link token (documentation-rules §7.9):
#: a backticked .md path carrying a ../docs/ or draft/ prefix. These resolve
#: in NEITHER consumption context (source dir nor materialized .engine/ tree)
#: and caused the third-time class (consensus sess-fix-engine-links). Warning
#: severity: the pre-commit block hook greps severity=high, so a high finding
#: from an advisory check would gate — violating never-gating.
_ENGINE_FORBIDDEN_LINK_RE = re.compile(
    r"`((?:\.\./docs/|draft/)[A-Za-z0-9._/-]+\.md)`"
)


def _engine_md_files(abs_dir: str) -> list:
    """Sorted ``*.md`` paths under ``abs_dir``; [] when unreadable."""
    try:
        return sorted(
            os.path.join(abs_dir, n)
            for n in os.listdir(abs_dir)
            if n.endswith(".md")
        )
    except OSError:
        return []


def _engine_dist_source_tag(engine_dir: str) -> str:
    """``tag=`` value of the engine's DIST-SOURCE file; "" when absent."""
    ds = os.path.join(engine_dir, "DIST-SOURCE")
    if not os.path.isfile(ds):
        return ""
    try:
        with open(ds, encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("tag="):
                    return line.split("=", 1)[1].strip()
    except OSError:
        pass
    return ""


def _engine_anchor_pinned(tag: str) -> bool:
    """True for frozen v1 / anchor-pinned engines (exempt per §1.5 / Q3)."""
    return tag.startswith("origin/") or tag in (
        "v1-latest", "v1-stable", "v2-pre-dev"
    )


def _engine_link_source_spaces(root: str) -> list:
    """Engine-source markdown files to inspect (documentation-rules §7.9).

    The ``draft/`` working copy plus every materialized ``.engine/<dir>/`` whose
    DIST-SOURCE ``tag=`` is a draft pin (NOT an ``origin/…`` / v1 anchor: the
    frozen v1 tree is exempt per AGENTS.md §1.5 / operator decision Q3). Returns
    a list of file paths (relative to root)."""
    paths = []

    draft = os.path.join(root, "draft")
    if os.path.isdir(draft):
        paths.extend(os.path.relpath(p, root)
                     for p in _engine_md_files(draft))

    engine_root = os.path.join(root, ".engine")
    if os.path.isdir(engine_root):
        for d in sorted(os.listdir(engine_root)):
            ed = os.path.join(engine_root, d)
            if not os.path.isdir(ed):
                continue
            tag = _engine_dist_source_tag(ed)
            # v1 / anchor-pinned engines (origin/…, v1-*/v2-pre-dev) are frozen
            # operational history — exempt (§1.5, Q3).
            if _engine_anchor_pinned(tag):
                continue
            paths.extend(os.path.relpath(p, root)
                         for p in _engine_md_files(ed))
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