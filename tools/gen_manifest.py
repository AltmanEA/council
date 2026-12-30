#!/usr/bin/env python3
"""Manifest generator (facade; internal code under ``tools/gen_manifest_lib/``).

Sole writer of docs-manifest.yaml (documentation-rules §2.2): frontmatter is the truth,
the manifest is its printout. Walks docs/spec/**/, docs/guide/**/, and legacy
docs/en/**/*.md under --root, parses each document header via tools/docmeta.py,
and emits a deterministic YAML manifest: preserved preamble comments + GENERATED
marker + `documents` list sorted by id.

Dual-tree awareness (M1): types are derived from the tree root
(spec → "spec", guide → "guide", legacy en → "spec"); `spec_refs` emitted on
guide entries when present in frontmatter; has_translation no longer emitted.
(type, id) must be unique across all entries.

Modes:
  --write   atomic temp+rename regeneration of <root>/docs-manifest.yaml
  --check   regenerate to string, byte-compare against on-disk file;
            exit 0 equal, exit 1 with unified diff on stderr (rule 6)

Parse failures fail loud: every bad file is listed on stderr as
"ERROR <filename>: <reason>" and the process exits 2 without writing.

Public surface (no ``__all__``): GEN_PREAMBLE, GEN_MARKER, ManifestError,
NoDocumentsError, build_entries, render, generate, check, write, main. The
typed error classes carry contract-change C5: ``errors`` elements are always
``ManifestError`` / ``NoDocumentsError``, never plain strings. Import-time side
effect: ``tools/`` is inserted at the front of ``sys.path`` and the ``docmeta``
facade imported, so the module works from any working directory.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import docmeta  # noqa: E402,F401  (import-time side effect: facade importable)

from gen_manifest_lib.check import check  # noqa: E402,F401
from gen_manifest_lib.cli import main  # noqa: E402,F401
from gen_manifest_lib.entries import build_entries  # noqa: E402,F401
from gen_manifest_lib.errors import ManifestError, NoDocumentsError  # noqa: E402,F401
from gen_manifest_lib.generate import generate  # noqa: E402,F401
from gen_manifest_lib.constants import GEN_MARKER, GEN_PREAMBLE  # noqa: E402,F401
from gen_manifest_lib.render import render  # noqa: E402,F401
from gen_manifest_lib.write import write  # noqa: E402,F401

if __name__ == "__main__":
    sys.exit(main())