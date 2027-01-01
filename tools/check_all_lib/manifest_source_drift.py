"""Manifest-source-drift advisory check of the check-all module
(advisory, never high).

Private module: only the facade ``tools/check_all.py`` re-exports these
names (its ``__all__`` is the contract); everything here may change
freely. Logic, message strings and severities copied verbatim from the
pre-split monolith; oversized body split into cohesive helpers.
"""
import os

import docmeta
from docmeta import DocMetaError

from .finding import _finding
from .manifest_io import _load_manifest_entries

#: (manifest_key == src-key, severity)
_SOURCE_DRIFT_FIELDS = (
    # (manifest_key == src-key, severity)
    ("version", "medium"),
    ("status", "medium"),
    ("abstraction", "low"),
    # title is special-cased: source = frontmatter `title` or H1 fallback.
)


def check_manifest_source_drift(root: str) -> list:
    """Advisory: detect manifest entries that diverge from their source file.

    For each on-disk manifest entry, resolve its ``path``:

    * path does not exist → ``manifest-source-drift`` finding (severity MEDIUM)
      reporting the ghost path (a dead routing pointer; operator CA-3 Q1=A).
    * path exists but its frontmatter fails to parse → MEDIUM finding (the
      generator would refuse this file; the manifest record is untrustworthy).
    * path exists and parses → compare manifest ``version``, ``status``,
      ``abstraction``, ``title`` against the source-derived values (title falls
      back to the H1 heading, mirroring gen_manifest). One aggregated finding
      per entry listing every divergent field (manifest vs source value);
      severity is the maximum over the divergent fields (MEDIUM for
      version/status, LOW for title/abstraction).

    Nothing is computed from or written to the manifest schema — values are
    recomputed on the fly from the source each scan (operator CA-3 Q2=A; DEFER
    F3 / BLG-sess-doc-8 preserved). Missing/unparsable manifest → skip (never
    crash the scan). This rule NEVER emits a high-severity finding, so it never
    affects the block-mode hook (never-gating).
    """
    entries, ok = _load_manifest_entries(root)
    if not ok:
        return []

    findings = []
    for e in entries:
        finding = _entry_drift_finding(root, e)
        if finding is not None:
            findings.append(finding)
    return findings


def _entry_drift_finding(root: str, entry) -> dict:
    """Finding for one manifest entry, or None when the entry is unusable
    or fully in sync (split helper for check_manifest_source_drift; exact
    original control flow and messages preserved)."""
    if not isinstance(entry, dict):
        return None
    rel = entry.get("path")
    ident = entry.get("id", "?")
    if not isinstance(rel, str) or not rel:
        return None
    abs_path = os.path.join(root, rel)
    if not os.path.isfile(abs_path):
        return _ghost_finding(rel, ident)
    try:
        with open(abs_path, encoding="utf-8") as fh:
            text = fh.read()
        header = docmeta.parse_header(text, filename=rel)
    except (DocMetaError, OSError, UnicodeDecodeError) as exc:
        reason = getattr(exc, "reason", None) or str(exc)
        return _finding(
            "manifest-source-drift", "medium", rel,
            f'source header unreadable for entry "{ident}": {reason} — '
            f"manifest record unverifiable"
        )
    return _field_drift_finding(entry, ident, rel, header)


def _ghost_finding(rel: str, ident: str) -> dict:
    """Ghost-path finding: entry references a file absent from disk
    (split helper; severity MEDIUM per the docstring)."""
    return _finding(
        "manifest-source-drift", "medium", rel,
        f'ghost path — entry "{ident}" references {rel} which does not '
        f"exist on disk → regenerate manifest or remove entry "
        f"(tools/gen_manifest.py --write)"
    )


def _field_drift_finding(entry: dict, ident: str, rel: str, header) -> dict:
    """Aggregated field-drift finding for a parsable entry (split helper;
    one finding listing every divergent field, worst-severity rule
    preserved). Returns None when no field differs."""
    f = header.fields
    # source-derived values, mirroring gen_manifest.build_entries.
    src = {
        "version": str(f["Version"]),
        "status": str(f["Status"]),
        "abstraction": str(f["Abstraction"]),
        "title": str(f.get("title") or header.h1_title),
    }
    drifts = []  # (label, manifest_val, source_val, severity)
    for manifest_key, sev in _SOURCE_DRIFT_FIELDS:
        man_val = str(entry.get(manifest_key, ""))
        if man_val != src[manifest_key]:
            drifts.append((manifest_key, man_val, src[manifest_key], sev))
    man_title = str(entry.get("title", ""))
    if man_title != src["title"]:
        drifts.append(("title", man_title, src["title"], "low"))

    if not drifts:
        return None
    worst = "medium" if any(d[3] == "medium" for d in drifts) else "low"
    detail = "; ".join(
        f"{label}: manifest={man!r} vs source={srcv!r}"
        for label, man, srcv, _ in drifts
    )
    return _finding(
        "manifest-source-drift", worst, rel,
        f'{len(drifts)} field(s) differ in entry "{ident}": {detail} '
        f"→ regenerate manifest (tools/gen_manifest.py --write)"
    )