"""Public constants, error type and data type of the ``docmeta`` module.

Private module: only the facade ``tools/docmeta.py`` re-exports these names
(``__all__`` there is the contract; everything here may change freely).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

#: Required frontmatter keys (missing any of these is a parse error).
REQUIRED_KEYS = ("id", "Version", "Status", "Abstraction", "changelog-path")

#: Recognized frontmatter keys; anything else is an unknown-key finding.
#: `has_translation` retired from the schema with the Spec+Guide migration
#: (consensus sess-doc-redesign-spec-guide); it survives only as an
#: archive-legacy key below.
KNOWN_KEYS = REQUIRED_KEYS + (
    "title",
    "references",
    "allow_non_index_paths",
    "Last Modified",
    "type",
    "spec_refs",
)

#: Archive path prefixes: the audit corpus excludes these, and archive-legacy
#: frontmatter keys are tolerated there (single source for check_all.py and
#: direct validate() callers; consensus sess-v3-debt-sel5 D1). Extended with
#: `docs/archive/` (retired RU mirror tree, ru-legacy) over the former
#: check_all-local tuple.
ARCHIVE_PREFIXES = (
    "docs/en/archive/",
    "docs/ru/archive/",
    "docs/spec/archive/",
    "docs/guide/archive/",
    "docs/archive/",
)

#: Keys tolerated in archived frontmatter only (retired translation era).
ARCHIVE_LEGACY_KEYS = ("has_translation",)

#: Version format: (X|X.Y|X.Y.Z)(-draft)?. Public as ``VERSION_RE`` on the
#: facade (contract, operator decision 2026-12-28 point 5); the transitional
#: private alias ``_VERSION_RE`` is the same object, kept for the migrating
#: consumer ``tools/bump_version.py``.
_VERSION_RE = re.compile(r"^\d+(\.\d+){0,2}(-draft)?$")


def is_archived(rel: str) -> bool:
    """True when *rel* is under an archive path prefix."""
    return rel.startswith(ARCHIVE_PREFIXES)


class DocMetaError(Exception):
    """Fatal header parse error for ``filename`` with human-readable ``reason``."""

    def __init__(self, filename: str, reason: str) -> None:
        super().__init__(f"{filename}: {reason}")
        self.filename = filename
        self.reason = reason


@dataclass
class HeaderData:
    """Parsed canonical document header.

    h1_title: text of the first `# ` heading (always present on success).
    fields:   mapping of frontmatter key -> parsed value (strings, bools, lists).

    The dead ``warnings`` field was removed by contract-change C4
    (2026-12-30); it never carried data and passing ``warnings=`` now
    raises ``TypeError``.
    """

    h1_title: str
    fields: dict = field(default_factory=dict)