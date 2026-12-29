"""Exception type behind the ``bump-version`` facade."""
from __future__ import annotations


class BumpError(Exception):
    """Fatal refusal: validation, precondition, or post-write self-check."""