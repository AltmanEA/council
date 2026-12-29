"""Line-accounting geometry of the ``tests_helpers`` module.

Private module: only the facade ``tools/tests_helpers.py`` re-exports these
names (``__all__`` there is the contract; everything here may change freely).
Imports ``re`` and ``__future__`` only — no project module, no third party.
"""
from __future__ import annotations

import re

#: Docassist D7-a metadata comment lines — kept verbatim alongside
#: ``tests_helpers_lib.headings.DOCASSIST_META_RE`` so this module stays
#: self-contained (lib modules import ``re``/``__future__`` only).
DOCASSIST_META_RE = re.compile(r"^\s*<!--\s*@(?:id|annotation|version|status|changelog):.*-->\s*$")


def meta_block_span(lines) -> tuple:
    """Span (start, end) of the metadata block in the canonical header layout.

    Same geometry tools/docmeta.py parses: first `# ` H1 line, then blank
    lines, then a contiguous run of non-blank lines. Returns (start, end)
    where end is EXCLUSIVE; (0, 0) when no H1 exists (file is a parse error
    anyway; counted as 0 metadata lines).
    """
    h1_index = None
    for i, line in enumerate(lines):
        if line.startswith("# "):
            h1_index = i
            break
    if h1_index is None:
        return (0, 0)
    i = h1_index + 1
    # D7-a coexistence: a docassist document metadata comment (the
    # `<!-- @id: D-… -->` line stamped under H1) is metadata too — skip it
    # (and any blanks) so the frontmatter block directly after is still
    # recognised as the metadata block.
    while i < len(lines) and (not lines[i].strip() or DOCASSIST_META_RE.match(lines[i])):
        i += 1
    start = i
    while i < len(lines) and lines[i].strip():
        i += 1
    return (start, i)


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