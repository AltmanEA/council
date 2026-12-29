"""Built-in stdlib YAML-subset dumper (manifest module, private).

Emits the ``documents`` mapping body in classic block style: 2-space
indentation, block sequences indented under their key, insertion key order
preserved, no line wrapping ever, Unicode verbatim, LF-only output ending
with a newline. Scalars are plain when unambiguous, single-quoted (doubled
``'``) when a plain form would re-resolve to a non-string (YAML 1.1 bool/null
lookalikes, numbers, dates, sexagesimals, indicator/whitespace hazards), and
double-quoted with escapes when the string contains control characters.
Stdlib only — no ``yaml``/PyYAML.
"""
from __future__ import annotations

import re

# --- scalar-resolution lookalike patterns (YAML 1.1 resolver semantics) ---

_BOOL_RE = re.compile(
    r"^(?:yes|Yes|YES|no|No|NO|true|True|TRUE|false|False|FALSE"
    r"|on|On|ON|off|Off|OFF)$")
_NULL_RE = re.compile(r"^(?:~|null|Null|NULL)$")
_INT_RE = re.compile(
    r"^(?:[-+]?0b[0-1_]+|[-+]?0[0-7_]+|[-+]?(?:0|[1-9][0-9_]*)"
    r"|[-+]?0x[0-9a-fA-F_]+|[-+]?[1-9][0-9_]*(?::[0-5]?[0-9])+)$")
_FLOAT_RE = re.compile(
    r"^(?:[-+]?(?:[0-9][0-9_]*)\.[0-9_]*(?:[eE][-+][0-9]+)?"
    r"|\.[0-9][0-9_]*(?:[eE][-+][0-9]+)?"
    r"|[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+\.[0-9_]*"
    r"|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))$")
_DATE_RE = re.compile(
    r"^(?:[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]"
    r"|[0-9][0-9][0-9][0-9]-[0-9][0-9]?-[0-9][0-9]?"
    r"(?:[Tt]|[ \t]+)[0-9][0-9]?:[0-9][0-9]:[0-9][0-9](?:\.[0-9]*)?"
    r"(?:[ \t]*(?:Z|[-+][0-9][0-9]?(?::[0-9][0-9])?))?)$")
_INDICATORS = "-?:,[]{}#&*!|>'\"%@`"
_CTRL_ESCAPES = {"\b": "\\b", "\t": "\\t", "\n": "\\n", "\f": "\\f",
                 "\r": "\\r", "\v": "\\v"}


def _needs_quotes(text: str) -> bool:
    """True when a plain emission of ``text`` would not read back as itself."""
    if not text or text != text.strip():
        return True
    if text[0] in _INDICATORS or text[:2] in ("- ", "? ", ": "):
        return True
    if "#" in text or ":" in text:
        return True
    if _BOOL_RE.match(text) or _NULL_RE.match(text):
        return True
    if _INT_RE.match(text) or _FLOAT_RE.match(text) or _DATE_RE.match(text):
        return True
    return False


def _quote_single(text: str) -> str:
    """Single-quoted form; embedded quotes doubled."""
    return "'" + text.replace("'", "''") + "'"


def _quote_double(text: str) -> str:
    """Double-quoted form with escapes (control characters and quotes)."""
    out = ['"']
    for ch in text:
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch in _CTRL_ESCAPES:
            out.append(_CTRL_ESCAPES[ch])
        elif ord(ch) < 0x20 or ord(ch) == 0x7F or ch in "\u2028\u2029\ufeff":
            out.append(f"\\u{ord(ch):04X}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _has_control(text: str) -> bool:
    """True when any char needs a double-quote escape."""
    return any(ord(c) < 0x20 or ord(c) == 0x7F
               or c in "\u2028\u2029\ufeff" for c in text)


def _scalar(value) -> str:
    """Format one scalar value as a YAML token."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _float_token(value)
    text = str(value)
    if _has_control(text):
        return _quote_double(text)
    if _needs_quotes(text):
        return _quote_single(text)
    return text


def _float_token(value: float) -> str:
    """Canonical float text: repr with inf/nan YAML spellings."""
    if value != value:
        return ".nan"
    if value == float("inf"):
        return ".inf"
    if value == float("-inf"):
        return "-.inf"
    return repr(value)


def _key(key) -> str:
    """Mapping key token: plain when safe, else quoted (ambiguous keys)."""
    if isinstance(key, str):
        if _needs_quotes(key) or _has_control(key):
            return _quote_double(key) if _has_control(key) else _quote_single(key)
        return key
    return _scalar(key)


def _emit_pair(indent: int, key, value, out: list) -> None:
    """One ``key: value`` line; nested collections go on following lines."""
    prefix = " " * indent
    if isinstance(value, dict):
        if not value:
            out.append(f"{prefix}{_key(key)}: {{}}")
            return
        out.append(f"{prefix}{_key(key)}:")
        _emit_mapping(indent + 2, value, out)
    elif isinstance(value, list):
        if not value:
            out.append(f"{prefix}{_key(key)}: []")
            return
        out.append(f"{prefix}{_key(key)}:")
        _emit_sequence(indent + 2, value, out)
    else:
        out.append(f"{prefix}{_key(key)}: {_scalar(value)}")


def _emit_mapping(indent: int, mapping: dict, out: list) -> None:
    """Block mapping at ``indent``; insertion order preserved."""
    for key, value in mapping.items():
        _emit_pair(indent, key, value, out)


def _emit_sequence(indent: int, items: list, out: list) -> None:
    """Block sequence at ``indent``; mappings inline after the dash,
    continuation keys at ``indent + 4``."""
    for item in items:
        prefix = " " * indent
        if isinstance(item, dict) and item:
            first = next(iter(item.items()))
            out.append(f"{prefix}- {_key(first[0])}: "
                       f"{_inline_or_block(first[1])}")
            rest = list(item.items())[1:]
            if rest:
                _emit_mapping(indent + 2, dict(rest), out)
        elif isinstance(item, (dict, list)):
            out.append(f"{prefix}-")
            if item:
                inner = indent + 2
                if isinstance(item, dict):
                    _emit_mapping(inner, item, out)
                else:
                    _emit_sequence(inner, item, out)
        else:
            out.append(f"{prefix}- {_scalar(item)}")


def _inline_or_block(value) -> str:
    """Right-hand side of a `- key:` line: inline scalar or empty collection
    marker; non-empty collections continue on following lines."""
    if isinstance(value, dict):
        return "{}" if not value else ""
    if isinstance(value, list):
        return "[]" if not value else ""
    return _scalar(value)


def dump_manifest(entries: list) -> str:
    """The ``documents:`` YAML body for ``entries`` (no preamble/marker)."""
    out: list = []
    if not entries:
        return "documents: []\n"
    out.append("documents:")
    _emit_sequence(2, entries, out)
    return "\n".join(out) + "\n"