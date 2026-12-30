"""Flow layer of the built-in stdlib YAML-subset parser for ``docmeta``.

Recursive descent over flow sequences ``[...]`` and flow mappings ``{...}``
(nested collections, quoted and plain scalars). Malformed/unclosed
brackets/quotes raise ValueError; deeply nested input propagates Python's
RecursionError untouched (parked contract observation — no iterative
fallback, no depth cap). Duplicate keys (contract-change C6): a repeated
resolved key within a flow mapping fails closed with YamlParseError (no
last-wins). Stdlib only.
"""
from __future__ import annotations

from .yaml_scalar import YamlParseError, read_quoted, resolve_scalar

_CLOSERS = {"[": "]", "{": "}"}


def parse_flow(text: str, i: int) -> tuple[object, int]:
    """Parse the flow collection starting at the opening bracket ``text[i]``;
    return (value, index just past the closing bracket)."""
    opener = text[i]
    closer = _CLOSERS[opener]
    i = _skip_space(text, i + 1)
    items: list = []
    if i < len(text) and text[i] == closer:
        return _finish(opener, items), i + 1
    while True:
        if i >= len(text) or text[i] in "\n\r":
            raise YamlParseError(f"unclosed flow collection (missing '{closer}')")
        if text[i] == closer:
            return _finish(opener, items), i + 1
        if text[i] in "]}":
            raise YamlParseError(f"mismatched flow close '{text[i]}'")
        if opener == "{" and text[i] != closer:
            item, i = _parse_flow_pair(text, i)
        else:
            item, i = parse_flow_value(text, i)
        items.append(item)
        i = _skip_space(text, i)
        if i < len(text) and text[i] == ",":
            i = _skip_space(text, i + 1)
        elif i >= len(text) or text[i] in "\n\r" or text[i] != closer:
            raise YamlParseError(
                f"expected ',' or '{closer}' in flow collection")


def _scan_plain(text: str, i: int) -> int:
    """Plain scalar end in a flow context: stops at newline, `,`/`]`/`}`, at
    a quote opening a quoted run, or end of text."""
    n = len(text)
    j = i
    while j < n:
        c = text[j]
        if c in ",]}\n\r":
            break
        if c in "\"'" and j > i:
            break
        j += 1
    return j


def _parse_flow_pair(text: str, i: int) -> tuple[tuple, int]:
    """Parse a flow-mapping entry ``key: value``; returns ((key, value), end
    just past the value). The key is the plain/quoted run up to its colon."""
    if text[i] in "\"'":
        key, i = read_quoted(text, i)
    else:
        end = _scan_key(text, i)
        key = resolve_scalar(text[i:end].strip())
        i = end
    i = _skip_space(text, i)
    if i >= len(text) or text[i] != ":":
        raise YamlParseError("expected ':' in flow mapping pair")
    i = _skip_space(text, i + 1)
    value, i = parse_flow_value(text, i)
    return (key, value), i


def _scan_key(text: str, i: int) -> int:
    """Plain key end: stops at the first `:` followed by space/`,`/`}`/`]`/
    newline, or at the structural end used by ``_scan_plain``."""
    n = len(text)
    j = i
    while j < n:
        c = text[j]
        if c == ":":
            nxt = text[j + 1] if j + 1 < n else ""
            if nxt in ("", " ", "\t", ",", "}", "]", "\n", "\r"):
                return j
        if c in ",]}\n\r":
            break
        if c in "\"'" and j > i:
            break
        j += 1
    return _scan_plain(text, i)


def parse_flow_value(text: str, i: int) -> tuple[object, int]:
    """Parse one flow value: nested collection, quoted scalar or plain scalar
    (plain cut at `,`/`]`/`}`/newline)."""
    if i >= len(text) or text[i] in "\n\r":
        return None, i
    if text[i] in "[{":
        return parse_flow(text, i)
    if text[i] in "\"'":
        raw, end = read_quoted(text, i)
        return raw, end
    end = _scan_plain(text, i)
    return resolve_scalar(text[i:end]), end


def _skip_space(text: str, i: int) -> int:
    while i < len(text) and text[i] in " \t":
        i += 1
    return i


def _finish(opener: str, items: list) -> object:
    if opener == "[":
        return items
    pairs = {}
    for key, value in items:
        if key in pairs:
            raise YamlParseError(f"duplicate flow key {key!r}")
        pairs[key] = value
    return pairs