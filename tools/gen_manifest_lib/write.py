"""Atomic regeneration of ``<root>/docs-manifest.yaml`` (manifest module, private).

``write`` is the module's only filesystem mutation. Generation errors
(``ManifestError`` / ``NoDocumentsError``, contract-change C5) print an
``ERROR`` line per item to stderr and return 2 without touching the target
file. Success writes via ``tempfile.mkstemp``
(``dir=root``, ``prefix=".docs-manifest."``, ``suffix=".tmp"``), UTF-8 with
``newline="\n"``, then ``os.replace(tmp, target)`` and returns 0. Any
``BaseException`` removes the temp file if it exists and re-raises (fail-loud;
no partial target). Repeated writes produce identical bytes.
"""
from __future__ import annotations

import os
import tempfile

from .check import print_errors
from .generate import generate


def write(root: str) -> int:
    """Atomic regeneration into <root>/docs-manifest.yaml. No partial writes."""
    text, errors = generate(root)
    if errors:
        print_errors(errors, root)
        return 2
    target = os.path.join(root, "docs-manifest.yaml")
    fd, tmp = tempfile.mkstemp(dir=root, prefix=".docs-manifest.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(tmp, target)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return 0