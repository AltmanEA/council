"""Shared brief I/O helpers of the check-protocol module.

Private module: only the facade ``tools/check_protocol.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Shared by ca3-skipguard, brief-header and wal-vs-guard: field
declaration parsing and session task-brief discovery.
"""
import os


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


def _field_declared(value_line: str, key: str) -> bool:
    """True when the line is a field declaration of ``key`` with a non-empty
    value, tolerating a trailing annotation after the value (for presence-only
    keys such as ``ca3_skipped``/``ca3_skip_reason``: e.g.
    ``- **ca3_skip_reason:** `meta` — исследовательский консилиум`` or
    ``- **ca3_skip_reason:** meta - note``). Unlike :func:`_field_declaration`
    the annotation may be introduced by a dash, not only ``(``; inline prose
    such as ``ca3_skip_reason: meta is documented`` stays rejected, and the
    line head must still be the key itself."""
    line = value_line.strip()
    comment_at = line.find("<!--")
    if comment_at != -1:
        line = line[:comment_at]
    line = line.lstrip("-*+ \t").strip()
    line = line.replace("**", "").replace("`", "").strip()
    head, sep, tail = line.partition(":")
    if not sep:
        head, sep, tail = line.partition("=")
    if not sep:
        return False
    if head.strip().lower() != key.lower():
        return False
    tokens = tail.strip().split()
    if not tokens:
        return False
    if len(tokens) == 1:
        return True
    nxt = tokens[1]
    return (nxt.startswith("(") or nxt.startswith("—")
            or nxt.startswith("–") or nxt == "-"
            or nxt.startswith("- "))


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