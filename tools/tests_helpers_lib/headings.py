"""Constants and heading utilities of the ``tests_helpers`` module.

Private module: only the facade ``tools/tests_helpers.py`` re-exports these
names (``__all__`` there is the contract; everything here may change freely).
Imports ``re`` and ``__future__`` only — no project module, no third party.
"""
from __future__ import annotations

import re

#: Docassist D7-a metadata comment lines: the document metadata line under H1
#: and the bare element `@id` stamps under headings. They are metadata, not
#: content (documentation-rules §7.3 "excluding metadata").
DOCASSIST_META_RE = re.compile(r"^\s*<!--\s*@(?:id|annotation|version|status|changelog):.*-->\s*$")

#: Severity ordering used across the tool. ``warning`` is informational and
#: never blocking (legacy mapping in mvp-interfaces would fold it into medium,
#: but docmeta emits genuine warnings, e.g. last-modified-deprecated).
SEVERITY_LEVELS = {"warning": 0, "low": 1, "medium": 2, "high": 3}


def severity_rank(severity: str) -> int:
    """Numeric rank for a severity label; unknown labels rank as high (fail loud)."""
    return SEVERITY_LEVELS.get(severity, 3)


#: ATX headings only (per mvp-interfaces rule 4: "ATX headings").
#: Group 1: hashes; group 2: heading text.
ATX_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")


def heading_texts(lines) -> list:
    """Texts of all ATX headings, skipping fenced code blocks (``` or ~~~)."""
    texts = []
    in_fence = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = ATX_RE.match(line)
        if m:
            texts.append(m.group(2).strip())
    return texts


def slugify(heading: str) -> str:
    """GitHub-style anchor slug: lowercase, spaces -> hyphens, strip punctuation.

    Deliberately mirrors the three steps named in the Stage B plan; it is a
    pragmatic approximation (e.g. non-ASCII is kept, underscores kept) — false
    negatives are reported as medium findings, never high.
    """
    s = heading.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    return s.replace(" ", "-")