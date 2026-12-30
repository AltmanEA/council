"""Line-accounting geometry of the ``tests_helpers`` module.

Private module: only the facade ``tools/tests_helpers.py`` re-exports these
names (``__all__`` there is the contract; everything here may change freely).
Header geometry is delegated to the ``header_geometry`` facade (contract-change
C9): single source shared with ``docmeta`` and ``bump_version``. Imports
``__future__`` and ``re`` (for ``DOCASSIST_META_RE``) from stdlib plus the
``header_geometry`` facade — no other project module, no third party.
"""
from __future__ import annotations

import re

import header_geometry

#: Docassist D7-a metadata comment lines — kept verbatim alongside
#: ``tests_helpers_lib.headings.DOCASSIST_META_RE``; used only for the narrow
#: body stamps in ``content_line_count`` (not by the block geometry, which is
#: delegated to ``header_geometry``).
DOCASSIST_META_RE = re.compile(r"^\s*<!--\s*@(?:id|annotation|version|status|changelog):.*-->\s*$")


def meta_block_span(lines) -> tuple:
    """Span (start, end) of the metadata block in the canonical header layout.

    Geometry delegated to the ``header_geometry`` facade (single source with
    ``docmeta`` / ``bump_version``): first `# ` H1 line, then blank lines and
    complete single-line HTML comments are skipped, then the contiguous run of
    non-blank lines. Returns (start, end) where end is EXCLUSIVE; (0, 0) when
    no H1 exists (file is a parse error anyway; counted as 0 metadata lines).
    Generators are accepted (the facade materializes them); None/non-iterable
    and non-string lines propagate the same caller errors as before.
    """
    loc = header_geometry.locate_header(lines)
    if loc is None:
        return (0, 0)
    return (loc[1], loc[2])


def content_line_count(text: str) -> int:
    """Content lines for rule-1 (line-count). FORMULA:

        content_lines = total_lines - metadata_block_lines - blank_lines
                        - docassist_meta_comment_lines

    where total_lines = len(text.splitlines()); metadata_block_lines = the
    contiguous `Key: value` block located by meta_block_span() (the H1 line
    itself counts as content); blank_lines = lines that are empty or
    whitespace-only, excluding those already inside the metadata block;
    docassist_meta_comment_lines = D7-a `<!-- @id: … -->` metadata comments
    outside the metadata block (stamping is metadata, §7.3).
    """
    lines = text.splitlines()
    start, end = meta_block_span(lines)
    total = len(lines)
    meta = end - start
    blank = sum(
        1 for i, ln in enumerate(lines)
        if not ln.strip() and not (start <= i < end)
    )
    # D7-a coexistence: docassist metadata comment lines (`<!-- @id: … -->`
    # under headings) are metadata per documentation-rules §7.3 ("excluding
    # metadata") and never count as content.
    stamp_meta = sum(
        1 for i, ln in enumerate(lines)
        if DOCASSIST_META_RE.match(ln) and not (start <= i < end)
    )
    return total - meta - blank - stamp_meta