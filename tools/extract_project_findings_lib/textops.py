"""Normalisation & similarity metrics (verbatim behaviour from the monolith)."""
from __future__ import annotations

import hashlib
import re


def normalize(text: str) -> str:
    """Strip punctuation/case, collapse whitespace.

    Keeps alphanumerics, space, hyphen, underscore.
    """
    s = re.sub(r"[^a-z0-9 _-]", "", text.lower())
    return re.sub(r"\s+", " ", s).strip()


def _dedup_key(summary: str, impact: str) -> str:
    normed = normalize(summary + " " + impact)
    return hashlib.sha256(normed.encode("utf-8")).hexdigest()


def tokens_of(normalized: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", normalized)


def overlap_coefficient(a_tokens: set[str], b_tokens: set[str]) -> float:
    """Overlap coefficient: |A ∩ B| / min(|A|, |B|)."""
    inter = a_tokens & b_tokens
    mina = min(len(a_tokens), len(b_tokens))
    if mina == 0:
        return 0.0
    return len(inter) / mina