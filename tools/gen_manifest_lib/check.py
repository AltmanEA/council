"""Advisory byte-comparison of the generated manifest against on-disk (private).

``check`` never writes to the filesystem: generation errors print an ``ERROR``
line per item to stderr dispatching on the error type (contract-change C5: a
``NoDocumentsError`` gets the dedicated no-documents message; a
``ManifestError`` prints ``ERROR <str(err)>``) and return 2; a missing
on-disk manifest is treated as the empty string ``""``; an unreadable or
non-UTF-8 on-disk manifest (contract-change C1) prints an ``ERROR`` line and
returns 2; identical text returns 0; otherwise a unified diff with the labels
``docs-manifest.yaml (on disk)`` / ``docs-manifest.yaml (generated)`` goes to
stderr and the return is 1.
"""
from __future__ import annotations

import difflib
import os
import sys

from .errors import NoDocumentsError
from .generate import generate

#: Contract label pair of the unified diff emitted on mismatch.
FROMFILE = "docs-manifest.yaml (on disk)"
TOFILE = "docs-manifest.yaml (generated)"


def _read_on_disk(root: str) -> str:
    """On-disk manifest text; a missing file is the empty string."""
    path = os.path.join(root, "docs-manifest.yaml")
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def print_errors(errors: list, root: str) -> None:
    """One stderr line per generation error; type dispatch (contract-change C5)."""
    for err in errors:
        if isinstance(err, NoDocumentsError):
            print(f"ERROR: no documentation root found under {os.path.join(root, 'docs/')}; "
                  "expected docs/spec/, docs/guide/, or docs/en/", file=sys.stderr)
        else:
            print(f"ERROR {err}", file=sys.stderr)


def check(root: str) -> int:
    """Regenerate and byte-compare against on-disk manifest; 0/1/2, no writes."""
    text, errors = generate(root)
    if errors:
        print_errors(errors, root)
        return 2
    try:
        on_disk = _read_on_disk(root)
    except (UnicodeDecodeError, OSError) as exc:
        print(f"ERROR: cannot read docs-manifest.yaml: {exc}", file=sys.stderr)
        return 2
    if text == on_disk:
        return 0
    diff = difflib.unified_diff(
        on_disk.splitlines(keepends=True),
        text.splitlines(keepends=True),
        fromfile=FROMFILE,
        tofile=TOFILE,
    )
    sys.stderr.writelines(diff)
    return 1