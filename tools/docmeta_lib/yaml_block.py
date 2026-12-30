"""Block-level descent of the built-in stdlib YAML-subset parser.

Owns ``loads(text)`` (the entry point ``docmeta_lib.parser`` calls) and the
private ``YamlParseError``. Supported subset: block mappings (nested by
indentation), block sequences of scalars / flow collections / inline mappings
with continuation keys, flow collections, plain and quoted scalars, `#`
comments. Unsupported syntax fails closed with ``YamlParseError``. Duplicate
keys (contract-change C6): a repeated resolved key within any block mapping
fails closed with ``YamlParseError`` (no last-wins). Stdlib only. Every parse
helper returns ``(value, next_line_index)``.
"""
from __future__ import annotations

from .yaml_flow import parse_flow
from .yaml_scalar import YamlParseError, read_quoted, resolve_scalar, strip_comment

_UNSUPPORTED_FIRST = ("&", "*", "!", "|", ">")


def loads(text: str):
    """Parse a YAML-subset document; returns Python objects. The root is
    usually a mapping; scalars and sequences parse too — the caller decides
    what is acceptable."""
    lines = _check_document(text.split("\n"))
    i = _skip_blank(lines, 0)
    if i >= len(lines):
        return None
    value, nxt = _parse_node(lines, i, _indent_of(lines[i]))
    if nxt != len(lines):
        raise YamlParseError(f"unexpected line {nxt + 1}: {lines[nxt].strip()!r}")
    return value


def _check_document(lines: list[str]) -> list[str]:
    """Fail closed on document-level syntax outside the subset."""
    for idx, line in enumerate(lines):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        indent = line[:len(line) - len(line.lstrip())]
        if "\t" in indent:
            raise YamlParseError(f"tab in indentation at line {idx + 1}")
        if s in ("---", "...") or s.startswith("%") or s.startswith("? "):
            raise YamlParseError(f"unsupported syntax at line {idx + 1}: {s!r}")
    return lines


def _is_blank_or_comment(line: str) -> bool:
    s = line.strip()
    return not s or s.startswith("#")


def _skip_blank(lines: list[str], i: int) -> int:
    while i < len(lines) and _is_blank_or_comment(lines[i]):
        i += 1
    return i


def _indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _parse_node(lines: list[str], i: int, indent: int) -> tuple[object, int]:
    """Parse a mapping or sequence node at indentation ``indent``; returns
    (value, first line past the node)."""
    body = lines[i].strip()
    if body.startswith("- "):
        return _parse_seq(lines, i, indent)
    if _key_of(body) is None:
        return _parse_scalar_root(lines, i, indent)
    return _parse_map(lines, i, indent)


def _key_of(body: str):
    """The raw key text of a ``key:`` mapping line, or None."""
    if ":" not in body:
        return None
    raw_key, _, _ = body.partition(":")
    if not raw_key.strip():
        return None
    return raw_key.strip()


def _parse_scalar_root(lines: list[str], i: int, indent: int) -> tuple[object, int]:
    """Root scalar document (``some body text``); nothing may follow it."""
    nxt = _skip_blank(lines, i + 1)
    if nxt < len(lines) and _indent_of(lines[nxt]) >= indent:
        raise YamlParseError(f"expected 'key: value', got {lines[nxt].strip()!r}")
    return _inline_value(lines[i].strip()), nxt


def _parse_map(lines: list[str], i: int, indent: int) -> tuple[dict, int]:
    result: dict = {}
    while i < len(lines):
        i = _skip_blank(lines, i)
        if i >= len(lines) or _indent_of(lines[i]) < indent:
            break
        line = lines[i]
        if _indent_of(line) > indent:
            raise YamlParseError(f"unexpected indentation at line {i + 1}")
        body = line.strip()
        if body.startswith("- "):
            raise YamlParseError(f"unexpected sequence item at line {i + 1}")
        key = _key_of(body)
        if key is None:
            raise YamlParseError(f"expected 'key: value', got {body!r}")
        _, _, rest = body.partition(":")
        value, i = _value_or_child(lines, i, indent, rest.strip())
        resolved = resolve_scalar(key)
        if resolved in result:
            raise YamlParseError(f"duplicate key {key!r}")
        result[resolved] = value
    return result, i


def _value_or_child(lines: list[str], i: int, indent: int,
                    rest: str) -> tuple[object, int]:
    """Right-hand side of ``key:``: inline value, a nested block child, or
    None (empty value). Returns (value, next line index)."""
    if rest:
        if rest[0] in _UNSUPPORTED_FIRST:
            raise YamlParseError(f"unsupported value syntax {rest[0]!r}")
        return _inline_value(rest), i + 1
    j = _skip_blank(lines, i + 1)
    if j < len(lines) and _indent_of(lines[j]) > indent:
        return _parse_node(lines, j, _indent_of(lines[j]))
    return None, i + 1


def _inline_value(text: str) -> object:
    """Value written on the same line as its key (or as a `- ` item)."""
    if not text:
        return None
    if text[0] in _UNSUPPORTED_FIRST:
        raise YamlParseError(f"unsupported value syntax {text[0]!r}")
    if text[0] in "[{":
        return _flow_value(text)
    if text[0] in "\"'":
        raw, _ = read_quoted(text, 0)
        return raw
    return resolve_scalar(strip_comment(text))


def _flow_value(text: str) -> object:
    """Parse a leading flow collection; trailing text after the closer is an
    error (the flow layer stops at the closer and the rest is garbage)."""
    value, end = parse_flow(text + "\n", 0)
    tail = strip_comment(text[end:]).strip()
    if tail:
        raise YamlParseError(f"trailing text after value: {tail!r}")
    return value


def _parse_seq(lines: list[str], i: int, indent: int) -> tuple[list, int]:
    items = []
    while i < len(lines):
        i = _skip_blank(lines, i)
        if i >= len(lines) or _indent_of(lines[i]) != indent:
            break
        body = lines[i].strip()
        if not body.startswith("- "):
            break
        value, i = _parse_item(lines, i, indent, body)
        items.append(value)
    return items, i


def _parse_item(lines: list[str], i: int, indent: int,
                body: str) -> tuple[object, int]:
    """One `- ` item: nested item (``- - x``), inline mapping with
    continuation keys, flow collection, or scalar."""
    rest = body[2:].strip()
    if not rest:
        j = _skip_blank(lines, i + 1)
        if j < len(lines) and _indent_of(lines[j]) > indent:
            return _parse_node(lines, j, _indent_of(lines[j]))
        return None, i + 1
    if rest.startswith("- "):
        return _parse_seq(lines, i, indent + 2)
    if rest[0] not in "[{\"'" and _key_of(rest) is not None:
        return _parse_item_mapping(lines, i, indent)
    return _inline_value(rest), i + 1


def _parse_item_mapping(lines: list[str], i: int, indent: int) -> tuple[dict, int]:
    """``- key: value`` item: first entry after the dash, continuation
    entries aligned after the dash at greater indentation."""
    result: dict = {}
    inner = indent + 2
    body = lines[i].strip()[2:]
    key = _key_of(body)
    _, _, first_rest = body.partition(":")
    value, j = _value_or_child(lines, i, inner, first_rest.strip())
    result[resolve_scalar(key)] = value
    return result, _continuation(lines, j, inner, result)


def _continuation(lines: list[str], j: int, inner: int,
                  result: dict) -> int:
    """Consume aligned continuation ``key: value`` lines of an item mapping."""
    while j < len(lines):
        j = _skip_blank(lines, j)
        if j >= len(lines) or _indent_of(lines[j]) != inner:
            break
        body = lines[j].strip()
        if body.startswith("- "):
            break
        key = _key_of(body)
        if key is None:
            break
        _, _, rest = body.partition(":")
        value, j = _value_or_child(lines, j, inner, rest.strip())
        resolved = resolve_scalar(key)
        if resolved in result:
            raise YamlParseError(f"duplicate key {key!r}")
        result[resolved] = value
    return j