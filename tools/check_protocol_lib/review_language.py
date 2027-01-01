"""Review-language-compliance advisory of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely.  Presence-only scanner of role-review files carrying unexplained
technical tokens (session/backlog identifiers and long all-caps acronyms)
with no Russian plain-language gloss on the same line.  Advisory LOW,
never-gating; consensus sess-v3-moddogfood-oplang D4.  Exact gloss-
delimiter semantics, token ordering and ``unexplained_token(...)``
message copied verbatim from the pre-split monolith.
"""
import os
import re

from .finding import _finding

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


def _line_matches(line: str) -> list:
    """All D4 tokens on one line as ``(token, start_pos)`` pairs in order of
    appearance (T1 first, then T2; the original token order)."""
    matches: list[tuple[str, int]] = []  # (token, start_pos)
    for m in _REVIEW_T1_RE.finditer(line):
        matches.append((m.group(), m.start()))
    for m in _REVIEW_T2_RE.finditer(line):
        matches.append((m.group(), m.start()))
    return matches


def _first_position_order(matches: list) -> list:
    """Deduplicate identical tokens by first position; return
    ``(token, pos)`` pairs sorted by position."""
    seen_on_line: dict[str, int] = {}
    for tok, pos in matches:
        if tok not in seen_on_line:
            seen_on_line[tok] = pos
    return sorted(seen_on_line.items(), key=lambda x: x[1])


def _unexplained_token(line: str, tok: str, pos: int) -> bool:
    """Gloss suppression per spec predicate contract: True when the token
    at *pos* on *line* carries no Russian plain-language gloss (flag it)."""
    suffix_start = pos + len(tok)
    if suffix_start >= len(line):
        # Token at end of line: no delimiter follows → flag
        return True
    # Find first non-whitespace char after token
    rest = line[suffix_start:].lstrip(" ")
    if not rest:
        # Only whitespace remains → no delimiter → flag
        return True
    ch = rest[0]
    if not _is_gloss_delim(ch):
        # First non-space char is not a gloss delimiter → flag
        return True
    # Delimiter present — check for Cyrillic on same line at/after token pos
    if not _CYRILLIC_RE.search(line[pos:]):
        # No Cyrillic on same line → English-only gloss → flag
        return True
    # else: glossed with Cyrillic → suppress
    return False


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
            for tok, pos in _first_position_order(_line_matches(line)):
                if not _unexplained_token(line, tok, pos):
                    continue
                if tok in flagged_set:
                    continue
                flagged_set.add(tok)
                flagged_order.append(tok)
        if flagged_order:
            first_flagged = flagged_order[0]  # first-appearance-order in file
            findings.append(_finding(
                "review-language-compliance", "low", rel,
                f"unexplained_token({first_flagged}) ({len(flagged_set)} flagged)"
            ))
    return findings