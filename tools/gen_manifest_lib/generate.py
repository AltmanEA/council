"""Orchestration: entry building -> rendering -> manifest text (private).

``generate`` is the single composition point of the pipeline: it calls
``build_entries`` and renders only a clean corpus — parse errors block
rendering, an empty corpus is refused with the ``"no-documents"`` sentinel.
The non-empty guard lives here (``render`` has none by contract).
"""
from __future__ import annotations

from .entries import build_entries
from .render import render


def generate(root: str) -> tuple:
    """Generate manifest text for ``root``; returns (text, errors)."""
    entries, errors = build_entries(root)
    if errors:
        return None, errors
    if not entries:
        # Non-empty guard: if no tree root yielded docs, refuse silently.
        return None, ["no-documents"]
    return render(entries), []