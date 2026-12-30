"""Text and IO primitives behind the ``bump-version`` facade.

Newline-preserving document rewrite, changelog prepend, and atomic binary
write; error strings are preserved verbatim from the pre-change module.
Header geometry (H1 detection, comment skipping, metadata-block span) is
delegated to the shared ``header_geometry`` facade (contract-change C9);
imports are stdlib + facades only, no PyYAML.
"""
from __future__ import annotations

import os
import re
import tempfile

import header_geometry

from bump_version_lib.errors import BumpError

#: Matches a frontmatter `Version:` line inside the metadata block.
_VERSION_LINE_RE = re.compile(r"^(?P<indent>[ \t]*)Version:[ \t]*(?P<rest>[^\r\n]*)(?P<eol>\r\n|\n|\r)?$")


def read_text(path: str) -> str:
    """Read a file preserving line endings verbatim (universal newlines off)."""
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def rewrite_document_version(text: str, new_version: str, file: str) -> str:
    """Return ``text`` with ONLY the metadata-block Version line replaced.

    The metadata block geometry comes from the shared ``header_geometry``
    facade (contract-change C9): the first `# ` line, blank-line/complete-
    single-line-HTML-comment skipping, then the contiguous non-blank run
    (same rule as docmeta.parse_header; single source).
    """
    lines = text.splitlines(keepends=True)
    loc = header_geometry.locate_header(lines)
    if loc is None:
        raise BumpError(f"{file}: no H1 heading (`# ` title line) found")
    _, start, end = loc
    hits = [j for j in range(start, end) if _VERSION_LINE_RE.match(lines[j])]
    if len(hits) != 1:
        raise BumpError(f"{file}: expected exactly one `Version:` line in the metadata "
                        f"block, found {len(hits)} (line-based rewrite unsupported here)")
    m = _VERSION_LINE_RE.match(lines[hits[0]])
    lines[hits[0]] = f"{m.group('indent')}Version: {new_version}{m.group('eol') or ''}"
    return "".join(lines)


def prepend_changelog(text: str, entry_line: str) -> str:
    """Insert ``entry_line`` as the first line (changelogs are newest-first,
    verified in CHANGELOGS/*.changes.md), preserving the file's newline style."""
    eol = "\r\n" if "\r\n" in text else ("\r" if "\r" in text and "\n" not in text else "\n")
    return entry_line + eol + text


def atomic_write(path: str, data: bytes) -> None:
    """Atomic binary write (mkstemp in target dir + os.replace); bytes exact."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path),
                               prefix="." + os.path.basename(path) + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise