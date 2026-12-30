"""Header parsing for the ``docmeta`` module: ``parse_header`` and helpers.

Private module behind the facade ``tools/docmeta.py``. Parsing rules are the
preserved behaviour per the module contract (Appendix A1 of the pilot
consensus): first `# ` H1 anywhere in the text; a contiguous metadata block
after it; complete single-line HTML comments transparent (D7-a docassist
coexistence, 2026-12-18); block parsed with the built-in stdlib YAML-subset
parser (``docmeta_lib.yaml_block.loads``) as a single mapping; required keys
must be present and non-empty. Contract-change C9 (2026-12-30): header
geometry — H1 detection, complete-single-line HTML comment recognition, and
the metadata-block physical span — is delegated to the shared
``header_geometry`` facade (``locate_header``/``is_complete_comment``);
``parse_header`` behaviour is unchanged. Contract-change C3 (2026-12-30):
after the presence/empty check, strict schema types are enforced on the
normalized fields — required `id`/`Status`/`Abstraction`/`changelog-path`
must be strings; `Version` must be a string or a numeric YAML scalar
(int/float, bool excluded), numeric values normalized to their decimal
string form; optional `title`, when present and not None, must be a string;
unknown keys keep arbitrary YAML types. Contract-change C6 (2026-12-30):
duplicate YAML keys (any mapping — top-level, nested block, flow,
list-item) fail closed as `DocMetaError`. Contract-change C8-C (2026-12-30):
explicit metadata-block limits — a block line longer than 10000 characters
or a parsed container nested deeper than 50 levels (top-level mapping = 1,
each nested mapping/sequence +1, scalars +0) raises `DocMetaError`
(unparsable YAML metadata block); H1 and body lines are exempt from the
line limit. Stdlib plus the ``header_geometry`` facade — no
``yaml``/PyYAML.
"""
from __future__ import annotations

from datetime import date, datetime

import header_geometry

from .model import REQUIRED_KEYS, DocMetaError, HeaderData
from .yaml_block import YamlParseError, loads


#: Contract-change C8-C (2026-12-30): explicit metadata-block limits — a
#: block line longer than ``_MAX_LINE`` characters or a parsed container
#: nested deeper than ``_MAX_DEPTH`` levels (top-level mapping = 1, each
#: nested mapping/sequence +1, scalars +0) is rejected as an unparsable
#: metadata block.
_MAX_LINE = 10000
_MAX_DEPTH = 50


def _container_depth(value) -> int:
    """Maximum container nesting depth of a parsed YAML value (iterative;
    deep trees never hit Python's recursion limit). Top-level container = 1;
    each nested mapping/sequence adds 1; scalars add 0."""
    if not isinstance(value, (dict, list)):
        return 0
    stack = [(value, 1)]
    depth = 1
    while stack:
        node, level = stack.pop()
        depth = max(depth, level)
        if isinstance(node, dict):
            for child in node.values():
                if isinstance(child, (dict, list)):
                    stack.append((child, level + 1))
        else:
            for child in node:
                if isinstance(child, (dict, list)):
                    stack.append((child, level + 1))
    return depth


def _normalize_value(value):
    """Coerce YAML-parsed scalars: dates (e.g. Last Modified) -> ISO strings."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, list):
        return [_normalize_value(v) for v in value]
    return value


def _extract_block(lines: list[str], filename: str) -> tuple[int, str, list[str]]:
    """Locate the header via the ``header_geometry`` facade (contract-change
    C9) and return ``(h1_index, h1_title, block_lines)``.

    ``locate_header`` fixes the first raw `# ` H1 line, skips blanks and
    complete single-line HTML comments after it (D7-a docassist tolerance),
    and takes the contiguous non-blank physical span; complete comments
    inside the span stay inside it physically and are excluded here with
    ``is_complete_comment`` before parsing (an unclosed comment stays in
    the block and fails closed as unparsable YAML). No H1 -> the
    ``no H1 heading`` error; empty block -> missing-required-keys error.
    """
    loc = header_geometry.locate_header(lines)
    if loc is None:
        raise DocMetaError(filename, "no H1 heading (`# ` title line) found")
    h1_index, start, end = loc
    h1_title = lines[h1_index][2:].strip()
    block_lines = [ln for ln in lines[start:end]
                   if not header_geometry.is_complete_comment(ln)]
    if not block_lines:
        missing = ", ".join(REQUIRED_KEYS)
        raise DocMetaError(filename,
                           f"missing required key(s): {missing} (empty metadata block)")
    return h1_index, h1_title, block_lines


def _load_fields(block_lines: list[str], filename: str) -> dict:
    """Parse the block with the built-in stdlib YAML-subset parser; validate
    mapping/string keys; normalize. RecursionError from deeply nested flow
    input is converted to DocMetaError (contract-change C1), not propagated.
    Duplicate YAML keys (contract-change C6) surface here as DocMetaError
    ("unparsable YAML metadata block: ..."). Contract-change C8-C: a block
    line longer than 10000 characters or a parsed container nested deeper
    than 50 levels is likewise rejected ("unparsable YAML metadata block")."""
    for line in block_lines:
        if len(line) > _MAX_LINE:
            raise DocMetaError(
                filename,
                f"unparsable YAML metadata block: line longer than "
                f"{_MAX_LINE} characters ({len(line)})")
    try:
        data = loads("\n".join(block_lines))
    except RecursionError as exc:
        raise DocMetaError(filename, "unparsable YAML metadata block: nesting too deep") from exc
    except YamlParseError as exc:
        raise DocMetaError(filename, f"unparsable YAML metadata block: {exc}") from exc
    depth = _container_depth(data)
    if depth > _MAX_DEPTH:
        raise DocMetaError(
            filename,
            f"unparsable YAML metadata block: nesting deeper than "
            f"{_MAX_DEPTH} levels ({depth})")
    if data is None or not isinstance(data, dict):
        raise DocMetaError(filename, "metadata block is not a YAML mapping")
    fields = {}
    for key, value in data.items():
        if not isinstance(key, str):
            raise DocMetaError(filename, f"non-string metadata key: {key!r}")
        fields[key] = _normalize_value(value)
    return fields


def _check_required(fields: dict, filename: str) -> None:
    """Every REQUIRED_KEYS item must be present with a non-empty value."""
    missing = [k for k in REQUIRED_KEYS if k not in fields or fields[k] in (None, "")]
    if missing:
        raise DocMetaError(filename, "missing required key(s): " + ", ".join(missing))


#: Required string fields under contract-change C3 (REQUIRED_KEYS minus
#: ``Version``, which has its own string-or-numeric-scalar rule).
_STRICT_STR_KEYS = ("id", "Status", "Abstraction", "changelog-path")


def _check_strict_types(fields: dict, filename: str) -> None:
    """Contract-change C3: strict schema types; no ``str()`` coercion.

    Runs after the presence/empty check. Required id/Status/Abstraction/
    changelog-path values must be ``str``; ``Version`` must be a ``str`` or
    a numeric YAML scalar (int/float, bool excluded) — a numeric value is
    normalized in place to its decimal string form (``1`` -> ``"1"``);
    optional ``title``, when present and not ``None``, must be a ``str``.
    Unknown keys keep arbitrary YAML types.
    """
    for key in _STRICT_STR_KEYS:
        if not isinstance(fields[key], str):
            raise DocMetaError(
                filename,
                f"required key `{key}` must be a string, got "
                f"{type(fields[key]).__name__}")
    version = fields["Version"]
    if isinstance(version, bool) or not isinstance(version, (str, int, float)):
        raise DocMetaError(
            filename, "required key `Version` must be a string or a number, "
            f"got {type(version).__name__}")
    if not isinstance(version, str):
        fields["Version"] = str(version)
    title = fields.get("title")
    if title is not None and not isinstance(title, str):
        raise DocMetaError(
            filename, f"optional key `title` must be a string, got "
            f"{type(title).__name__}")


def parse_header(text: str, filename: str = "<string>") -> HeaderData:
    """Parse a canonical document header from ``text``.

    Returns HeaderData on success. Raises DocMetaError when: no H1 line is
    found, the metadata block is missing/unparsable/not a mapping, any
    required key (id, Version, Status, Abstraction, changelog-path) is
    absent or empty, or a C3 strict-type rule fails: a required string
    field is not a string, Version is neither string nor numeric scalar
    (numeric ones are normalized to their decimal string form), or a
    present non-None optional title is not a string. A repeated resolved
    YAML key in any mapping (contract-change C6) raises the unparsable-block
    error. A metadata-block line longer than 10000 characters or a parsed
    container nested deeper than 50 levels (contract-change C8-C) raises
    the same error; H1 and body lines are exempt from the line limit.
    Header geometry (H1 detection, comment recognition, block span) comes
    from the ``header_geometry`` facade (contract-change C9).
    """
    lines = text.splitlines()
    _, h1_title, block_lines = _extract_block(lines, filename)
    fields = _load_fields(block_lines, filename)
    _check_required(fields, filename)
    _check_strict_types(fields, filename)
    return HeaderData(h1_title=h1_title, fields=fields)