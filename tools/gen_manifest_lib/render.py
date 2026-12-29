"""YAML rendering of manifest entries (manifest module, private).

``render`` composes GEN_PREAMBLE + GEN_MARKER + the built-in stdlib YAML-subset
dumper output (block style, 2-space indentation, indented block sequences,
insertion key order, no wrapping, Unicode verbatim, LF-only) with a blank line
between entries (every ``\n  - id: `` after the first becomes ``\n\n  - id: ``).
Output is LF-only and byte-exact against ``tests/fixtures/gen_manifest/golden_manifest.yaml``;
stdlib only — no ``yaml``/PyYAML. No empty-list guard here — that guard lives
in ``generate``.
"""
from __future__ import annotations

from .constants import GEN_MARKER, GEN_PREAMBLE
from .yaml_dump import dump_manifest

#: Blank-line layout separator: entry start marker in the dumped YAML.
_ENTRY_SEP = "\n  - id: "


def _blank_between_entries(body: str) -> str:
    """Historical hand-authored layout: blank line between entries, none
    between ``documents:`` and the first entry."""
    head, sep, tail = body.partition(_ENTRY_SEP)
    return head + sep + tail.replace(_ENTRY_SEP, "\n\n  - id: ")


def render(entries: list[dict]) -> str:
    """Render the full manifest text: preamble + marker + documents YAML."""
    return GEN_PREAMBLE + GEN_MARKER + _blank_between_entries(dump_manifest(entries))