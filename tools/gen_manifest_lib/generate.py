"""Orchestration: entry building -> rendering -> manifest text (private).

``generate`` is the single composition point of the pipeline: it calls
``build_entries`` and renders only a clean corpus — corpus errors block
rendering; an empty corpus is refused with a typed ``NoDocumentsError``
(contract-change C5). The non-empty guard lives here (``render`` has none by
contract).
"""
from __future__ import annotations

from .entries import build_entries
from .errors import NoDocumentsError
from .render import render


def generate(root: str) -> tuple:
    """Generate manifest text for ``root``; returns (text, errors) with typed
    error objects (contract-change C5: ``ManifestError`` / ``NoDocumentsError``)."""
    entries, errors = build_entries(root)
    if errors:
        return None, errors
    if not entries:
        # Non-empty guard: if no tree root yielded docs, refuse silently.
        return None, [NoDocumentsError()]
    return render(entries), []