"""Text and IO primitives behind the ``bump-version`` facade.

Newline-preserving document rewrite, changelog prepend, and atomic binary
write; error strings are preserved verbatim from the pre-change module.
"""
from __future__ import annotations

import os
import re
import tempfile

from bump_version_lib.errors import BumpError

#: Matches a frontmatter `Version:` line inside the metadata block.
_VERSION_LINE_RE = re.compile(r"^(?P<indent>[ \t]*)Version:[ \t]*(?P<rest>[^\r\n]*)(?P<eol>\r\n|\n|\r)?$")


def read_text(path: str) -> str:
    """Read a file preserving line endings verbatim (universal newlines off)."""
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def _is_complete_comment(line: str) -> bool:
    """Complete single-line HTML comment (docassist metadata line form).

    An unclosed comment (opening ``<!--`` without ``-->``) is NOT a complete
    comment and stays in the metadata block (fail closed).
    """
    s = line.strip()
    return s.startswith("<!--") and s.endswith("-->") and len(s) > 7


def rewrite_document_version(text: str, new_version: str, file: str) -> str:
    """Return ``text`` with ONLY the metadata-block Version line replaced.

    The metadata block is defined exactly as docmeta.parse_header does: the
    first `# ` line, then blank-line skip, then the contiguous non-blank run.
    """
    lines = text.splitlines(keepends=True)
    try:
        h1 = next(i for i, ln in enumerate(lines) if ln.startswith("# "))
    except StopIteration:
        raise BumpError(f"{file}: no H1 heading (`# ` title line) found") from None

    # D7-a tolerance, mirrored from docmeta.parse_header: complete single-line
    # HTML comments (docassist metadata lines) adjacent to H1 or inside the
    # block are skipped when locating the block and never count as Version
    # lines; an unclosed comment stays in the block (fail closed).
    i = h1 + 1
    while i < len(lines) and (not lines[i].strip() or _is_complete_comment(lines[i])):
        i += 1
    start = i
    while i < len(lines) and lines[i].strip():
        i += 1
    hits = [j for j in range(start, i) if _VERSION_LINE_RE.match(lines[j])]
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