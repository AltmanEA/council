"""Typed error model of the ``manifest`` module (private; contract-change C5).

Frozen dataclasses with value equality; stdlib only. ``errors`` elements from
``build_entries`` / ``generate`` are always ``ManifestError`` or
``NoDocumentsError`` — never plain strings (contract-change C5).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ManifestError:
    """One corpus-level failure (contract-change C5).

    ``kind``: ``"parse"`` | ``"read"`` | ``"duplicate"``; ``filename``: corpus-
    relative path of the offending file; ``reason``: what went wrong.
    ``str(err) == "<filename>: <reason>"``.
    """

    kind: str
    filename: str
    reason: str

    def __str__(self) -> str:
        return f"{self.filename}: {self.reason}"


@dataclass(frozen=True)
class NoDocumentsError:
    """Empty-corpus marker (contract-change C5); ``str`` stays ``"no-documents"``."""

    def __str__(self) -> str:
        return "no-documents"