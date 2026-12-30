#!/usr/bin/env python3
"""Document header (frontmatter) parser and validator for Council docs.

Thin facade: the implementation lives under ``tools/docmeta_lib/`` (private
layout; nothing there is a public contract — this file's ``__all__`` is).
Import layout: the ``tools/`` directory on ``sys.path`` and a top-level
``import docmeta``; dependencies are the Python stdlib (built-in
YAML-subset parser; no ``yaml``/PyYAML, no third-party imports) plus the
``header_geometry`` facade (header geometry; contract-change C9). Pure
functions, no CLI ``main``, no side effects, no filesystem writes.

Canonical header format (documentation-rules §2.2, configuration-guide §Manifest Field
Provenance): first `# ` H1 line, then a contiguous block of `Key: value`
lines (no blank lines inside the block) parsed by the built-in stdlib
YAML-subset parser as a single mapping. Blank lines between H1 and the block
are tolerated.
Complete single-line HTML comments (``<!-- … -->``, the docassist metadata
line form) adjacent to the H1 or inside the block are transparent — skipped
when locating the block and excluded from the YAML (D7-a, 2026-12-18,
docassist coexistence; a line opening a comment without closing it stays and
fails closed as unparsable YAML).

Recognized keys: id, title, Version, Status, Abstraction, references
(YAML flow list), allow_non_index_paths (bool), changelog-path, type,
spec_refs. Unknown keys are tolerated but reported as low findings;
`Last Modified` is tolerated but reported as a deprecated warning.
NEVER silent-skip. Exception: under archive path prefixes (:data:`is_archived`)
the retired translation-era key `has_translation` is silently tolerated
(ARCHIVE_LEGACY_KEYS) — archived frontmatter is read-only history; all other
unknown keys there still find.
"""
from docmeta_lib.model import (
    ARCHIVE_LEGACY_KEYS,
    ARCHIVE_PREFIXES,
    KNOWN_KEYS,
    REQUIRED_KEYS,
    VERSION_RE,
    DocMetaError,
    HeaderData,
    is_archived,
)
from docmeta_lib.parser import parse_header
from docmeta_lib.validator import validate

__all__ = [
    "DocMetaError",
    "HeaderData",
    "REQUIRED_KEYS",
    "KNOWN_KEYS",
    "ARCHIVE_PREFIXES",
    "ARCHIVE_LEGACY_KEYS",
    "is_archived",
    "parse_header",
    "validate",
    "VERSION_RE",
]

#: Version format (X|X.Y|X.Y.Z)(-draft)?; ``VERSION_RE`` is the public
#: version regex exported by ``tools/docmeta.py`` in ``__all__`` (operator
#: decision 2026-12-28, point 5; single public name since contract-change
#: C10).