"""YAML rendering of manifest entries (manifest module, private).

``render`` composes GEN_PREAMBLE + GEN_MARKER + the classic ``safe_dump``-
compatible dump (indented block sequences, ``sort_keys=False``,
``allow_unicode=True``, ``default_flow_style=False``, ``width=10**6``,
``indent=2``) with a blank line between entries (every ``\\n  - id: `` after
the first becomes ``\\n\\n  - id: ``). Output is LF-only and byte-exact
against ``tests/fixtures/gen_manifest/golden_manifest.yaml``; PyYAML use is
the operator-approved named exception (2026-12-28 Q1). No empty-list guard
here — that guard lives in ``generate``.
"""
from __future__ import annotations

import yaml

from .constants import GEN_MARKER, GEN_PREAMBLE

#: Blank-line layout separator: entry start marker in the dumped YAML.
_ENTRY_SEP = "\n  - id: "


class _Dumper(yaml.SafeDumper):
    """SafeDumper with non-indentless block sequences (list items indented)."""

    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)


def _dump_body(entries: list[dict]) -> str:
    """Classic dump semantics: safe_dump-compatible, insertion key order."""
    return yaml.dump(
        {"documents": entries},
        Dumper=_Dumper,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=10**6,
        indent=2,
    )


def _blank_between_entries(body: str) -> str:
    """Historical hand-authored layout: blank line between entries, none
    between ``documents:`` and the first entry."""
    head, sep, tail = body.partition(_ENTRY_SEP)
    return head + sep + tail.replace(_ENTRY_SEP, "\n\n  - id: ")


def render(entries: list[dict]) -> str:
    """Render the full manifest text: preamble + marker + documents YAML."""
    return GEN_PREAMBLE + GEN_MARKER + _blank_between_entries(_dump_body(entries))