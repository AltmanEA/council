"""Header-geometry primitives shared by docmeta / tests_helpers / bump-version.

Private module: only the facade ``tools/header_geometry.py`` re-exports these
names (its ``__all__`` is the contract; everything here may change freely).
Imports ``__future__`` only — no project module, no third party, no IO.
"""
from __future__ import annotations


def is_complete_comment(line: str) -> bool:
    """True for a complete single-line HTML comment (``<!-- ... -->``).

    True iff ``line.strip()`` starts with ``"<!--"``, ends with ``"-->"``, and
    is longer than 7 characters — the same rule as docmeta's D7-a tolerance.
    An unclosed ``<!--``, ``<!---->`` (length 7), or a line with other text
    outside the comment is not a comment here.
    """
    s = line.strip()
    return s.startswith("<!--") and s.endswith("-->") and len(s) > 7


def locate_header(lines) -> tuple[int, int, int] | None:
    """Return ``(h1_index, start, end)`` of the header block, or ``None``.

    ``lines`` is any iterable of line strings; it is materialized, never
    mutated. The first raw line starting ``"# "`` (exact prefix; ``"## "`` and
    ``"#Tabbed"`` do not match) fixes ``h1_index``; from ``h1_index + 1``
    blank lines and complete single-line HTML comments are skipped, then the
    contiguous non-blank run is taken with ``start`` inclusive and ``end``
    exclusive (``start <= end``; an empty block gives ``start == end``).
    A complete comment inside the run is non-blank and stays inside the
    physical span ``[start, end)``; consumers exclude it with
    ``is_complete_comment``. No H1 -> ``None`` (not an exception); caller
    errors (``None``/non-iterable, non-string lines) propagate naturally.
    """
    lines = list(lines)
    h1_index = None
    for i, line in enumerate(lines):
        if line.startswith("# "):
            h1_index = i
            break
    if h1_index is None:
        return None
    i = h1_index + 1
    while i < len(lines) and (not lines[i].strip() or is_complete_comment(lines[i])):
        i += 1
    start = i
    while i < len(lines) and lines[i].strip():
        i += 1
    return (h1_index, start, i)