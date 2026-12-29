"""Scalar layer of the built-in stdlib YAML-subset parser for ``docmeta``.

Private module: plain-scalar recognition/resolution (contract rules), quoted
scalars with YAML escapes, comment stripping outside quotes, and the scalar
scanner shared by the flow and block layers. Stdlib only.
"""
from __future__ import annotations

import re

_INT_RE = re.compile(r"^[+-]?\d+$")
_FLOAT_RE = re.compile(r"^[+-]?(\d+\.\d*|\.\d+)([eE][+-]?\d+)?$")
_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_STAMP_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})$")
_TRUE_WORDS = frozenset(("true", "yes", "on"))
_FALSE_WORDS = frozenset(("false", "no", "off"))
_NULL_WORDS = frozenset(("", "~", "null"))
_HEX = "0123456789abcdefABCDEF"


class YamlParseError(ValueError):
    """Raised for unsupported/malformed YAML syntax (fail-closed)."""
_SIMPLE_ESCAPES = {
    "n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"',
    "/": "/", "b": "\b", "f": "\f",
}
_FIXED_ESCAPES = {"x": 2, "u": 4, "U": 8}


def resolve_scalar(text: str):
    """Resolve a plain/quoted scalar text to a Python value (contract rules).

    empty/`null`/`Null`/`NULL`/`~` -> None; YAML 1.1 booleans
    (true/false/yes/no/on/off, case-insensitive) -> bool; decimal ints;
    floats; ISO `YYYY-MM-DD` -> date; ISO `YYYY-MM-DD HH:MM:SS` or with `T`
    -> datetime; anything else stays a string (invalid date/datetime values
    included).
    """
    word = text.strip()
    low = word.lower()
    if word in _NULL_WORDS or low == "null":
        return None
    if low in _TRUE_WORDS:
        return True
    if low in _FALSE_WORDS:
        return False
    if _INT_RE.match(word):
        return int(word)
    if _FLOAT_RE.match(word):
        return float(word)
    m = _DATE_RE.match(word)
    if m:
        return _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = _STAMP_RE.match(word)
    if m:
        return _safe_datetime(m.groups())
    return word


def _safe_date(y: int, mo: int, d: int):
    try:
        from datetime import date
        return date(y, mo, d)
    except ValueError:
        return f"{y:04d}-{mo:02d}-{d:02d}"


def _safe_datetime(groups) -> object:
    from datetime import datetime
    y, mo, d, h, mi, s = (int(g) for g in groups)
    try:
        return datetime(y, mo, d, h, mi, s)
    except ValueError:
        return f"{y:04d}-{mo:02d}-{d:02d} {h:02d}:{mi:02d}:{s:02d}"


def strip_comment(text: str) -> str:
    """Cut a trailing `# ...` comment that starts after whitespace, outside
    quotes. A `#` inside quotes or glued to a token is preserved."""
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c in "\"'":
            i = skip_quoted(text, i)
        elif c == "#" and i > 0 and text[i - 1] in " \t":
            return text[:i].rstrip()
        else:
            i += 1
    return text


def skip_quoted(text: str, start: int) -> int:
    """Index just past the quoted scalar starting at ``start`` (unterminated
    quotes run to the end of the text)."""
    quote = text[start]
    i = start + 1
    n = len(text)
    while i < n:
        c = text[i]
        if quote == '"' and c == "\\":
            i += 2
            continue
        if c == quote:
            if quote == "'" and i + 1 < n and text[i + 1] == "'":
                i += 2
                continue
            return i + 1
        i += 1
    return n


def read_quoted(text: str, start: int) -> tuple[str, int]:
    """Read the quoted scalar starting at ``start``; return (value, end).

    Single quotes: `''` is an escaped quote, no other escapes. Double
    quotes: standard YAML escapes (``\\n \\t \\r \\\\ \\" \\/ \\b \\f`` plus
    ``\\xNN \\uNNNN \\UNNNNNNNN``). Unclosed quotes raise ValueError.
    """
    if text[start] == "'":
        return _read_single(text, start)
    return _read_double(text, start)


def _read_single(text: str, start: int) -> tuple[str, int]:
    i = start + 1
    n = len(text)
    parts: list[str] = []
    while i < n:
        if text[i] == "'":
            if i + 1 < n and text[i + 1] == "'":
                parts.append("'")
                i += 2
                continue
            return "".join(parts), i + 1
        parts.append(text[i])
        i += 1
    raise YamlParseError("unclosed single-quoted string")


def _read_double(text: str, start: int) -> tuple[str, int]:
    i = start + 1
    n = len(text)
    parts: list[str] = []
    while i < n:
        c = text[i]
        if c == '"':
            return "".join(parts), i + 1
        if c == "\\":
            chunk, i = _parse_escape(text, i)
            parts.append(chunk)
            continue
        parts.append(c)
        i += 1
    raise YamlParseError("unclosed double-quoted string")


def _parse_escape(text: str, i: int) -> tuple[str, int]:
    """Decode the escape at ``text[i]`` (a backslash); return (char, end)."""
    kind = text[i + 1] if i + 1 < len(text) else ""
    if kind in _SIMPLE_ESCAPES:
        return _SIMPLE_ESCAPES[kind], i + 2
    width = _FIXED_ESCAPES.get(kind)
    digits = text[i + 2:i + 2 + width] if width else ""
    if width is None or len(digits) != width or any(
            c not in _HEX for c in digits):
        raise YamlParseError(f"unknown escape '\\{kind}'")
    return chr(int(digits, 16)), i + 2 + width
