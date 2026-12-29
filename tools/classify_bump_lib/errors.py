"""Exception type behind the ``classify-bump`` facade."""
from __future__ import annotations


class ClassifyError(Exception):
    """Fatal refusal: usage, unknown id, unreadable input, or corpus error."""